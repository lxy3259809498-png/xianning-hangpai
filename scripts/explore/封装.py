"""由各片正片、原 Codex 开场和新对齐的授权母带无损封装，在验收区生成完整带声预览。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
source=here.parent/'promo'
sys.path.insert(0,str(source))
from 新版 import run
codes=('gameV','game','campusV','campus')
old=here.parents[1]/'宣传片/Codex界面版'
stage=here/'待验'
delivery=old.parent/'开放世界版'
def names(code):
    assert code in codes
    game=code.startswith('game')
    tall=code.endswith('V')
    name=('游戏篇_咸宁散步' if game else '校区篇_湖北商贸学院咸宁校区')+('_竖屏' if tall else '_横屏4K')
    return name,old/(name+'_Codex界面版.mp4'),source/'qa/Codex'/(code+'.mp4'),here/'shots'/(code+'.mp4'),here/'sound'/(code.rstrip('V')+'.m4a')
def crc(p,*opts):
    return run('-i',p,*opts,'-c','copy','-f','framecrc','-').decode().splitlines()
def check(code,p,expected):
    lines=crc(p,'-map','0:v')
    assert len([l for l in lines if l.startswith('0,')])==expected,p
    assert '#dimensions 0: '+('1080x1920' if code.endswith('V') else '3840x2160') in lines
    return next(l for l in lines if l.startswith('#extradata 0:'))
def paths(code,base):
    name=names(code)[0]
    return base/(name+'_开放世界版.mp4'),base/'验收预览/带声全片'/(name+'_带声预览.mp4')
def make(code):
    name,ref,opening,body,audio=names(code)
    n,start,fps=(1200,119,30) if code.startswith('game') else (1440,108,24)
    out,review=paths(code,stage)
    review.parent.mkdir(exist_ok=True,parents=True)
    if not out.exists():
        assert check(code,opening,start)==check(code,body,n-start),'拼接前参数集不一致'
        concat=here/'qa'/('合成'+code+'.txt')
        concat.write_text(f"file '{opening.as_posix()}'\nduration {start/fps:.9f}\nfile '{body.as_posix()}'\n",encoding='utf8')
        temp=here/'qa'/(code+'-拼接.mp4')
        assert not temp.exists()
        run('-f','concat','-safe','0','-auto_convert','0','-i',concat,'-i',audio,'-map','0:v','-map','1:a','-c','copy','-bsf:v','setts=pts=PTS-STARTPTS:dts=(N-2)*512:duration=512','-movflags','+faststart','-metadata','title='+name.replace('_',' · '),temp)
        check(code,temp,n)
        temp.rename(out)
    print(out,out.stat().st_size,flush=True)
    if not review.exists():
        temp=here/'qa'/(code+'-带声.mp4')
        assert not temp.exists()
        scale='540:960' if code.endswith('V') else '1280:720'
        run('-i',out,'-vf','scale='+scale+':flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','17','-threads','6','-c:a','copy','-movflags','+faststart',temp)
        lines=crc(temp)
        assert '#dimensions 0: '+scale.replace(':','x') in lines
        assert len([s for s in lines if s.startswith('0,')])==n
        assert [s[1:] for s in lines if s.startswith('1,')]==[s[1:] for s in crc(audio) if s.startswith('0,')]
        assert f'frame={n}' in run('-i',temp,'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-').decode().splitlines()
        temp.rename(review)
    print('带声预览',review,review.stat().st_size,flush=True)
if __name__=='__main__':
    for c in sys.argv[1:] or codes:make(c)
