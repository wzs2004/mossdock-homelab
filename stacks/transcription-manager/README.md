# transcription-manager

把有声书转写成 SRT 文稿，供 Language Reactor 等工具读取；同时负责元数据自动匹配。
对外通过 edge 的 `/__ext/asr` 反代访问，端口 13384 只绑定回环。

## 首次构建顺序

`app/Dockerfile.manager` 基于 `local/audiobookshelf-base:1`（含 whisper-cli 与 Python 依赖），
底座需要用 `app/Dockerfile.base` 先构建一次（需要能访问 GitHub 拉 whisper.cpp 源码）：

```bash
docker build -f app/Dockerfile.base -t local/audiobookshelf-base:1 app/
docker compose -f stacks/transcription-manager/compose.yaml up -d --build
```

底座已经存在时，只需第二条命令。

## 数据放在哪（对机械盘很重要）

运行时数据全部在 Docker 命名卷 `transcription-data`（内置 SSD）：

| 内容 | 位置 |
|---|---|
| `tasks.sqlite3` 任务库（高频小写入） | `/data` 卷 |
| `asr-*/segment.wav` 临时分段（每段 3.9 MB，用完即删） | `/data` 卷 |
| `book-srt-backups/` 发布前备份 | `/data` 卷 |
| `legacy-transcripts/` 整期字幕拆分缓存 | `/data` 卷 |
| **最终发布的 `.srt`** | 音轨旁（机械盘，ABS/LR 要读） |
| 媒体音频 | 机械盘（只读） |

把 `/data` 放在机械盘时，转写期间实测写入 **1.8 GiB/h**；迁到 SSD 后降到
**125 MiB/h**（约 15 倍），机械盘上只剩最终字幕这类少量顺序写。

备份保留策略（`prune_data`，启动时和每 6 小时执行）：

- `BACKUP_TTL_DAYS`（默认 30）：只保留最近 N 天的 SRT 备份与拆分缓存
- `BACKUP_MAX_GB`（默认 2）：备份总量超过上限时从最旧的删起
- 崩溃残留的 `asr-*` 临时目录超过 1 天自动清除

## Metal 加速（强烈建议开启）

Docker 容器拿不到 Apple GPU，容器内的 whisper.cpp 只能跑 CPU。实测同一段
60 秒音频：

| 路径 | 耗时 | 相对实时 |
|---|---|---|
| 容器内 CPU（4 线程 / 8 线程） | 178 s / 129 s | 0.3–0.5x |
| 宿主 Metal 常驻引擎 | **10.8 s** | **5.6x** |

差 12–16 倍。做法是把宿主上已编译的 Metal 版 whisper.cpp 跑成常驻用户服务，
容器通过 `NATIVE_ASR_URL` 调用（Docker Desktop 的 `host.docker.internal`
能访问宿主 127.0.0.1 端口）。

```bash
# 需要一份带 Metal 的 whisper.cpp 编译产物（build/bin/whisper-server 等）
python3 stacks/transcription-manager/native/install_native_asr.py
docker compose -f stacks/transcription-manager/compose.yaml up -d --force-recreate
```

脚本会：复制引擎到 `~/Library/Application Support/audiobookshelf-native-asr/`、
装两个纯 Python 依赖、生成密钥、写 `NATIVE_ASR_URL` / `NATIVE_ASR_KEY` 到本 stack 的
`.env`、注册 LaunchAgent `local.audiobookshelf.native-asr`（登录自启、挂了自动重启）。

验证：

```bash
KEY=$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('~/Library/Application Support/audiobookshelf-native-asr/config.json')))['key'])")
curl -s -H "X-ASR-Key: $KEY" http://127.0.0.1:13385/health
# {"engine": "ggml-large-v3-turbo-q5_0.bin · resident Metal", ..., "ready": true}
```

**回退**：把 `.env` 里的 `NATIVE_ASR_URL` 置空并重建容器，即回到 Docker CPU 模式
（会明显变慢，不建议）。

## Whisper 模型

模型不随镜像分发，放在 `site.json` 的 `site.models_dir`（默认
`/Users/a997/Library/Application Support/mossdock/models`，在内置 SSD 上，
避免每次转写都从机械盘读 500 MB），容器内挂载为 `/models`。

缺失时容器日志与面板会报「找不到 Whisper 模型」。恢复：

```bash
mkdir -p "$HOME/Library/Application Support/mossdock/models"
curl -L -C - -o "$HOME/Library/Application Support/mossdock/models/ggml-large-v3-turbo-q5_0.bin" \
  https://hf-mirror.com/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin
ls -lh "$HOME/Library/Application Support/mossdock/models/"   # 应为 547 MB
```

换模型时改 `.env` 的 `WHISPER_MODEL_FILE` 并保持同名文件在 `models_dir` 下。

## 必需的密钥（写进 `.env`，不提交）

```dotenv
ABS_API_TOKEN=...
EXTENSION_TOKEN=...     # 扩展用它调用 /__ext/asr
```

## 字幕规则

- 断句按整句：句末标点处才断，逗号尽量不断。上限由 `REGROUP_MAX_CHARS`（默认 220）
  和 `REGROUP_MAX_SECONDS`（默认 18 秒）控制。
- 数字统一转阿拉伯数字（`Chapter Two → Chapter 2`），中文数字同样转换。

## 为什么不会再卡在一本书上

2026-11 出现过一次事故：A Game of Thrones（33 小时、30.2 万词、5.2 万条静音区间）
在 99%「合并词级时间轴」停了 3 个多小时，CPU 单核 100%，把后面 100 多条
Economist 音频全堵住。原因是 `regroup()` / `suppress_silence()` 对每个词都线性
扫一遍全部静音区间，复杂度 O(词 × 静音)，这本书要跑上百亿次。

现在的约束：

| 机制 | 行为 |
|---|---|
| 区间二分索引 | 静音/语音区间只查真正重叠的几条；这本书的合并从数小时降到约 5 秒 |
| 合并硬超时 `MERGE_TIMEOUT_SECONDS` | 默认 900 秒，超时直接失败重试，不会再无声挂着 |
| 合并进度 | 每 50 个章节块刷新一次阶段文案，界面不会再长时间停在 99% |
| 短音轨优先 | 队列按文件体积从小到大取任务，日常音频不会被大部头挡住 |
| 大书分时让出 | 一本书连续跑满 `TASK_SLICE_SECONDS`（默认 900 秒）且队列里有更短的音轨时，带分段检查点让出，短音轨先完成；最多让出 `MAX_TASK_YIELDS`（默认 8）次后跑完，防止被无限插队 |

分段检查点在 `/data/segments/<音频指纹>/`，让出或重启后重跑只会补缺失的分段，
不会从头再识别一遍。

每个任务日志（`/data/logs/<sha256>.log`）现在会记录每个分段的
`extract` / `asr` / `engine` 耗时，以及整本的 `merge` / `total` / `x realtime`，
下次变慢可以直接看出是取音轨、识别、还是字幕整理。

## 加速后端：Parakeet / MLX（新闻书库默认启用）

[native/parakeet_worker.py](native/parakeet_worker.py) 是常驻的
[parakeet-mlx](https://github.com/senstella/parakeet-mlx) worker，由
`native_asr.py` 按需启动，HTTP 接口和原来完全一致。管理器按书库选引擎：
`FAST_ASR_LIBRARIES`（默认 `audiobooks`，即 The Economist）用 Parakeet，
其余书库（小说/115）仍用 whisper.cpp。两个后端不会同时常驻，切换时释放另一个模型。

**为什么要 8-bit 量化**：原始 bf16 模型 2.5GB，在 8GB 机器上会和 Docker/桌面
抢内存，swap 打满后单个分段在 1–70 秒之间抖动，反而比 whisper 慢。用
[native/quantize_parakeet.py](native/quantize_parakeet.py) 量化到 8-bit 后：

| 指标 | bf16 | 8-bit |
|---|---|---|
| 模型文件 | 2.5 GB | **710 MB** |
| 常驻内存 | 1.24 GB | **0.75 GB** |
| 单段峰值 | 2.9 GB | **2.4 GB** |
| 120 秒音频推理 | 30x 实时（空闲） | **3.7–4.2 秒，约 30x 实时** |

真实队列实测（含 VAD、取音轨、HTTP，多篇 Economist）：

| 引擎 | 单段耗时 | 整本速度 |
|---|---|---|
| whisper.cpp large-v3-turbo q5 + beam5 | ~9.5 s | 10–11x 实时 |
| Parakeet TDT 0.6B v3 8-bit（greedy） | ~4.0 s | **20–24x 实时** |

准确率：同一段新闻音频，Parakeet 与 whisper 的 SRT 词级一致率 98.0%，两者
把 Skomer/auks 听错成 Skoma/orcs 的地方也一致；Parakeet 还保留了
Asked/I'm 等原文形态，whisper 会丢词尾或展开缩写。小说的人名仍不如 whisper
（Robb→Rob、Stark→Tark、Riverrun→River run），所以 `audiobooks115` 继续用
whisper；中文也强制走 whisper。

快引擎只是快路径，不是最终裁判：某个分段空结果、**每秒语音产出的词数 <0.8**
或平均置信度 <0.45 时，服务才会自动改用 whisper 复核该段（日志里 `engine`
记录实际用的引擎），不会因为 Parakeet 的短板把整本书判失败。不要用“静音覆盖率”
判断——音乐/掌声会造成大量空隙，但词密度正常，误判会让整段白跑 10 秒 whisper。
片尾 <10 秒的纯音乐/掌声允许为空。

取音轨也做了预取：上一段识别时后台已经抽好下一段，实测每段隐藏 0.4–0.5 秒。
一篇 515 秒的 Economist 从 34.8 秒降到 **16.6 秒（31x 实时）**。

部署步骤（一次性）：

```bash
RUNTIME="$HOME/Library/Application Support/audiobookshelf-native-asr"
~/.local/bin/python3.12 -m venv "$RUNTIME/parakeet-venv"
"$RUNTIME/parakeet-venv/bin/pip" install parakeet-mlx text2num==2.5.1 cn2an==0.5.23
HF_ENDPOINT=https://hf-mirror.com "$RUNTIME/parakeet-venv/bin/python" -c \
  "from huggingface_hub import snapshot_download; snapshot_download('mlx-community/parakeet-tdt-0.6b-v3', local_dir='$RUNTIME/parakeet-model')"
"$RUNTIME/parakeet-venv/bin/python" native/quantize_parakeet.py \
  "$RUNTIME/parakeet-model" "$RUNTIME/parakeet-model-8bit" --bits 8
```

在 `config.json` 里写 `parakeet`（`enabled`、`python`、`worker`、`model` 指向
`parakeet-model-8bit`、`pad_seconds: 123`），重启
`local.audiobookshelf.native-asr`。健康检查的 `backends` 里出现 `parakeet`
后管理器才会切换；没装则自动退回 whisper。Parakeet 按输入长度 JIT 编译，
worker 会把音频补静音到固定长度，避免每个分段重新编译。

想关闭：把 `.env` 的 `FAST_ASR_LIBRARIES` 设为空（全部用 whisper），
或把 `parakeet.enabled` 设为 `false`。

## 注意

本 stack 的容器名是 `transcription-manager`。如果机器上还跑着旧项目
（`2026-11-07-audiobookshelf-docker`）的转写容器，两者都占用 13384，先停掉旧的再
`docker compose up -d`，否则端口冲突。
