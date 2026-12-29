"""Verify the complete archive through an ephemeral loopback-only server."""
from serve import Archive,ThreadingHTTPServer,Handler
from pathlib import Path as P
import sys,threading,subprocess as sp
sys.path.insert(0,'src/v2')
from cloud_target import dest as vr_root
dry='--dry' in sys.argv
src=P('work/theater/test04.html' if dry else vr_root/'FirstFlight_05_Review.html').resolve()
master=P('work/theater/dry.mp4' if dry else vr_root/'FirstFlight_05_8K_360.mp4').resolve()
report='work/theater/dry-archive.json' if dry else 'work/theater/verified-archive.json'
with ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
    srv.hostnames={x+':'+str(srv.server_port) for x in ['localhost','127.0.0.1']}
    srv.arc=Archive(src);srv.arc_file=src;srv.arc_lock=threading.Lock()
    task=threading.Thread(target=srv.serve_forever,daemon=True)
    task.start()
    try:
        sp.run([sys.executable,'-Bu','src/theater/check_archive.py',str(srv.server_port),'--width','1280' if dry else '3840','--master',str(master),'--report',report],check=True)
    finally:
        srv.shutdown();task.join()
