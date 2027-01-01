"""只把已通过校验的成片和预览复制到新版目录，不覆盖已有文件。"""
from 封装 import stage,delivery,here,paths,codes
from 核帧 import qa,sha
from shutil import copy2
import sys

def send(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():copy2(src,dst)
    assert sha(src)==sha(dst),dst

def export(code):
    src,short=paths(code,stage)
    dst,review=paths(code,delivery)
    records=sorted(qa.glob(code+'验收*.log'))
    digest=sha(src)
    assert any('本轮所选成片全部通过' in s and digest in s and sha(short) in s for s in (f.read_text(encoding='utf16') for f in records)),code
    label=('游戏篇' if code.startswith('game') else '校区篇')+('竖屏' if code.endswith('V') else '横屏')
    boards=list((stage/'验收预览').glob(label+'_*.jpg'))
    frames=list((stage/'验收预览/原幅抽帧'/label).glob('*.jpg'))
    assert len(boards)==3 and len(frames)>50
    for p in boards+frames:send(p,delivery/p.relative_to(stage))
    send(short,review);send(src,dst)
    print(dst,'带声预览和',len(frames),'张原幅抽帧已核对',digest,flush=True)
if __name__=='__main__':
    for file in (here/'预览/同机位对比').iterdir():
        if file.is_file():send(file,delivery/'验收预览/同机位对比'/file.name)
    for code in sys.argv[1:] or codes:export(code)
