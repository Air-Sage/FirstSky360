"""One-shot, local, no-overwrite file copy for the paired PICO 4 Ultra."""
from pathlib import Path
from shlex import quote
import argparse,hashlib,json,os,secrets,shutil,subprocess as sp,sys

ROOT=Path(__file__).resolve().parents[1]
MOVIES=(
    ('FirstFlight_8K_360.mp4',4881,7680,'03_初次飞行_雪沿起身_8K'),
    ('FirstFlight_IcePass_Sample_4K_360.mp4',618,3840,'04_穿山与起身_试看_4K'),
)
DIR='/sdcard/Movies/初次飞行'
MIB=1<<20
def checked(sample):
    name,n,w,tag=MOVIES[int(sample)]
    file=ROOT/'delivery'/name
    audit=json.loads((ROOT/'work/export/final_audit.json').read_text())
    item=audit.get('files',{}).get(name,{})
    if (not audit.get('passed') or item.get('frame_count')!=n or item.get('shape')!=[w,w//2]
        or item.get('projection')!='mono equirectangular' or item.get('language')!='eng'
        or item.get('size')!=file.stat().st_size or item.get('qc',{}).get('decode_count')!=n):
        raise ValueError('当前成片尚未通过整体验收，未复制。')
    h=hashlib.sha256()
    with file.open('rb') as stream:
        for chunk in iter(lambda:stream.read(2*MIB),b''):h.update(chunk)
    digest=h.hexdigest()
    if digest!=item.get('sha256'):raise ValueError('本机文件与验收时的版本不同，未复制。')
    return file,digest,item['size'],f'{DIR}/{tag}_{digest[:10]}_360.mp4'

def find_adb():
    path=shutil.which('adb') or Path.home()/'Library/Android/sdk/platform-tools/adb'
    if not os.access(path,os.X_OK):
        raise ValueError('本机没有可用的 adb。也可以通过 USB 文件传输，手动将影片复制到头显的 Movies 文件夹。')
    return str(path)

def run(args,timeout=45,check=True):
    cmd=sp.run(args,stdout=sp.PIPE,stderr=sp.PIPE,text=True,timeout=timeout)
    if check and cmd.returncode!=0:
        raise ValueError((cmd.stderr or cmd.stdout or '设备命令执行失败').strip()[-320:])
    return cmd

class Pico:
    def __init__(self):
        adb=find_adb()
        devices=[]
        for line in run([adb,'devices']).stdout.splitlines()[1:]:
            pair=line.split()
            if len(pair)!=2 or pair[1]!='device' or ':' in pair[0]:continue
            base=[adb,'-s',pair[0]]
            usb=run([*base,'get-devpath'],check=False)
            if usb.returncode or not usb.stdout.strip().startswith('usb:'):continue
            props=run([*base,'shell','getprop ro.product.brand && getprop ro.product.model'])
            if props.stdout.lower().split()==['pico','a9210']:devices.append(base)
        if len(devices)!=1:
            raise ValueError('请用 USB 连接一台 PICO 4 Ultra，开机并在头显内允许本机调试。未向设备写入文件。')
        self.base=devices[0]
    def shell(self,cmd,timeout=45):
        return run([*self.base,'shell',cmd],timeout=timeout).stdout.strip()
    def exists(self,path):
        return self.shell('if test -e '+quote(path)+'; then echo yes; else echo no; fi')=='yes'
    def verify(self,path,n,digest):
        size=self.shell('stat -c %s '+quote(path))
        if size!=str(n) or self.shell('sha256sum '+quote(path),240).split(' ')[0]!=digest:
            raise ValueError('头显文件校验未通过。已保留设备上原有的影片。')
    def send(self,file,digest,size,dst):
        if self.exists(dst):
            self.verify(dst,size,digest)
            print('头显内已有完全相同的影片，已核对内容。')
            return
        kb=int(self.shell('df -k /sdcard | tail -1').split()[3])
        if kb*1024<size+512*MIB:raise ValueError('头显剩余容量不足。未开始复制。')
        self.shell('mkdir -p '+quote(DIR)+' && test -w '+quote(DIR))
        tmp=f'{DIR}/.firstflight-{secrets.token_hex(12)}.part'
        if self.exists(tmp):raise ValueError('临时名称已存在，请重试。')
        print('正在复制并逐字节校验，请保持 USB 连接。',flush=True)
        # No old movie is ever replaced. A changed local file or interrupted
        # transfer cannot be promoted to a visible video.
        try:
            sp.run([*self.base,'push','-Z',str(file),tmp],timeout=1800,check=True)
            self.verify(tmp,size,digest)
            self.shell('test ! -e '+quote(dst)+' && mv -n '+quote(tmp)+' '+quote(dst)+' && test ! -e '+quote(tmp))
        finally:
            try:
                if self.exists(tmp):self.shell('unlink '+quote(tmp))
            except (ValueError,OSError,sp.SubprocessError):
                print('连接中断，设备上可能有未完成的临时文件',tmp)
        self.verify(dst,size,digest)
        print('已核对头显上的文件大小及 SHA-256。')
        try:self.shell('am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d '+quote('file://'+dst))
        except (ValueError,OSError,sp.SubprocessError):
            print('请在头显内直接打开 Movies 文件夹。')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sample',action='store_true',help='只复制 4K 试看版')
    ap.add_argument('--check',action='store_true',help='只校验本机文件')
    ap.add_argument('--device',action='store_true',help='只检查已授权的 USB 连接')
    args=ap.parse_args()
    if args.device:
        Pico()
        print('已识别一台通过 USB 连接的 PICO 4 Ultra。')
        return
    selected=checked(args.sample)
    file,digest,size,dst=selected
    print(file.name,'·',round(size/MIB,1),'MiB')
    print('本机校验通过',digest)
    if args.check:return
    Pico().send(*selected)
    print(dst)
    print('用全景播放器选择 360° 单目 2D，左右转头检查画面方向。')
if __name__=='__main__':
    try:main()
    except (TypeError,IndexError,ValueError,KeyError,OSError,sp.SubprocessError) as e:
        print(str(e),file=sys.stderr)
        sys.exit(1)
