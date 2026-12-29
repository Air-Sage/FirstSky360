"""Range-capable loopback preview of the standalone FirstFlight_Review.html.

No directory listing or network access. The self-contained archive is read in
small chunks. Fast starts and seeks do not require a second copy of the movies.
"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from functools import lru_cache
from urllib.parse import quote
import argparse,base64,bisect,json,mmap,os,re,threading
ROOT=Path(__file__).resolve().parents[2]
OPEN=b'<script type="application/octet-stream">'
END=b'</script>'
MARK=b'<script>archive.begin("'
PREPARE="""
<script>
(async function streamLocalFiles(){
 try {
  const revision='?v=__FLIGHT_REVISION__';
  for (const [i,clip] of films.entries()){
   clip.preload='auto';
   clip.src=['/original.mp4','/studio.mp4'][i]+revision;
   clip.load();
  }
  if(config.orbit)orbitURL='/spatial.html'+revision;
  const res=await fetch('/reference.mp4'+revision,{cache:'no-store'});
  if (!res.ok)throw Error(res.status);
  const n=Number(res.headers.get('content-length'));
  const bytes=new Uint8Array(n);
  const reader=res.body.getReader();
  let pos=0;
  while(true){
   const {done,value}=await reader.read();
   if(done)break;
   bytes.set(value,pos);pos+=value.byteLength;
   $('percent').textContent=Math.round(100*pos/n)+'%';
  }
  if(pos!==n)throw Error('size');
  comparison.bytes=bytes;
  checkReady();
 }catch(e){
  notice('本机预览未能完成加载。可以用浏览器直接打开 FirstFlight_Review.html。',true);
 }
})();
</script>
</body></html>
""".encode('utf-8')

class LocalFile:
    def __init__(self,path):
        self.path=path
        self.size=path.stat().st_size
    def read(self,archive,lo,hi):
        with self.path.open('rb') as f:
            f.seek(lo);left=hi-lo
            while left>0:
                data=f.read(min(left,1024**2))
                if not data:return
                yield data
                left-=len(data)

# Exact paths used by the local index only. Never resolve a request as a file path.
EXTRAS={('/'+n):ROOT/'delivery'/n for n in (
  'FirstFlight_Trajectory.html','FirstFlight_Performer.html','FirstFlight_Frames.html','FirstFlight_8K_360.mp4',
  'FirstFlight_1080p_EN_ZH.mp4','FirstFlight_IcePass_Compare.mp4','FirstFlight_IcePass_Sample_4K_360.mp4',
  'FirstFlight_Global_1080p.mp4','FirstFlight_Studio_1080p.mp4','FirstFlight_Rim_1080p.mp4','FirstFlight_RimMotion.mp4','FirstFlight_Climb_1080p.mp4','FirstFlight_Fist_1080p.mp4','FirstFlight.zh-Hans.srt',
  'FirstFlight_Camera.blend','FirstFlight_Speed.csv','FirstFlight_Shots.csv',
  'FirstFlight_Frames.csv','FirstFlight_IcePass_Frames.csv','FirstFlight_IcePass.csv','FirstFlight_Studio_Cuts.csv','FirstFlight_Studio_Frames.csv')}
EXTRAS['/guide']=ROOT/'delivery/00_初次飞行.html'
EXTRAS[quote('/00_初次飞行.html')]=EXTRAS['/guide']
# Only literal names can redirect, including the two legacy on-disk aliases.
# Do not open a symlink or redirect to a client-supplied value.
REDIRECTS={
    '/FirstFlight_IcePass_8K_360.mp4':'/FirstFlight_8K_360.mp4',
    '/FirstFlight_IcePass.zh-Hans.srt':'/FirstFlight.zh-Hans.srt',
    '/continuous.mp4':'/original.mp4',
}

class Stream:
    def __init__(self,pieces):
        self.marks=[];self.blocks=[];self.size=0
        for part in pieces:
            for b0,b1,size in part:
                self.marks.append(self.size)
                self.blocks.append((b0,b1,size))
                self.size+=size
    def read(self,archive,lo,hi):
        pos=lo
        while pos<hi:
            i=bisect.bisect_right(self.marks,pos)-1
            first,last,size=self.blocks[i]
            data=archive.decode(first,last)
            assert len(data)==size
            start=pos-self.marks[i]
            chunk=data[start:min(len(data),start+(hi-pos))]
            assert chunk
            yield chunk
            pos+=len(chunk)

class Archive:
    @staticmethod
    def revision(stat):
        return f'{stat.st_ino:x}-{stat.st_mtime_ns:x}-{stat.st_size:x}'

    def __init__(self,path):
        self.fd=path.open('rb')
        self.version=self.revision(os.fstat(self.fd.fileno()))
        data=self.blob=mmap.mmap(self.fd.fileno(),0,access=mmap.ACCESS_READ)
        def find(needle,start=0):
            x=data.find(needle,start)
            if x<0:raise ValueError('Incomplete local archive')
            return x
        p=find(MARK)
        shell=data[:p]
        config=json.loads(shell.split(b'const config = ',1)[1].split(b';\n',1)[0])
        parts={}
        while p>=0:
            start=p+len(MARK);end=find(b')</script>',start)
            key,num=data[start:end].split(b'",')
            key=key.decode();target=int(num)
            blocks=[];size=0;pos=end
            while size<target:
                l=find(OPEN,pos)+len(OPEN)
                r=find(END,l)
                length=(r-l)//4*3-int(data[r-1]==61)-int(data[r-2]==61)
                blocks.append((l,r,length))
                size+=length;pos=r+len(END)
            if size!=target:raise ValueError('Archive size mismatch for '+key)
            parts[key]=blocks
            p=data.find(MARK,pos)
        shell=shell.replace(b"media-src blob:; frame-src blob:;",b"media-src 'self' blob:; frame-src 'self' blob:; connect-src 'self';")
        self.index=shell+PREPARE.replace(b'__FLIGHT_REVISION__',self.version.encode())
        self.media={'/reference.mp4':Stream([parts['reference']])}
        if 'orbit' in parts:self.media['/spatial.html']=Stream([parts['orbit']])
        for name,layout in zip(['/original.mp4','/studio.mp4'],config['layouts']):
            self.media[name]=Stream([parts[k] for k in layout])
        print('Local media sizes', {k:v.size for k,v in self.media.items()},flush=True)

    @lru_cache(maxsize=18)
    def decode(self,a,b):
        return base64.b64decode(self.blob[a:b],validate=True)

def bounds(header,size):
    if not header:return 0,size,200
    match=re.fullmatch(r'bytes=(\d*)-(\d*)',header.strip())
    if not match:raise ValueError
    x,y=match.groups()
    if not x:
        if not y:raise ValueError
        start=max(0,size-int(y));end=size
    else:start=int(x);end=min(size,int(y)+1 if y else size)
    if not 0<=start<end<=size:raise ValueError
    return start,end,206

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def handle(self):
        # A seek can cancel the response during headers, body or the next
        # keep-alive read. A disconnected tab is not a corrupt media file.
        try:super().handle()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, TimeoutError):
            self.close_connection=True
    def log_message(self,fmt,*args):
        if len(args)<2 or str(args[1]) not in ('200','206','307'):super().log_message(fmt,*args)
    def do_HEAD(self):self.do_GET()
    def current_archive(self):
        # build.py publishes by atomic rename. Reopen a replacement once, while
        # active responses retain the reader they started with until complete.
        server=self.server
        if not hasattr(server,'arc_file'):return server.arc
        with server.arc_lock:
            if Archive.revision(server.arc_file.stat())!=server.arc.version:
                replacement=Archive(server.arc_file)
                server.arc.decode.cache_clear()
                server.arc=replacement
            return server.arc
    def do_GET(self):
        if self.headers.get('Host','').lower() not in self.server.hostnames:return self.send_error(403)
        resource=self.path.partition('?')[0]
        if resource=='/favicon.ico':
            self.send_response(204)
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            return
        doc=resource in ('/','/index.html','/FirstFlight_Review.html')
        try:source=self.current_archive() if doc else self.server.arc
        except (OSError,ValueError,KeyError,IndexError):
            return self.send_error(503,'Review is being updated')
        if not doc and resource not in source.media and resource not in EXTRAS and resource not in REDIRECTS:return self.send_error(404)
        page=resource in EXTRAS and EXTRAS[resource].suffix=='.html'
        if not doc and not page and self.headers.get('Sec-Fetch-Site','') not in ('','same-origin','none'):return self.send_error(403)
        if resource in source.media and hasattr(self.server,'arc_file') and '?v=' in self.path:
            if self.path.partition('?v=')[2]!=source.version:
                return self.send_error(409,'Review changed. Reload this page.')
        if resource in REDIRECTS:
            self.send_response(307)
            self.send_header('Location',REDIRECTS[resource])
            self.send_header('Content-Length','0')
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            return
        if resource in EXTRAS:
            path=EXTRAS[resource]
            if not path.is_file() or path.is_symlink():return self.send_error(404)
            stream=LocalFile(path)
        else:stream=None if doc else source.media[resource]
        size=stream.size if stream else len(source.index)
        try:first,last,code=bounds(self.headers.get('Range'),size)
        except ValueError:
            self.send_response(416)
            self.send_header('Content-Range','bytes */%d'%size)
            self.send_header('Content-Length','0');self.end_headers();return
        self.send_response(code)
        if code==206:self.send_header('Content-Range',f'bytes {first}-{last-1}/{size}')
        typ={'.mp4':'video/mp4','.csv':'text/csv; charset=UTF-8','.srt':'application/x-subrip','.blend':'application/octet-stream'}.get(Path(resource).suffix,'text/html; charset=UTF-8')
        self.send_header('Content-Type',typ)
        if resource.endswith(('.csv','.srt','.blend')):self.send_header('Content-Disposition','attachment; filename="'+resource[1:]+'"')
        self.send_header('Content-Length',str(last-first))
        self.send_header('Accept-Ranges','bytes')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Frame-Options','SAMEORIGIN' if resource=='/spatial.html' else 'DENY')
        if resource=='/spatial.html':
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'")
        self.end_headers()
        if self.command=='HEAD':return
        if doc:self.wfile.write(source.index[first:last])
        else:
            for chunk in stream.read(source,first,last):self.wfile.write(chunk)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('port',type=int,nargs='?',default=8680)
    p.add_argument('--test',action='store_true')
    a=p.parse_args()
    src=ROOT/('work/theater/review_test.html' if a.test else 'delivery/FirstFlight_Review.html')
    server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    server.hostnames={x+':'+str(server.server_port) for x in ['localhost','127.0.0.1']}
    server.arc=Archive(src)
    server.arc_file=src
    server.arc_lock=threading.Lock()
    print(f'http://127.0.0.1:{server.server_port}/',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':main()
