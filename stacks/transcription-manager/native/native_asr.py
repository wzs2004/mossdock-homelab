"""Authenticated local WAV queue backed by one resident whisper.cpp Metal model."""
import atexit
import hashlib
import json
import os
import re
import secrets
import signal
import sys
import queue
import urllib.parse
import subprocess
import tempfile
import threading
import time
import urllib.request
import uuid
import wave
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'deps'))
from asr_quality import (PROFILE, wav_info, acoustic_silences, speech_spans, extract_words, regroup, quality_report, render_srt, suppress_silence)
CONFIG=json.loads((BASE/'config.json').read_text())
MODEL_PATH=Path(CONFIG.get('model_path',str(BASE/'model.bin')))
MODEL_NAME=CONFIG.get('model_name',MODEL_PATH.name)
# 可选的 Parakeet/MLX 后端：比 whisper.cpp 快约 3 倍，适合新闻类音频；
# 小说里的生僻人名不如 whisper 的上下文提示稳，所以由管理器按书库选择。
PARAKEET=CONFIG.get('parakeet') or {}
PARAKEET_SUPPORTED=bool(PARAKEET.get('enabled',True) and PARAKEET.get('python') and PARAKEET.get('model')
                        and Path(PARAKEET['python']).is_file() and Path(PARAKEET['model']).exists())
PARAKEET_NAME=PARAKEET.get('model_name','parakeet-tdt-0.6b-v3')
GPU_CACHE={'at':0.0,'value':None}
JOBS={};LOCK=threading.RLock();ENGINE_LOCK=threading.RLock()
ACTIVE=None;ENGINE_PROC=None;ENGINE_READY=False
PARAKEET_PROC=None;PARAKEET_LINES=queue.Queue();PARAKEET_PRECISION=''
# 引擎是后台任务：默认 2 线程 + 低优先级，别跟相册/书架抢 CPU。
THREADS=max(1, min(12, int(os.environ.get('NATIVE_ASR_THREADS','2'))))
NICE=int(os.environ.get('NATIVE_ASR_NICE','10'))
ENGINE_PREFIX='/'+hashlib.sha256((CONFIG['key']+'resident-engine').encode()).hexdigest()
ENGINE_URL='http://127.0.0.1:13386'+ENGINE_PREFIX
LOCAL_HTTP=urllib.request.build_opener(urllib.request.ProxyHandler({}))


def stop_engine():
    global ENGINE_READY
    proc=ENGINE_PROC;ENGINE_READY=False
    if proc and proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()


def engine_output(proc):
    global ENGINE_READY
    for raw in proc.stdout:
        line=raw.decode(errors='replace').strip()
        with LOCK:
            job=JOBS.get(ACTIVE)
            if job:
                job['log']=(job['log']+'\n'+line)[-12000:]
                found=re.search(r'progress\s*=\s*(\d+)%',line)
                if found:job['progress']=min(99,int(found[1]))
    proc.stdout.close()
    if ENGINE_PROC is proc:ENGINE_READY=False


def ensure_engine():
    global ENGINE_PROC,ENGINE_READY
    with ENGINE_LOCK:
        if ENGINE_READY and ENGINE_PROC and ENGINE_PROC.poll() is None:return
        if ENGINE_PROC is None or ENGINE_PROC.poll() is not None:
            command=[str(BASE/'bin/whisper-server'),'-m',str(MODEL_PATH),'-l','en','-t',str(THREADS),'-bs','5','-bo','5','-ml','100000','-sow','-nlp','-pp',
                     '--host','127.0.0.1','--port','13386','--request-path',ENGINE_PREFIX]
            ENGINE_PROC=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            threading.Thread(target=engine_output,args=(ENGINE_PROC,),daemon=True).start()
        started=time.monotonic()
        while time.monotonic()-started<120:
            if ENGINE_PROC.poll() is not None:raise RuntimeError('常驻 Metal 引擎启动失败')
            try:
                with LOCAL_HTTP.open(ENGINE_URL+'/health',timeout=2) as response:
                    if response.status==200:ENGINE_READY=True;return
            except OSError:pass
            time.sleep(.25)
        stop_engine();raise RuntimeError('常驻 Metal 引擎加载超时')


def stop_parakeet():
    global PARAKEET_PROC
    proc=PARAKEET_PROC;PARAKEET_PROC=None
    if proc and proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
    while not PARAKEET_LINES.empty():
        try:PARAKEET_LINES.get_nowait()
        except queue.Empty:break


def _parakeet_output(proc):
    for line in proc.stdout:PARAKEET_LINES.put(line)
    PARAKEET_LINES.put('')


def ensure_parakeet():
    global PARAKEET_PROC,PARAKEET_PRECISION
    with ENGINE_LOCK:
        if PARAKEET_PROC and PARAKEET_PROC.poll() is None:return PARAKEET_PROC
        if not PARAKEET_SUPPORTED:raise RuntimeError('Parakeet 后端未安装')
        worker=PARAKEET.get('worker') or str(BASE/'parakeet_worker.py')
        proc=subprocess.Popen([PARAKEET['python'],worker,PARAKEET['model']],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
        PARAKEET_PROC=proc
        threading.Thread(target=_parakeet_output,args=(proc,),daemon=True).start()
        try:line=PARAKEET_LINES.get(timeout=180)
        except queue.Empty:stop_parakeet();raise RuntimeError('Parakeet 启动超时')
        if not line:
            detail=(proc.stderr.read() or '')[-400:] if proc.stderr else ''
            stop_parakeet();raise RuntimeError('Parakeet 启动失败：'+detail)
        message=json.loads(line)
        if not message.get('ready'):stop_parakeet();raise RuntimeError(message.get('error','Parakeet 启动失败'))
        PARAKEET_PRECISION=message.get('precision','')
        return proc


def parakeet_transcribe(wav):
    proc=ensure_parakeet()
    with ENGINE_LOCK:
        try:
            proc.stdin.write(json.dumps({'wav':str(wav)})+'\n');proc.stdin.flush()
        except (BrokenPipeError,OSError):
            stop_parakeet();raise RuntimeError('Parakeet 进程已退出')
        try:line=PARAKEET_LINES.get(timeout=900)
        except queue.Empty:stop_parakeet();raise RuntimeError('Parakeet 识别超时')
    if not line:
        stop_parakeet();raise RuntimeError('Parakeet 进程已退出')
    message=json.loads(line)
    if not message.get('ok'):raise RuntimeError(message.get('error','Parakeet 识别失败'))
    return message.get('tokens',[])


CJK_TOKEN=re.compile(r'[\u3400-\u9fff]')


def parakeet_words(tokens):
    """Parakeet 的 token 是子词：前导空格/单独空格 token 开始新词，其余并回上一个词。"""
    words=[];warnings=[];pending_space=False
    for token in tokens:
        raw=token.get('text','') or ''
        text=raw.replace('▁',' ')
        if not text:continue
        if not text.strip():
            pending_space=True
            continue
        start=float(token.get('start',0));end=float(token.get('end',start))
        confidence=float(token.get('confidence',1))
        starts=pending_space or text[:1].isspace() or not words or bool(CJK_TOKEN.search(text))
        pending_space=False
        if starts:
            words.append({'start':max(0.0,start),'end':max(start,end),'text':text.strip(),'probability':confidence})
        else:
            words[-1]['text']+=text.strip()
            words[-1]['end']=max(words[-1]['end'],end)
            words[-1]['probability']=min(words[-1]['probability'],confidence)
    if not words:warnings.append('Parakeet 未识别出文字')
    return words,warnings


def parakeet_padded(wav):
    """MLX 按输入长度 JIT 编译；统一补静音到固定长度，避免每个分段都重新编译。
    只影响送给 Parakeet 的副本，静音/VAD 仍用原始音频计算。"""
    pad=float(PARAKEET.get('pad_seconds',123.0))
    with wave.open(str(wav),'rb') as source:
        params=source.getparams();frames=source.readframes(source.getnframes())
    if pad<=0:return wav
    missing=int(round(pad*params.framerate))-int(len(frames)/max(1,params.nchannels*params.sampwidth))
    if missing<=0:return wav
    target=wav.with_name('padded.wav')
    with wave.open(str(target),'wb') as output:
        output.setparams(params)
        output.writeframes(frames+b'\x00'*(missing*params.nchannels*params.sampwidth))
    return target


def release_engine(engine):
    """两个模型在 8GB 机器上不同时常驻，切换时释放另一个。"""
    if engine=='parakeet':stop_engine()
    else:stop_parakeet()


def infer(wav, job, beam=5):
    boundary='asr-'+uuid.uuid4().hex
    parts=[]
    parameters=[('response_format','verbose_json'),('language',job['language']),
                ('beam_size',str(beam)),('best_of',str(beam)),('temperature','0'),
                ('max_len','100000'),('split_on_word','true'),('vad','false'),
                ('no_language_probabilities','true'),('prompt',job.get('prompt',''))]
    for name,value in parameters:
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="segment.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode())
    parts.extend([wav.read_bytes(),f'\r\n--{boundary}--\r\n'.encode()])
    request=urllib.request.Request(ENGINE_URL+'/inference',data=b''.join(parts),headers={'Content-Type':'multipart/form-data; boundary='+boundary})
    with LOCAL_HTTP.open(request,timeout=1800) as response:
        result=json.load(response)
    if not isinstance(result,dict) or not isinstance(result.get('segments'),list):
        raise RuntimeError('识别引擎未返回有效的词级时间戳 JSON')
    return result


def recognize(job_id,wav,folder):
    global ACTIVE
    job=JOBS[job_id]
    try:
        duration=wav_info(wav)
        job.update(stage='检测语音、静音与气口',progress=0)
        silences,peak=acoustic_silences(wav)
        if job['status']=='cancelled':return
        vad={}
        def detect_spans():
            try:
                vad['spans']=speech_spans(wav,BASE/'bin/whisper-vad-speech-segments',CONFIG.get('vad_model',str(BASE/'vad.bin')))
            except Exception as exc:
                vad['error']=exc
        # Silero 是独立子进程，和识别并行跑，省掉每个分段约 0.6 秒的串行等待。
        detector=threading.Thread(target=detect_spans,daemon=True);detector.start()
        engine=job.get('engine','whisper')
        started=time.monotonic();retried=False
        words=None;warnings=[];spans=None
        if peak<60:
            detector.join()
            if vad.get('error'):raise vad['error']
            spans=vad.get('spans')
            if spans is None:raise RuntimeError('Silero 语音检测模型或程序缺失，请重新安装本机转写服务')
            if not spans:words=[];warnings=[]
        if words is None:
            job.update(stage='高精度识别与词级对齐',progress=0)
            release_engine(engine)
            if engine=='parakeet':
                tokens=parakeet_transcribe(parakeet_padded(wav))
                words,warnings=parakeet_words([token for token in tokens if float(token.get('start',0))<duration-.01])
            else:
                ensure_engine()
                payload=infer(wav,job)
                words,warnings=extract_words(payload)
            detector.join()
            if vad.get('error'):raise vad['error']
            spans=vad.get('spans')
            if spans is None:raise RuntimeError('Silero 语音检测模型或程序缺失，请重新安装本机转写服务')
            uncovered=sum(z-a for a,z in quality_report(words,spans)['uncovered_speech'])
            # 用“每秒语音产出多少词 + 平均置信度”判断是否可疑。音乐/掌声会造成
            # uncovered 偏高，但词密度正常，不能因此把整段重跑 whisper（白花 10 秒）。
            speech_seconds=sum(z-a for a,z in spans) if spans else duration
            density=len(words)/max(1.0,speech_seconds)
            confidence=sum(float(word.get('probability',1)) for word in words)/max(1,len(words))
            # Parakeet 只是快，不是最终裁判：空结果/词密度异常/置信度过低时自动用 whisper 复核这一段。
            if engine=='parakeet' and (not words or (spans and (density<0.8 or confidence<0.45))):
                job.update(stage='Parakeet 覆盖不足，改用 whisper 复核',progress=0)
                release_engine('whisper');ensure_engine()
                payload=infer(wav,job);words,warnings=extract_words(payload)
                engine='whisper';retried=True
                uncovered=sum(z-a for a,z in quality_report(words,spans)['uncovered_speech'])
            if engine=='whisper' and spans and (not words or uncovered>max(3,duration*.12)):
                job.update(stage='复核疑似漏识别语音',progress=0)
                alternative=infer(wav,job,beam=8)
                newer,notes=extract_words(alternative)
                newer_report=quality_report(newer,spans)
                if newer and (not words or sum(z-a for a,z in newer_report['uncovered_speech'])<uncovered):
                    words,warnings=newer,notes
                retried=True
            # 片尾几秒的纯音乐/掌声不该让整本书失败。
            if spans and not words and duration>10:raise RuntimeError('检测到语音但两次识别均为空，已保留为失败供重试')
        if job['status']=='cancelled':return
        words=suppress_silence(words,silences,spans)
        job.update(stage='按句意、停顿与章节标题整理 SRT',progress=99)
        content=render_srt(regroup(words,silences))
        report=quality_report(words,spans);report.update(warnings=warnings,retried=retried,vad='silero-v6.2.0',
                                                          engine=engine,model=PARAKEET_NAME if engine=='parakeet' else MODEL_NAME)
        job.update(status='done',progress=100,stage='识别完成',srt=content,words=words,silences=silences,
                   speech_spans=spans,quality=report,profile=PROFILE,
                   model=PARAKEET_NAME if engine=='parakeet' else MODEL_NAME,
                   inference_seconds=round(time.monotonic()-started,3))
    except Exception as exc:
        if job['status']!='cancelled':job.update(status='failed',error=str(exc))
    finally:
        with LOCK:ACTIVE=None
        import shutil
        shutil.rmtree(folder,ignore_errors=True)


def gpu_utilization():
    """读一次 Apple GPU 的实时占用，供面板显示“确实在用 GPU”。"""
    now=time.monotonic()
    if now-GPU_CACHE['at']<5:return GPU_CACHE['value']
    value=None
    try:
        out=subprocess.run(['ioreg','-r','-d','1','-c','AGXAccelerator','-w','0'],capture_output=True,text=True,timeout=3).stdout
        found=re.search(r'"Device Utilization %"=(\d+)',out)
        if found:value=int(found[1])
    except Exception:
        pass
    GPU_CACHE.update(at=now,value=value)
    return value


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,code,value):
        body=json.dumps(value).encode();self.send_response(code)
        self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)))
        self.end_headers();self.wfile.write(body)
    def allowed(self):
        if not secrets.compare_digest(self.headers.get('X-ASR-Key',''),CONFIG['key']):self.reply(403,{'error':'Unauthorized'});return False
        return True
    def do_GET(self):
        if not self.allowed():return
        if self.path=='/health':
            parakeet_loaded=bool(PARAKEET_PROC and PARAKEET_PROC.poll() is None)
            return self.reply(200,{'engine':(PARAKEET_NAME+' · MLX '+PARAKEET_PRECISION).strip() if parakeet_loaded else MODEL_NAME+' · resident Metal',
                                   'backend':'parakeet' if parakeet_loaded else ('whisper' if ENGINE_READY else None),
                                   'backends':['whisper']+(['parakeet'] if PARAKEET_SUPPORTED else []),
                                   'model':PARAKEET_NAME if parakeet_loaded else MODEL_NAME,
                                   'profile':PROFILE,'active':ACTIVE,'ready':bool(parakeet_loaded or ENGINE_READY),
                                   'gpu':True,'gpu_utilization':gpu_utilization()})
        job=JOBS.get(self.path.removeprefix('/jobs/'))
        if job is None:return self.reply(404,{'error':'Job not found'})
        self.reply(200,{**job,'elapsed_seconds':round(time.monotonic()-job['started'],2)})
    def do_POST(self):
        global ACTIVE
        if not self.allowed():return
        if self.path!='/jobs':return self.reply(404,{'error':'Unknown endpoint'})
        length=int(self.headers.get('Content-Length','0'));language=self.headers.get('X-ASR-Language','en')
        engine=self.headers.get('X-ASR-Engine','whisper')
        if engine not in {'whisper','parakeet'}:return self.reply(400,{'error':'Unknown engine'})
        if engine=='parakeet' and not PARAKEET_SUPPORTED:return self.reply(400,{'error':'Parakeet backend not installed'})
        if not 44<=length<=64*1024*1024 or language not in {'en','zh','auto'}:return self.reply(400,{'error':'Expected en/zh/auto PCM WAV, at most 64 MB'})
        with LOCK:
            if ACTIVE:return self.reply(409,{'error':'Worker busy'})
            for key,job in list(JOBS.items()):
                if time.monotonic()-job['started']>3600:JOBS.pop(key,None)
            job_id=uuid.uuid4().hex;folder=Path(tempfile.mkdtemp(prefix='segment-',dir=BASE));wav=folder/'segment.wav'
            wav.write_bytes(self.rfile.read(length))
            with wav.open('rb') as source:valid=source.read(4)==b'RIFF'
            if wav.stat().st_size!=length or not valid:
                wav.unlink();folder.rmdir();return self.reply(400,{'error':'Incomplete WAV'})
            JOBS[job_id]={'status':'running','progress':0,'log':'','started':time.monotonic(),'language':language,
                          'engine':engine,'prompt':urllib.parse.unquote(self.headers.get('X-ASR-Prompt',''))[:800]}
            ACTIVE=job_id;threading.Thread(target=recognize,args=(job_id,wav,folder),daemon=True).start()
        self.reply(202,{'id':job_id})
    def do_DELETE(self):
        if not self.allowed():return
        key=self.path.removeprefix('/jobs/')
        with LOCK:
            job=JOBS.get(key)
            running=job and job['status']=='running'
            if running:job['status']='cancelled'
        if running:stop_engine();stop_parakeet()
        self.reply(200,{'ok':True})


if __name__=='__main__':
    os.environ['DYLD_LIBRARY_PATH']=str(BASE/'lib')
    try:os.nice(NICE)          # 降低整个服务（含子进程）的调度优先级
    except OSError:pass
    atexit.register(stop_engine)
    atexit.register(stop_parakeet)
    signal.signal(signal.SIGTERM,lambda *_:exit(0))
    # 不在启动时预热 whisper：新闻书库走 Parakeet 时可以把 547MB 模型省下来，
    # 第一次用到 whisper 时再加载（约 2–3 秒）。
    ThreadingHTTPServer(('127.0.0.1',13385),Handler).serve_forever()
