"""检查渲染帧连续性、真实漫游轨迹、照片、旧版文件和发布包校验值。"""
from pathlib import Path
from math import dist,atan2,sin,cos
from hashlib import sha256
from PIL import Image
import json,sys,zipfile

here=Path(__file__).resolve().parent
project=here.parents[1]
qa=here/'qa'
shots=here/'shots'
release=project/'咸宁漫游/开放世界版'
archive=project/'咸宁散步_开放世界版_Windows_x64.zip'
def sha(path):
    h=sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()

def check_images(code,indices):
    base=shots/code
    expected=(1080,1920) if code.endswith('V') else (3840,2160)
    names={f'{i:04d}.jpg' if isinstance(i,int) else i for i in indices}
    actual={p.name for p in base.glob('*.jpg')}
    assert names==actual,(code,sorted(names-actual)[:12],sorted(actual-names)[:12])
    # 逐张解码并核对 JPEG 结束标记，避免中断时只留下可读的图片头。
    for name in sorted(names):
        file=base/name
        with file.open('rb') as f:
            f.seek(-2,2)
            assert f.read()==b'\xff\xd9',file
        with Image.open(file) as im:
            assert im.size==expected and im.mode=='RGB',file
            im.load()
    print(code,len(names),expected,'完整解码、尺寸与结束标记通过',flush=True)

def check_motion():
    for code,idx in [('game',range(120,1200)),('gameV',[*range(570,765),*range(900,1200)]),('lane',range(948,1104)),('laneV',range(948,1104))]:
        check_images(code,idx)
    for code,ranges in [('game',[(120,239),(330,509),(570,674),(675,764),(900,944),(945,989)]),('lane',[(948,1103)])]:
        a=json.loads((shots/code/'poses.json').read_text())
        assert a==json.loads((qa/('play'+code)/'poses.json').read_text())
        poses={int(r[0]):r for r in a}
        for start,end in ranges:
            pts=[poses[i] for i in range(start,end+1)]
            steps=[dist(u[1:3],v[1:3]) for u,v in zip(pts,pts[1:])]
            turns=[abs(atan2(sin(u[4]-v[4]),cos(u[4]-v[4]))) for u,v in zip(pts,pts[1:])]
            assert max(steps)<(6 if start==330 else .26)
            assert max(turns)<.071,(code,start,max(turns))
            print(code,start,end,'实走米数 %.3f，单帧最大 %.3f 米，最大转角 %.2f°'%(sum(steps),max(steps),max(turns)*57.29578))
        if code=='game':
            assert all(r[8]==int(f>=183)+int(f>=458) for f,r in poses.items())
            assert [r[0] for r in a if r[9]!=(a[r[0]-121][9] if r[0]>120 else 0)]==[240,510,597,675,765,841]
            assert poses[840][7]==0 and poses[841][7]>.85 and poses[841][7]>poses[844][7]>0
    pictures=list((qa/'环境/游戏实机正片/XianningWalk/Photos').glob('*.png'))
    assert len(pictures)==len(set(map(sha,pictures)))==6
    for p in pictures:
        with Image.open(p) as im:
            assert im.size==(3840,2160)
            im.verify()
    print('隔离存档、两次盖章、六张不同的实拍 4K 照片和闪光时序通过')

def check_campus():
    for code in ('campus','campusV'):
        check_images(code,[*range(108,210),*range(221,948),*range(1104,1440),*[f'w{i:04d}.jpg' for i in range(210,249)]])
    for angle in ['横','竖']:
        rays=json.loads((qa/f'净空{angle}.json').read_text('utf8'))
        assert len(rays)>300 and not any(k=='路径' or d<.2 for _,_,k,_,d in rays)
        print(angle,'光线命中记录',len(rays),'最近前景 %.3f 米'%min(r[-1] for r in rays))

def check_sources():
    baseline=json.loads((qa/'原件散列.json').read_text('utf8'))
    for name,digest in baseline.items():assert sha(here.parent/name)==digest,name
    print('原始工程、旧成片、压缩包与旧版漫游等',len(baseline),'项 SHA-256 全部一致')
    prev=qa/'game-20261228-183703'
    successes=[f.parent.name+'/'+f.stem for f in prev.glob('*/*.txt') if 'VERIFIED '+f.stem in f.read_text('utf8')]
    assert len(successes)==7 and not any(p.stat().st_size for p in prev.glob('*/*.err'))
    print('独立运行包',successes,'全部通过，七份错误日志均为空')
    for p in [release/'咸宁散步.exe',release/'咸宁散步.pck']:
        assert sha(p).upper() in (prev/'verified.txt').read_text('utf-8-sig')
        print(p,sha(p))
    if archive.is_file():
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            files={p.relative_to(release).as_posix():p for p in release.rglob('*') if p.is_file()}
            assert len(z.namelist())==len(files)
            for member in z.namelist():assert sha256(z.read(member)).hexdigest()==sha(files[member.split('/',1)[1]])
        print('新版 ZIP 校验通过',sha(archive))

if __name__=='__main__':
    for op in sys.argv[1:] or ['game','campus','source']:
        {'game':check_motion,'campus':check_campus,'source':check_sources}[op]()
