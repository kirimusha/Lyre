from __future__ import annotations
import argparse, difflib, json, os, secrets, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from agent import Session,Model
from voice import Voice
ROOT=Path(__file__).resolve().parent
sessions={}; voice=Voice(); TOKEN=secrets.token_urlsafe(24)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,value,status=200,ctype='application/json'):
        data=json.dumps(value,ensure_ascii=False).encode() if ctype=='application/json' else value
        self.send_response(status); self.send_header('Content-Type',ctype+'; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'):
            return self.send({'error':'Недопустимый Host'},403)
        if self.path=='/': return self.send((ROOT/'static/index.html').read_bytes().replace(b'__TOKEN__',TOKEN.encode()),ctype='text/html')
        if self.path in ('/app.js','/style.css','/marked.js'):
            return self.send((ROOT/'static'/self.path[1:]).read_bytes(),ctype='text/javascript' if self.path.endswith('.js') else 'text/css')
        self.send({'error':'Не найдено'},404)
    def do_POST(self):
        if self.headers.get('X-Lyre-Token')!=TOKEN: return self.send({'error':'Перезагрузи страницу Лиры'},403)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if length>100000: raise ValueError('Слишком большой запрос')
            data=json.loads(self.rfile.read(length) or b'{}'); sid=data.get('session'); s=sessions.get(sid)
            if self.path=='/api/start':
                s=Session(data['path']); sid=secrets.token_urlsafe(16); sessions[sid]=s
                return self.send({'session':sid,'name':s.repo.root.name,'files':s.repo.files(),'model':s.model.name})
            if self.path=='/api/config':
                return self.send({'model':Model().name,'provider':Model().api,'defaultRepo':os.getenv('LYRE_DEFAULT_REPO',str(ROOT/'original'))})
            if self.path=='/api/voice/start':
                if voice.running: raise ValueError('Запись уже идёт')
                threading.Thread(target=voice.capture,daemon=True).start(); return self.send({'ok':True})
            if self.path=='/api/voice/stop': voice.stop.set(); return self.send({'ok':True})
            if self.path=='/api/voice/state': return self.send({'running':voice.running,'text':voice.text,'error':voice.error})
            if not s: raise ValueError('Сначала выбери репозиторий')
            if self.path=='/api/chat':
                if s.busy: raise ValueError('Дождись завершения текущего запроса')
                text=data.get('text','').strip()
                if not text: raise ValueError('Введи или запиши запрос')
                # Set busy synchronously so the first state poll cannot miss the worker.
                s.busy=True
                threading.Thread(target=s.run,args=(text,),daemon=True).start(); return self.send({'ok':True})
            if self.path=='/api/state':
                try: old=s.repo.read('README.md',track=False)['content']; old='\n'.join(line.split(': ',1)[1] for line in old.splitlines())
                except (ValueError,OSError): old=''
                diff=''.join(difflib.unified_diff(old.splitlines(True),s.draft.splitlines(True),fromfile='README.md',tofile='README.lyre.md'))
                return self.send({'busy':s.busy,'reply':s.reply,'error':s.error,'trace':s.trace,'draft':s.draft,'evidence':s.evidence,'diff':diff,'revision':s.revision})
            if self.path=='/api/source': return self.send(s.repo.read(data['path'],track=False))
            if self.path=='/api/save':
                if s.busy or not s.draft: raise ValueError('Сначала дождись готового черновика')
                if data.get('confirm') is not True: raise ValueError('Нужно подтверждение сохранения')
                if data.get('revision')!=s.revision: raise ValueError('Черновик изменился. Просмотри новую версию.')
                target=s.repo.root/'README.lyre.md'
                if target.is_symlink(): raise ValueError('Нельзя сохранять по символической ссылке')
                # Exclusive create prevents accidental overwriting of earlier drafts.
                if target.exists(): target=s.repo.root/f'README.lyre.{time.time_ns()}.md'
                with target.open('x',encoding='utf-8') as f: f.write(s.draft)
                return self.send({'path':str(target)})
            self.send({'error':'Не найдено'},404)
        except (ValueError,KeyError,OSError,TypeError) as e: self.send({'error':str(e)},400)
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8765); args=parser.parse_args()
    print(f'Лира: http://127.0.0.1:{args.port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
