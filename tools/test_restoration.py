"""Offline regression tests for the macOS recovery launcher.
Run with python3 -B tools/test_restoration.py. The project is never modified.
"""
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import json,os,sys,unittest,tempfile,zlib
import releases as r

class Recovery(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        root=stack.enter_context(tempfile.TemporaryDirectory())
        self.dest=Path(root).resolve()
        self.tag='flight-04'
        self.files={};self.payload={};self.known={}
        self.real_download=r.download
        stack.enter_context(patch.object(r,'check_repository',lambda:None))
        stack.enter_context(patch.object(r,'remotes',lambda tag:self.files))
        stack.enter_context(patch.object(r,'download',lambda a,q:self.payload[q['name']]))
        stack.enter_context(patch.object(r,'placeholders',lambda tag:self.known))
        stack.enter_context(patch.object(r,'log',lambda *values:None))
    def case(self,name,contents,packing=False,mode=0o644,chunk=7):
        path='film/delivery/04_远跃与太空/'+name
        parts=[]
        for n in range(0,len(contents),chunk):
            part=contents[n:n+chunk]
            buf=zlib.compress(part,3)if packing else part
            key='asset'+str(len(self.files))
            q=dict(name=key,offset=n,raw=len(part),size=len(buf),sha256=r.dig(buf))
            self.payload[key]=buf
            self.files[key]=dict(name=key,state='uploaded',id=len(self.files),size=len(buf),digest='sha256:'+q['sha256'])
            parts.append(q)
        p=self.dest/path
        p.parent.mkdir(exist_ok=True,parents=True)
        return p,dict(path=path,bytes=len(contents),mode=mode,sha256=r.dig(contents),encoding='zlib'if packing else 'raw',parts=parts)
    def test_resume(self):
        raw='双手慢放，同时检查拇指和指尖。'.encode()
        for z in [True,False]:
            p,e=self.case(str(z)+'.command',raw,z,0o755)
            tmp=p.with_suffix('.command.recovering')
            tmp.write_bytes(raw[:14])
            self.assertEqual(r.plan(self.tag,[e],self.dest)[0],len(raw)-14)
            r.restore(self.tag,[e],self.dest)
            self.assertEqual(p.read_bytes(),raw)
            self.assertTrue(os.access(p,os.X_OK))
            self.assertFalse(tmp.exists())
            self.assertEqual(r.plan(self.tag,[e],self.dest)[0],0)
    def test_local_edit_prevents_any_writes(self):
        a,first=self.case('1.mp4',b'film')
        b,second=self.case('2.mp4',b'film2')
        b.write_bytes(b'edited')
        with self.assertRaises(ValueError):r.restore(self.tag,[first,second],self.dest)
        self.assertFalse(a.exists())
        self.assertEqual(b.read_bytes(),b'edited')
    def test_only_exact_historical_page_can_be_replaced(self):
        p,e=self.case('index.html',b'complete page',True)
        self.known[e['path']]=r.dig(b'archive')
        p.write_bytes(b'archive+annotations')
        with self.assertRaises(ValueError):r.restore(self.tag,[e],self.dest)
        p.write_bytes(b'archive')
        r.restore(self.tag,[e],self.dest)
        self.assertEqual(p.read_bytes(),b'complete page')
    def test_pending_asset_prevents_partial_tree(self):
        a,x=self.case('1.mp4',b'first')
        b,y=self.case('2.mp4',b'second')
        self.files[y['parts'][0]['name']]['state']='starter'
        with self.assertRaises(ValueError):r.restore(self.tag,[x,y],self.dest)
        self.assertFalse(a.exists() or b.exists())
    def test_bad_bytes_do_not_replace_original(self):
        p,e=self.case('original.html',b'restored')
        self.known[e['path']]=r.dig(b'archive')
        p.write_bytes(b'archive')
        self.payload[e['parts'][0]['name']]=b'changed'
        with self.assertRaises(ValueError):r.restore(self.tag,[e],self.dest)
        self.assertEqual(p.read_bytes(),b'archive')
    def stream(self, result):
        # Real pipes, a small test threshold and no connection to GitHub.
        run=r.sp.Popen
        responses=iter(result)
        def child(command,**options):
            if r.public_read:
                self.assertEqual(command[:2],['curl','-q'])
                self.assertEqual(command[-1],'https://github.com/'+r.repo+'/releases/download/flight-04/asset0')
            else:self.assertEqual(command[:2],['gh','api'])
            data=next(responses)
            return run([sys.executable,'-c','import sys;sys.stdout.buffer.write('+repr(data)+')'],**options)
        self.enterContextCompat(patch.object(r,'M',1))
        self.enterContextCompat(patch.object(r.sp,'Popen',child))
        self.enterContextCompat(patch.object(r.time,'sleep',lambda _:None))
    def enterContextCompat(self,ctx):
        ctx.__enter__()
        self.addCleanup(ctx.__exit__,None,None,None)
    def test_stream_retries_without_appending_partial_data(self):
        data=bytes(range(96))
        p,e=self.case('whole.mp4',data,chunk=96)
        self.stream([data[:3],data+b'tail',b'_'*96,data])
        r.restore(self.tag,[e],self.dest)
        self.assertEqual(p.read_bytes(),data)
        self.assertFalse(p.with_suffix('.mp4.recovering').exists())
    def test_corrupt_stream_leaves_a_retryable_target(self):
        data=bytes(range(96))
        p,e=self.case('whole.mp4',data,chunk=96)
        self.stream([data[::-1]]*4)
        with self.assertRaises(RuntimeError):r.restore(self.tag,[e],self.dest)
        self.assertFalse(p.exists())
        self.assertEqual(p.with_suffix('.mp4.recovering').stat().st_size,0)
    def test_anonymous_asset_host_and_filename(self):
        _,e=self.case('whole.mp4',b'x')
        q=e['parts'][0]
        url='https://github.com/'+r.repo+'/releases/download/flight-04/'+q['name']
        self.assertEqual(r.asset_url(dict(browser_download_url=url),q),url)
        for bad in [url+'x',url.replace('github.com','example.com'),url.replace('https:', 'http:')]:
            with self.assertRaises(ValueError):r.asset_url(dict(browser_download_url=bad),q)
    def anonymous(self):
        self.enterContextCompat(patch.object(r,'public_read',True))
        self.enterContextCompat(patch.object(r,'check_repository',side_effect=AssertionError('API request')))
        self.enterContextCompat(patch.object(r,'remotes',side_effect=AssertionError('API request')))
        self.enterContextCompat(patch.object(r,'download',self.real_download))
        self.enterContextCompat(patch.object(r.time,'sleep',lambda _:None))
    def test_public_restore_is_independent_of_api_quota(self):
        self.anonymous()
        data=b'public release with compressed parts'
        p,e=self.case('movies.html',data,packing=True)
        def fetch(url,limit,timeout):
            key=url.rsplit('/',1)[-1]
            self.assertEqual(url,'https://github.com/'+r.repo+'/releases/download/'+self.tag+'/'+key)
            self.assertEqual(limit,len(self.payload[key]))
            return r.sp.CompletedProcess([],0,stdout=self.payload[key])
        with patch.object(r,'fetch',side_effect=fetch)as get:
            r.restore(self.tag,[e],self.dest)
            r.restore(self.tag,[e],self.dest)
            self.assertEqual(get.call_count,len(e['parts']))
        self.assertEqual(p.read_bytes(),data)
    def test_anonymous_bad_part_never_replaces_file(self):
        self.anonymous()
        p,e=self.case('sample.mp4',b'abc')
        with patch.object(r,'fetch',return_value=r.sp.CompletedProcess([],0,stdout=b'bad')):
            with self.assertRaises(RuntimeError):r.restore(self.tag,[e],self.dest)
        self.assertFalse(p.exists())
        self.assertEqual(p.with_suffix('.mp4.recovering').stat().st_size,0)
    def test_anonymous_full_movie_retries_corruption(self):
        self.anonymous()
        data=bytes(range(96))
        p,e=self.case('full.mp4',data,chunk=96)
        self.stream([data[::-1],data])
        r.restore(self.tag,[e],self.dest)
        self.assertEqual(p.read_bytes(),data)
    def test_invalid_direct_targets(self):
        for tag,name in [('..','part'),('flight-06','../file'),('flight-06','..'),('a/b','clip'),('ok','x?query')]:
            with self.assertRaises(ValueError):r.PublicAsset(tag,name)
        q=dict(name='a.mp4')
        with self.assertRaises(ValueError):r.check_source(q,r.PublicAsset(self.tag,'a.mp4'))
        self.anonymous()
        with self.assertRaises(ValueError):r.check_source(q,r.PublicAsset(self.tag,'b.mp4'))
    def link_map(self,mapping):
        original=Path.read_text
        def read(path,*a,**kw):
            if path==r.db/'links.json':return json.dumps({self.tag:mapping})
            return original(path,*a,**kw)
        self.enterContextCompat(patch.object(Path,'read_text',read))
    def test_work_links_are_optional_and_repeatable(self):
        p,e=self.case('old.mp4',b'old')
        dest='film/work/test/old.mp4'
        self.link_map({e['path']:[dest]})
        r.restore(self.tag,[e],self.dest)
        other=self.dest/dest
        self.assertFalse(other.exists())
        self.assertEqual(r.link_work(self.tag,[e],self.dest),1)
        self.assertTrue(other.samefile(p))
        self.assertEqual(r.link_work(self.tag,[e],self.dest),0)
        other.unlink()
        other.write_bytes(b'old')
        self.assertEqual(r.link_work(self.tag,[e],self.dest),0)
        self.assertFalse(other.samefile(p))
    def test_link_preflight_keeps_changes(self):
        p,x=self.case('one.mp4',b'first')
        q,y=self.case('two.mp4',b'second')
        a='film/work/test/one.mp4';b='film/work/test/two.mp4'
        self.link_map({x['path']:[a],y['path']:[b]})
        r.restore(self.tag,[x,y],self.dest)
        other=self.dest/b
        other.parent.mkdir(parents=True);other.write_bytes(b'changes')
        with self.assertRaises(ValueError):r.link_work(self.tag,[x,y],self.dest)
        self.assertEqual(other.read_bytes(),b'changes')
        self.assertFalse((self.dest/a).exists())
        other.unlink()
        q.write_bytes(b'edited')
        with self.assertRaises(ValueError):r.link_work(self.tag,[x,y],self.dest)
        self.assertFalse((self.dest/a).exists() or other.exists())
    def test_link_refuses_traversal_and_symlink_parent(self):
        p,e=self.case('one.mp4',b'film')
        dst='film/work/test/one.mp4'
        mapping={e['path']:[dst]}
        self.link_map(mapping)
        r.restore(self.tag,[e],self.dest)
        parent=(self.dest/dst).parent
        parent.parent.mkdir(parents=True)
        parent.symlink_to(self.dest,target_is_directory=True)
        with self.assertRaises(ValueError):r.link_work(self.tag,[e],self.dest)
        self.assertFalse((self.dest/'one.mp4').exists())
        for path in ['film/work/../one.mp4','film/delivery/one.mp4','film/work/renamed.mp4']:
            mapping[e['path']]=[path]
            with self.assertRaises(ValueError):r.link_work(self.tag,[e],self.dest)
    def test_no_aliases_or_traversal(self):
        p,e=self.case('1.mp4',b'first')
        outside=self.dest/'existing.html'
        outside.write_bytes(b'keep')
        tmp=p.with_suffix('.mp4.recovering')
        tmp.symlink_to(outside)
        with self.assertRaises(ValueError):r.restore(self.tag,[e],self.dest)
        tmp.unlink()
        os.link(outside,tmp)
        with self.assertRaises(ValueError):r.restore(self.tag,[e],self.dest)
        self.assertEqual(outside.read_bytes(),b'keep')
        for s in ('../private','film/delivery/../../private','film/delivery/.local','/tmp/out','film/delivery/../out'):
            with self.assertRaises(ValueError):r.checkpath(s)
if __name__=='__main__':unittest.main()
