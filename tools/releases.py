"""Back up and restore hand-picked film project files from GitHub Releases.

Use python3 tools/releases.py list TAG to list files, or
    python3 tools/releases.py restore TAG [path-fragment]
    python3 tools/releases.py links TAG [path-fragment]  (optional editing paths)
The release index stores the original paths. The downloader validates each part
and the assembled file before making it visible. Never replace an unrelated file.
"""
import hashlib,sys,os,re,json,time,tempfile,subprocess as sp,shutil,threading,concurrent.futures as cf,zlib,struct,select
from pathlib import Path as P
ROOT=P(__file__).resolve().parents[1]
os.chdir(ROOT)
repo='Air-Sage/FirstSky360'
M=1<<20
lock=threading.RLock()
base=P('.git/transfer')
if not (P('.git').is_dir()):base=P('.recovery')
db=P('archive')
public_read=False
def log(*v):
    with lock:print(time.strftime('%m-%d %H:%M:%S'),*v,flush=True)
def require(ok,msg):
    if not ok:raise ValueError(str(msg))
def checkpath(p):
    p=P(p)
    require(str(p).startswith(('film/delivery/','film/work/','film/assets/','docs/','deliver/','work/','archive/')),p)
    require(not(p.is_absolute()or any(v.startswith('.')for v in p.parts)),p)
    require(not any(x.is_symlink()for x in [p,*p.parents]),p)
    require(ROOT in p.resolve().parents,p)
    return p
def dig(v):return hashlib.sha256(v).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as r:
        for a in iter(lambda:r.read(2*M),b''):h.update(a)
    return h.hexdigest()
def save(p,data):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix(p.suffix+'.new')
    with tmp.open('w',encoding='utf8')as w:
        json.dump(data,w,ensure_ascii=False,indent=2);w.write('\n');w.flush();os.fsync(w.fileno())
    tmp.replace(p)
def fetch(url,limit,timeout):
    # Use only a GitHub asset URL or the repository metadata endpoint supplied
    # by this tool. Never send credentials through the anonymous path.
    return sp.run(['curl','-q','-fLsS','--proto','=https','--proto-redir','=https',
        '--connect-timeout','18','--max-time',str(timeout),'--max-filesize',str(limit),
        url],stdout=sp.PIPE,stderr=sp.PIPE,timeout=timeout+5)
def api(s=''):
    for n in range(6):
        try:
            if public_read:r=fetch('https://api.github.com/repos/'+repo+s,12*M,60)
            else:r=sp.run(['gh','api','repos/'+repo+s],stdout=sp.PIPE,stderr=sp.PIPE,timeout=90)
        except sp.TimeoutExpired:
            if n==5:raise RuntimeError('GitHub API timed out')
            continue
        if r.returncode==0:return json.loads(r.stdout)
        if n==5:raise RuntimeError('GitHub API unavailable for '+s.split('?')[0]+'. Check gh auth status.')
        time.sleep(1+n*3)
def check_repository(write=False):
    r=api()
    require(r.get('full_name')==repo and r.get('visibility') in ('public','private'), 'Unexpected GitHub repository')
    if write:
        require(r.get('permissions',{}).get('push') and not r.get('archived'), 'No write access to '+repo)
    return r
def tags(tag):
    require(re.fullmatch(r'[A-Za-z0-9_.-]+',tag) and not tag.startswith('.'),tag)
    return db/(tag+'.json')
def manifest(tag):
    data=json.loads(tags(tag).read_text())
    require(data['repository']==repo and data['release']==tag and data['version']==1,'Manifest mismatch')
    return data
def invent(tag,files,block,allow_single=False):
    out=tags(tag)
    items=manifest(tag)['files'] if out.exists() else []
    known={x['path']:x for x in items}
    names={p['name']for x in items for p in x['parts']}
    for path in files:
        f=checkpath(path)
        require(f.is_file(),f)
        size=f.stat().st_size
        require(0<size<2**34,f)
        if str(f)in known:
            require(sha(f)==known[str(f)]['sha256'],str(f)+' changed since snapshot')
            continue
        h=hashlib.sha256();parts=[];ispress=f.suffix in ('.html','.js','.f32','.npy','.csv','.bin') and size>48*M
        span=size if (allow_single or size<=block) else block
        basekey=f.name if re.fullmatch(r'[0-9a-zA-Z_][0-9a-zA-Z_.-]*',f.name)else 'item-'+dig(str(f).encode())[:12]+f.suffix
        if any(n==basekey or n.startswith(basekey+'.')for n in names):
            basekey=dig(str(f).encode())[:12]+'-'+basekey
        if span==size and not ispress and size>=64*M:
            require(size<2**31 and basekey not in names and len(basekey)<200,basekey)
            digest=sha(f)
            parts=[dict(name=basekey,offset=0,raw=size,size=size,sha256=digest)]
            names.add(basekey)
            entry=dict(path=str(f),bytes=size,mode=f.stat().st_mode&0o777,sha256=digest,encoding='raw',parts=parts)
            require(sha(f)==digest,str(f)+' changed during inventory')
            items.append(entry);known[str(f)]=entry
            continue
        with f.open('rb')as src:
            while src.tell()<size:
                at=src.tell()
                b=src.read(min(span,size-at));require(b,f);h.update(b)
                q=zlib.compress(b,3)if ispress else b
                nm=basekey+(('.part%03d'%len(parts))if size>span else '')+('.zlib'if ispress else '')
                require(nm not in names and len(q)<2**31 and len(nm)<200,nm)
                parts.append(dict(name=nm,offset=at,raw=len(b),size=len(q),sha256=dig(q)))
                names.add(nm)
        entry=dict(path=str(f),bytes=size,mode=f.stat().st_mode&0o777,sha256=h.hexdigest(),encoding='zlib'if ispress else 'raw',parts=parts)
        require(sha(f)==entry['sha256'],str(f)+' changed during inventory')
        items.append(entry);known[str(f)]=entry
    require(len(names)<990,'Choose another release tag')
    save(out,dict(version=1,repository=repo,release=tag,files=items))
    log(tag,'indexed',len(items),'files',len(names),'assets',round(sum(x['bytes']for x in items)/M,1),'MiB')
def matches(tag,pat):
    results=[e for e in manifest(tag)['files'] if not pat or any(s in e['path']for s in pat)]
    require(results,'No matching indexed files')
    for e in results:
        checkpath(e['path'])
        at=0
        for q in e['parts']:
            require(q['offset']==at and re.fullmatch('[A-Za-z0-9_.-]+',q['name']),q['name'])
            at+=q['raw']
        require(at==e['bytes'],e['path'])
    return results
def remotes(tag):
    key=api('/releases/tags/'+tag)['id']
    result={};i=1
    while True:
        page=api('/releases/%d/assets?per_page=100&page=%d'%(key,i))
        for a in page:result[a['name']]=a
        if len(page)<100:return result
        i+=1
def check(q,a):
    require(a and a['state']=='uploaded' and a['name']==q['name'] and a['size']==q['size'] and a.get('digest')=='sha256:'+q['sha256'],'Remote record mismatch '+q['name'])
class PublicAsset:
    """A direct download target from the Git manifest, never a GitHub API receipt."""
    def __init__(self,tag,name):
        tags(tag)
        require(re.fullmatch('[A-Za-z0-9_-][A-Za-z0-9_.-]*',name),'Invalid asset name')
        self.url='https://github.com/'+repo+'/releases/download/'+tag+'/'+name
def asset_url(a,q):
    url=a.url if isinstance(a,PublicAsset) else a['browser_download_url']
    require(re.fullmatch('https://github[.]com/'+re.escape(repo)+'/releases/download/[A-Za-z0-9_.-]+/'+re.escape(q['name']),url),'Unexpected asset host or filename')
    return url
def check_source(q,a):
    if isinstance(a,PublicAsset):
        require(public_read,'Direct downloads are for public restores only')
        asset_url(a,q)
    else:check(q,a)
def large_raw(e,q):
    return (e['encoding']=='raw' and q['offset']==0 and e['bytes']==q['raw']==q['size']
            and q['size']>=64*M and e['sha256']==q['sha256'])
def stream_asset(e,q,a,output=None):
    """Read a single large movie in bounded memory. Reject truncated or altered content."""
    check_source(q,a)
    require(large_raw(e,q),'Streaming applies to whole, uncompressed assets')
    if output is not None:require(output.tell()==0,'Nonempty stream destination')
    if public_read:
        command=['curl','-q','-fLsS','--proto','=https','--proto-redir','=https','--connect-timeout','18',
                 '--max-filesize',str(q['size']),asset_url(a,q)]
    else:
        command=['gh','api','repos/'+repo+'/releases/assets/'+str(a['id']),'-H','Accept: application/octet-stream']
    for attempt in range(4):
        digest=hashlib.sha256();completed=0;good=False;progress=64*M
        child=sp.Popen(command,stdout=sp.PIPE,stderr=sp.DEVNULL)
        try:
            while True:
                if not select.select([child.stdout],[],[],150)[0]:break
                buf=os.read(child.stdout.fileno(),M)
                if not buf:
                    good=(child.wait(timeout=30)==0 and completed==q['size'] and digest.hexdigest()==q['sha256'])
                    break
                if completed+len(buf)>q['size']:break
                if output is not None:output.write(buf)
                completed+=len(buf);digest.update(buf)
                if completed>=progress:
                    log('已读取',q['name'],completed//M,'/',q['size']//M,'MiB')
                    progress+=64*M
        except sp.TimeoutExpired:
            pass
        finally:
            child.stdout.close()
            if child.poll() is None:child.kill()
            child.wait()
            if output is not None and not good:
                output.seek(0);output.truncate()
        if good:return
        if attempt<3:
            log('读取中断，重新核对整个文件',q['name'],completed)
            time.sleep(3+attempt*7)
    raise RuntimeError('Readback failed '+q['name'])
def download(a,q):
    seconds=max(180,q['size']//(160*1024))
    for n in range(5):
        try:
            if public_read:
                x=fetch(asset_url(a,q),q['size'],seconds)
            else:
                x=sp.run(['gh','api','repos/'+repo+'/releases/assets/'+str(a['id']),'-H','Accept: application/octet-stream'],stdout=sp.PIPE,stderr=sp.PIPE,timeout=seconds)
        except sp.TimeoutExpired:continue
        if x.returncode==0 and len(x.stdout)==q['size'] and dig(x.stdout)==q['sha256']:return x.stdout
        if n<4:time.sleep(3+7*n)
    raise RuntimeError('Readback failed '+q['name'])
def decoded(e,q,a):
    check_source(q,a)
    b=download(a,q);raw=zlib.decompress(b)if e['encoding']=='zlib'else b
    require(len(raw)==q['raw'],q['name'])
    return raw
def receipt(tag,q):return base/tag/(q['name']+'.checked')
def signed(tag,q,a):
    p=receipt(tag,q)
    return p.exists() and json.loads(p.read_text())==dict(repo=repo,id=a['id'],name=q['name'],sha256=q['sha256'],size=q['size'])
def remember(tag,q,a):
    save(receipt(tag,q),dict(repo=repo,id=a['id'],name=q['name'],sha256=q['sha256'],size=q['size']))
def localpart(e,q):
    p=checkpath(e['path'])
    with p.open('rb')as f:
        f.seek(q['offset']);b=f.read(q['raw'])
    raw=b if e['encoding']=='raw' else zlib.compress(b,3)
    require(len(raw)==q['size'] and dig(raw)==q['sha256'],str(p)+' changed since indexing')
    return raw
def transmit(tag,e,q):
    name=q['name'];p=checkpath(e['path'])
    with tempfile.TemporaryDirectory(dir=base)as d:
        if name==p.name and e['bytes']==q['size'] and e['encoding']=='raw':
            require(p.stat().st_size==e['bytes'] and sha(p)==q['sha256']==e['sha256'],p)
            target=p
        else:
            raw=localpart(e,q)
            require(shutil.disk_usage(base).free>1650*M+len(raw),'Preserve workspace')
            target=P(d)/name;target.write_bytes(raw)
            del raw
        log('upload',name,round(q['size']/M,2),'MiB')
        attempt=sp.run(['gh','release','upload',tag,str(target),'--repo',repo],stdout=sp.PIPE,stderr=sp.PIPE)
        if attempt.returncode:
            msg=attempt.stderr.decode(errors='ignore')
            log(name,'upload status',re.findall(r'HTTP [0-9]+|timed out|timeout|EOF|reset by peer|already exists|connection refused',msg)[:2])
    return remotes(tag).get(name)
def placeholders(tag):
    file=db/'placeholders.json'
    return json.loads(file.read_text()) if file.exists() and tag=='flight-04' else {}
def mirror(tag,items,op,jobs):
    base.mkdir(parents=True,exist_ok=True)
    check_repository(write=op=='upload')
    assets=remotes(tag)
    replaceable=placeholders(tag)
    def placeholder(p):
        return str(p) in replaceable and p.is_file() and sha(p)==replaceable[str(p)]
    def handle(pair):
        e,q=pair;nm=q['name']
        a=assets.get(nm)
        if a is None and op=='upload':
            for j in range(4):
                if j:
                    time.sleep(j*7);a=remotes(tag).get(nm)
                    if a:break
                a=transmit(tag,e,q)
                if a:break
        check(q,a)
        if op=='status':return
        if signed(tag,q,a) and op!='reread':return
        if large_raw(e,q):
            stream_asset(e,q,a)
            path=checkpath(e['path'])
            if path.is_file():require(sha(path)==q['sha256'],'Bytes differ '+nm)
            remember(tag,q,a);log('readback OK',nm,round(q['size']/M,2),'MiB')
            return
        raw=decoded(e,q,a)
        path=checkpath(e['path'])
        if path.is_file() and not placeholder(path):
            with path.open('rb')as z:z.seek(q['offset']);require(z.read(q['raw'])==raw,'Bytes differ '+nm)
        remember(tag,q,a);log('readback OK',nm,round(q['size']/M,2),'MiB')
    pairs=[(e,q)for e in items for q in e['parts']]
    with cf.ThreadPoolExecutor(max_workers=jobs)as pool:
        futures=[pool.submit(handle,p)for p in pairs]
        err=[]
        for f in cf.as_completed(futures):
            try:f.result()
            except Exception as ex:log('Problem',type(ex).__name__,str(ex)[:145]);err.append(str(ex))
    require(not err,err[:3])
    for e in items:
        path=checkpath(e['path'])
        if path.is_file() and not placeholder(path):require(sha(path)==e['sha256'],path)
    log(tag,op,'complete',len(pairs),'assets')
def plan(tag,entries,target=ROOT):
    """Check every destination before starting a multi-file transfer."""
    replaceable=placeholders(tag)
    pending=0; kept=0; incoming=0
    for e in entries:
        f=checkpath(e['path'])
        p=target/f
        require(not any(v.is_symlink()for v in [p,*p.parents]),p)
        if p.exists():
            require(p.is_file(),p)
            digest=sha(p)
            if digest==e['sha256']:
                kept+=1
                continue
            require(digest==replaceable.get(str(f)),'本地文件与归档版本不同，已保留 '+str(f))
        tmp=p.with_suffix(p.suffix+'.recovering')
        require(not tmp.is_symlink(),tmp)
        size=0
        if tmp.exists():
            require(tmp.is_file()and tmp.stat().st_nlink==1,tmp)
            size=tmp.stat().st_size
            require(size in [q['offset'] for q in e['parts']]+[e['bytes']],'有不完整的临时文件，请先保留并移走 '+str(tmp))
        pending+=1
        incoming+=e['bytes']-size
    free=shutil.disk_usage(target).free
    log(f'{tag} · 已有 {kept} 个文件，待恢复 {pending} 个，另需 {incoming/M:.1f} MiB，磁盘可用 {free/M:.1f} MiB。')
    return incoming,free
def restore(tag,entries,target=ROOT):
    incoming,free=plan(tag,entries,target)
    if incoming:require(free>incoming+256*M,'空间不足，可在版本标签后加文件名，仅恢复选中的文件。')
    # Public download links are deterministic. A shared anonymous API quota
    # must not be required to fetch data verified against the Git manifest.
    if public_read:
        assets={q['name']:PublicAsset(tag,q['name']) for e in entries for q in e['parts']}
    else:
        check_repository();assets=remotes(tag)
    for e in entries:
        for q in e['parts']:
            a=assets.get(q['name'])
            if not public_read:
                require(a and a['state']=='uploaded','归档分段尚未就绪，请稍后再试。'+q['name'])
            check_source(q,a)
    replaceable=placeholders(tag)
    # Restore media first. A partially restored edition keeps its archive page.
    for e in sorted(entries,key=lambda e: (e['path']in replaceable, '00_初次飞行' in e['path'])):
        f=checkpath(e['path'])
        p=target/f
        expected=None
        if p.exists():
            if sha(p)==e['sha256']:
                log('already present',p);continue
            expected=replaceable.get(str(f))
            require(expected and not p.is_symlink() and sha(p)==expected,
                    'Local changes, retaining '+str(p))
        p.parent.mkdir(exist_ok=True,parents=True)
        for v in [p,*p.parents]:require(not v.is_symlink(),v)
        temp=p.with_suffix(p.suffix+'.recovering')
        require(not temp.is_symlink(),temp)
        if temp.exists():
            require(temp.is_file() and temp.stat().st_nlink==1,temp)
            size=temp.stat().st_size
            if size not in [q['offset']for q in e['parts']]+[e['bytes']]:
                require(False,'Incomplete recovery file '+str(temp)+'. Preserve or move it, then retry.')
        with temp.open('ab')as w:
            for q in e['parts']:
                if w.tell()>q['offset']:continue
                require(w.tell()==q['offset'],q['name'])
                require(shutil.disk_usage(p.parent).free>q['raw']+256*M,'Local disk low')
                a=assets[q['name']]
                if large_raw(e,q):
                    stream_asset(e,q,a,w)
                else:
                    w.write(decoded(e,q,a))
                w.flush();os.fsync(w.fileno())
                log('restored part',q['name'])
        require(sha(temp)==e['sha256'] and temp.stat().st_size==e['bytes'],temp)
        temp.chmod(e['mode']&0o755)
        if expected:
            require(not p.is_symlink() and sha(p)==expected,'Local archive page modified during restore')
            temp.replace(p)
        else:
            os.link(temp,p);temp.unlink()
        log('restored',f)
def link_work(tag,entries,target=ROOT):
    """Rebuild selected editing paths after restore. Never relink an existing file."""
    mapping=json.loads(checkpath(db/'links.json').read_text()).get(tag,{})
    planned=[];seen=set()
    def project_file(raw):
        rel=checkpath(raw)
        p=target/rel
        require(not any(v.is_symlink() for v in [p,*p.parents]),rel)
        require(target.resolve() in p.resolve().parents,rel)
        return p
    def verified(p,e):
        return p.is_file() and p.stat().st_size==e['bytes'] and sha(p)==e['sha256']
    # Check all source digests and destinations before creating any directories.
    for e in entries:
        if e['path'] not in mapping:continue
        src=project_file(e['path'])
        require(src.suffix=='.mp4' and verified(src,e),'请先恢复未经修改的影片 '+e['path'])
        for out in mapping[e['path']]:
            dst=project_file(out)
            require(out.startswith('film/work/') and dst.name==src.name and dst!=src and dst not in seen,out)
            seen.add(dst)
            if dst.exists():
                require(dst.is_file() and (dst.samefile(src) or verified(dst,e)),'保留已有的工程文件 '+out)
                continue
            planned.append((e,out))
    require(seen,'所选文件没有需要还原的工作路径。')
    for e,out in planned:
        dst=project_file(out)
        dst.parent.mkdir(exist_ok=True,parents=True)
        src=project_file(e['path'])
        require(verified(src,e),src)
        os.link(src,project_file(out),follow_symlinks=False)
        require(dst.samefile(src),dst)
        log('linked',out)
    log(tag,'工作路径',len(seen),'个，新增',len(planned),'个硬链接。')
    return len(planned)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['index','list','plan','status','upload','verify','reread','restore','links'])
    p.add_argument('tag')
    p.add_argument('files',nargs='*')
    p.add_argument('-j','--jobs',type=int,default=2)
    p.add_argument('--block',type=int,default=48)
    p.add_argument('--single',action='store_true')
    p.add_argument('--anonymous',action='store_true',help='Restore public assets using curl without a GitHub login')
    a=p.parse_args()
    if a.anonymous and a.action!='restore':p.error('--anonymous applies to restore only')
    if a.action=='restore':
        public_read=(a.anonymous or not shutil.which('gh') or
            sp.run(['gh','auth','status','--active'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode!=0)
    require(1<=a.jobs<=6 and 1<=a.block<=256,'Invalid transfer settings')
    if a.action=='index':invent(a.tag,a.files,a.block*M,a.single)
    else:
        entries=matches(a.tag,a.files)
        if a.action=='list':
            for e in entries:print(e['path'],e['bytes'],e['sha256'])
        elif a.action=='plan':plan(a.tag,entries)
        elif a.action in ('restore','links'):
            try:(restore if a.action=='restore' else link_work)(a.tag,entries)
            except (OSError,RuntimeError,ValueError) as exc:sys.exit(str(exc))
        else:mirror(a.tag,entries,a.action,a.jobs)
