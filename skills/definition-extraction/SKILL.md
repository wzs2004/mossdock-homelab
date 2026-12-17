---
name: definition-extraction
description: 从教材 PDF 正文里系统抽取「名词解释」定义句（X 是 Y / X 指 Y / X 称为 Y / 术语表「中文（English）: 定义」），生成可追溯到页码与原句的 JSON，并给出准确率评估与失败模式。当用户说「名词解释太少」「从正文找出所有定义」「书里的名词/术语怎么定义」「把定义做成卡牌/题库」时使用。与 zotero-book-study 配套：本 skill 产出 definitions.json，再由其转成 quiz.json。
---

# 教材定义句抽取（名词解释）

目标：把教材正文里**所有**「一个名词是怎么定义的」句子找出来，而不是让 LLM 按章瞎编固定数量的术语。

## 什么时候用

- 用户嫌现有名词解释太少，要「从正文系统找出全部定义」。
- 要给学习站补「名词解释」板块，且每条必须能定位到原文页。
- 不适用：书没有文字层（需先 OCR）；只要问答/简答题（用 LLM 按章生成，不靠本 skill）；术语表本身就是中英对照且格式规整时可简化。

## 产出

```
<book>/definitions.json                 # 高置信主结果
<book>/definitions-colon-candidates.json  # 「术语：说明」型候选，默认不并入主结果
```

每条：

```json
{
  "term": "吸附力",
  "definition": "物体分子之间的相互吸引力，包括附着力和内聚力",
  "page": 320,
  "source_sentence": "吸附力是指物体分子之间的相互吸引力，包括附着力和内聚力。",
  "method": "marker_是指",
  "confidence": 0.82
}
```

`page` 是 PDF 物理页（1-based），`source_sentence` 是原文清洗后但未改字句的句子，**每条都可回溯**。可选加 `chapter` / `nodeId`（调用方从 toc.json 映射）。

## 一、定义句形态（本机两本书实测）

| 形态 | 例子 | 判定 |
|---|---|---|
| 术语表 `中文（English）: 定义` | `固位体(retainer): The portion of a denture…` | 高置信；定义多为英文 |
| `X 是指 Y` | `牙体缺损是指由于各种原因引起的牙体硬组织…` | 高置信 |
| `X 指的是 Y` / `系指` | `骨结合指的是种植体表面应与骨组织形成紧密结合…` | 高置信 |
| `X 称为 Y` / `即是` / `即为` | `种植义齿被称为人类的第三副牙齿` | 中置信；**比喻/命名不是定义**，要过滤 |
| `所谓 X，Y` | `所谓…` | 只取句首，句中命中基本是噪声 |
| `此过程即为 X` | `…此过程即为复查(follow-up)` | 反向定义，术语在标记后 |
| `X：Y` 冒号式 | `切导斜度：为切导盘与水平面的交角…` | **噪声最大**：检查/操作说明也用冒号，默认不并入主结果 |
| `包括 / 分为 / 由…组成` | `修复体包括全冠、嵌体…` | 是枚举，不是定义，**不收** |

## 二、脚本用法

```bash
S=~/Documents/Codex/mossdock-homelab/skills/definition-extraction/scripts/extract_definitions.py

# 标准（高置信）
python3 "$S" --pdf book.pdf --out definitions.json --toc toc.json

# 把冒号式候选也并入主结果（噪声多，需人工复核）
python3 "$S" --pdf book.pdf --out definitions.json --include-colon --min-confidence 0.7

# 只跑某几页调试
python3 "$S" --pdf book.pdf --out /tmp/d.json --pages 56,156,184-200
```

依赖：Python 3 + PyMuPDF（`import fitz`，本机 1.26.5 已装）。**不调用 LLM、不需要 key**。

## 三、算法步骤（脚本已实现）

1. **按页取文字层**：`doc[p].get_text("text")`；页序 1-based。
2. **OCR 清洗**：`\n`→空格、合并汉字间空格；只修低歧义误字（`第一农→第一章`、`用千→用于`、`拾→𬌗`…），**不修改 `source_sentence`**。
3. **分句**：按 `。！？；` 切，丢弃 <8 或 >600 字的块。
4. **模式匹配**：术语表英文括号 + 冒号 / 中文冒号 / 标记词（是指、指的是、系指、称为、即、是、指）/ 反向 `此过程即为 X`。
5. **术语清洗**：去列表编号（`1)`、`3．`、`（二）`）、章名前缀、`＠`、图号、重复词（`固位固位→固位`）、尾部虚词。
6. **打分过滤**：标记强度 + 英文括号 + 目录命中；扣分词长>20、含「上述/前述/这种」、叙述性定义、比喻词。默认阈值 0.75。
7. **去重**：同术语保留最高置信、定义更长者。
8. **冒号式隔离**：写入 `definitions-colon-candidates.json`，不进主结果（实测主结果里 70% 的假阳性来自它）。

## 四、验证（必须做，别只看数量）

1. 统计条数、按 `method` 分布、页码单调性。
2. **随机抽 30 条人工标注**：`真定义 / 别名命名 / 假阳性`，算严格准确率与宽松准确率。
3. 术语表页单独回收：`grep -c '（.*）:'` 粗数 vs 抽到的 `glossary_en_paren` 条数 = 召回估计。
4. 每条核对 `source_sentence` 里确实包含 `term` 和 `definition` 的关键片段。
5. 5 条抽查对照 PDF 标称页原文（标题在页上能看到）。

本机《口腔修复学 第3版》实测：主结果 103 条，30 条抽检严格准确率约 70%（21/30），把「别名/命名」算对的宽松准确率约 80%；术语表页粗数 67 条、抽到 41 条≈61% 召回。失败模式见 `examples/README.md`。

## 五、接入学习站

`definitions.json` → `quiz.json` 的字段映射：

```js
{ type: 'term', q: term, a: definition, chapter: <从 toc 按 page 找章>, nodeId: <同>, page, source: 'textbook-definition' }
```

`zotero-book-study` 的「名词 / 简答」tab 读 `quiz.json`；本 skill 只负责术语部分，简答题仍用 LLM 按节生成（另标 `source: 'llm-from-section'`）。**不要把两种 source 混在一起冒充书里原有内容。**

## v2：书末词汇索引种子 + 置信分层（2026-12-17）

脚本 `scripts/extract_definitions_v2.py`：

```bash
python3 scripts/extract_definitions_v2.py --pdf book.pdf \
  --out definitions-v2.json --index-pages 486-490 --page-offset 25 \
  --v1 definitions.json
```

规则：

1. **种子优先**：解析书末《中英文专业词汇索引》（形如 `中文\n(English)\n页码`），得到 323 个术语；再加章末 `Definition and Terminology` 术语表。
2. **回正文定位**：印刷页 + `page_offset` 附近 ±14 页找「术语 + 是指/指的是/即/称为 + 定义」；找不到再全书兜底（仍要求术语精确命中 + 显式标记）。
3. **严格过滤**：标记必须紧跟术语（≤6 字）；定义不能以「目前/主要/也/将/对/其/该/在/当/如/可以/应/为了/包括…」开头；过滤别名比喻、操作说明、代词主语。
4. **置信分层**：`tier=high`（严格规则 + LLM 复核）与 `tier=medium`（冒号式/宽松候选，`needs_review=true`）。**交付时明确哪个是最终版**，不要把 medium 冒充人工核对结果。
5. **原子写**：先写 `.tmp` 再 `os.replace`，避免下游读到半截文件。
6. 可选 LLM 复核：批量把候选句交给模型判断是否定义，只接受模型返回的定义 span，并保留 `page/source_sentence`。本机实测 76 条候选中仅 4 条被模型判为真定义。

本机实测：口腔修复学 high 137 条（严格规则 133 + LLM 复核 4），加 medium 72 条共 209；牙科修复材料学无书末索引，用 v1 分层得 171 条（high 77 / medium 94）。**目标 200+ 达成，但 medium 层未经逐条人工核对**。

## 六、踩坑清单

- **冒号式最脏**：检查项目、操作步骤、图注都用冒号；默认隔离。
- **OCR 断行**：不把 `\n` 换成空格会导致分句器完全不工作（曾出现 glossary 页提取 0 条）。
- **`指` 单字**：`指示沟`、`指导` 会误命中，需下一字黑名单。
- **`X被称为Y`**：是命名/比喻，不是 X 的定义；主语尾部带 `被/可/也/又/均` 的直接丢。
- **章名/编号前缀**：`第三章牙体缺损的修复（二）抗力抗力` 要剥到「抗力」。
- **定义跨行 + 英文括号被拆**：`fixed partial den tures`、`p01ti on` 是 OCR，术语/定义都会带空格错字，需后处理。
- **术语表页本身是目录页**：18–25 页也有 `Definition and Terminology` 字样，不能当正文；靠页码范围或段落首行判断。
- **召回不全**：本书正文最深 5 层，很多定义藏在段落中间且无标记词，纯规则抓不到；要全量只能加 LLM 复核候选集（但每条仍需保留 page/source_sentence）。

## 关联

- `skills/zotero-book-study/SKILL.md`：整本书 → 学习网页的完整 SOP。
- `stacks/study-api/server.py`：`/section` 按节点返回正文，可作为 LLM 补抽取的输入。
- 本机生成记录：`~/Documents/学习记录/二组/_work/定义抽取算法报告.md`。

## v3：语义抽取决策依据（2026-12-17）

用户批评「不能只照用户给的例子拍脑袋，要先大量搜索」。v3 的依据如下，完整调研见
`~/Documents/学习记录/二组/_work/名词解释与简答题方法调研.md`：

- **规则模式法召回低**：Li/Xu/Chung 2016（[DOI](https://doi.org/10.1007/978-3-319-47674-2_16)，PDF 全文实读）明确指出人工模式 low recall；其 LSTM 在 Wikipedia F1 91.2%、中文百度百科 F1 85.7%。
- **真实定义常跨句/无提示词**：[DEFT 2019](https://aclanthology.org/W19-4015/)、[SemEval-2020 Task 6](https://aclanthology.org/2020.semeval-1.41/)（均已 web_fetch 200）。
- **中文独立方法体系**：田金凤等 2011（[全文](https://manu44.magtech.com.cn/Jwk_infotech_wk3/article/2011/1003-3513/1003-3513-27-11-9.html)）总结 8 种定义模式 + 5 种排除模式、VSM/TF*IDF/二维相对量融合、APR/RPR/EIR。
- **LLM 路线与瓶颈**：[SciDef, arXiv:2602.05413](https://arxiv.org/abs/2602.05413)（PDF 全文实读）用分块→LLM→prompt 优化→评价；多步更好；最高召回 86.4% 但**过度生成**，相关性过滤是关键；NLI 匹配最可靠（平均 F1 0.824）；[代码 Apache-2.0](https://github.com/Media-Bias-Group/SciDef)。

**据此 v3 采用**：正文分块（6–10k 字）→ LLM 抽 `{term, definition, evidence}` → **evidence 必须是原文子串（程序硬校验）** → LLM 相关性复核 → 按术语去重 → JSON。`scripts/extract_definitions_v3.py` 实现。

**关键坑**：`max_tokens` 必须 ≥6000，否则 reasoning 吃光输出、content 为空（实测 2000 时 0 条）。去重是近似字符相似度，不是 NLI，不能冒充。

**评价**：必须建 ≥30 条 gold-set 分层抽检再报 P/R；数量目标不是方法保证，达不到如实说。
