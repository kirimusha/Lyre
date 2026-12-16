"""Vosk input adapted from the author's voice_assistant/recognizer.py.
Capture happens on the local application host, only after an explicit click.
"""
import json, queue, threading, os
from pathlib import Path

class Voice:
    def __init__(self):
        self.model=None; self.stop=threading.Event(); self.running=False; self.text=''; self.error=''; self.lock=threading.Lock()
    def capture(self):
        if not self.lock.acquire(False): return
        self.running=True; self.stop.clear(); self.text=''; self.error=''
        try:
            import sounddevice as sd
            from vosk import Model, KaldiRecognizer, SetLogLevel
            SetLogLevel(-1)
            path=Path(os.environ.get('LYRE_VOSK_MODEL',str(Path(__file__).parent/'models'/'vosk-model-small-ru-0.22')))
            if not path.is_dir(): raise ValueError('Укажи путь к модели Vosk в LYRE_VOSK_MODEL')
            if self.model is None: self.model=Model(str(path))
            rec=KaldiRecognizer(self.model,16000); chunks=queue.Queue(maxsize=200); parts=[]
            def callback(data,frames,time,status):
                try: chunks.put_nowait(bytes(data))
                except queue.Full: pass
            with sd.RawInputStream(samplerate=16000,blocksize=4000,dtype='int16',channels=1,callback=callback):
                while not self.stop.is_set():
                    try: data=chunks.get(timeout=.2)
                    except queue.Empty: continue
                    if rec.AcceptWaveform(data):
                        t=json.loads(rec.Result()).get('text','')
                        if t: parts.append(t)
                        self.text=' '.join(parts)
                    else: self.text=' '.join(parts+[json.loads(rec.PartialResult()).get('partial','')]).strip()
                t=json.loads(rec.FinalResult()).get('text','')
                if t: parts.append(t)
                self.text=' '.join(parts)
        except Exception as e: self.error=str(e)
        finally: self.running=False; self.lock.release()
