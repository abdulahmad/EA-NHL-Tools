#!/usr/bin/env python3
"""Tiny local server for the Sprite Tagger. Run:  python serve.py   (Windows: double-click serve.cmd)

Serves this folder on http://127.0.0.1:8765/ and lets the page save tag files in place:
PUT /save/data/<name>.json writes Sprite-Tagger/data/<name>.json (only .json files inside data/).
Only listens on 127.0.0.1. Commit the changed data/*.json with git as usual."""
import http.server,os,sys,json,webbrowser,threading
ROOT=os.path.dirname(os.path.abspath(__file__));DATA=os.path.join(ROOT,'data')
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 8765
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k):super().__init__(*a,directory=ROOT,**k)
    def end_headers(s):s.send_header('Cache-Control','no-store');super().end_headers()
    def do_PUT(s):
        if not s.path.startswith('/save/data/'):return s.send_error(403)
        name=os.path.basename(s.path[len('/save/data/'):])
        if not name.endswith('.json') or name!=s.path[len('/save/data/'):]:return s.send_error(403)
        body=s.rfile.read(int(s.headers.get('Content-Length',0)))
        try:json.loads(body)
        except Exception as e:return s.send_error(400,'not JSON: %s'%e)
        p=os.path.join(DATA,name);tmp=p+'.tmp'
        open(tmp,'wb').write(body.replace(b'\r\n',b'\n'));os.replace(tmp,p)
        s.send_response(200);s.send_header('Content-Type','application/json');s.end_headers()
        s.wfile.write(json.dumps({'saved':'data/'+name,'bytes':len(body)}).encode())
    def log_message(s,fmt,*a):
        if s.command=='PUT':sys.stderr.write('saved %s\n'%s.path)
if __name__=='__main__':
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H)
    url='http://127.0.0.1:%d/'%PORT;print('Sprite Tagger:',url,' (Ctrl+C to stop)')
    if '--no-browser' not in sys.argv:threading.Timer(0.5,lambda:webbrowser.open(url)).start()
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
