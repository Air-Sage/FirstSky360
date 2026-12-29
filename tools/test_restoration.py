"""Offline regression tests for the macOS recovery launcher.
Run with python3 -B tools/test_restoration.py. The project is never modified.
"""
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import os,sys,unittest,tempfile,zlib
import releases as r

class Recovery(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        root=stack.enter_context(tempfile.TemporaryDirectory())
        self.dest=Path(root).resolve()
        self.tag='flight-04'
        self.files={};self.payload={};self.known={}
        stack.enter_context(patch.object(r,'check_repository',lambda:None))
        stack.enter_context(patch.object(r,'remotes',lambda tag:self.files))
        stack.enter_context(patch.object(r,'download',lambda a,q:self.payload[q['name']]))
        stack.enter_context(patch.object(r,'placeholders',lambda tag:self.known))
        stack.enter_context(patch.object(r,'log',lambda *values:None))
    def case(self,name,contents,packing=False,mode=0o644):
        path='film/delivery/04_远跃与太空/'+name
        parts=[]
        for n in range(0,len(contents),7):
            part=contents[n:n+7]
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
