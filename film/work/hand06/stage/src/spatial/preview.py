"""Optional loopback preview for the two standalone study pages. The offline document also opens directly from Finder."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import shutil,sys
directory=Path(__file__).resolve().parents[2]/'delivery'
item=directory/'FirstFlight_Trajectory.html'
paths={'/':item,'/index.html':item,'/'+item.name:item,'/FirstFlight_Performer.html':directory/'FirstFlight_Performer.html'}
class Preview(BaseHTTPRequestHandler):
    def do_HEAD(self):self.do_GET(True)
    def do_GET(self,head=False):
        item=paths.get(self.path.split('?',1)[0])
        if not item or not item.is_file() or item.is_symlink():return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=UTF-8')
        self.send_header('Content-Length',str(item.stat().st_size))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        if head:return
        with item.open('rb') as f:
            try:shutil.copyfileobj(f,self.wfile,1024*1024)
            except (BrokenPipeError,ConnectionResetError):pass
port=int(sys.argv[1]) if len(sys.argv)>1 else 8679
srv=ThreadingHTTPServer(('127.0.0.1',port),Preview)
print('http://127.0.0.1:%d/?play=1&view=local'%port,flush=True)
srv.serve_forever()

