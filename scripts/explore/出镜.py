"""启动校区横竖镜头串行渲染。已有文件只读检查，损坏或未写完的帧先移入本次备份。"""
from datetime import datetime
import os,subprocess,sys
from PIL import Image
from 核帧 import here,qa,project,shots,check_images
from 分镜 import shots as timeline
blender=here.parent/'blender-4.5.9-windows-x64/blender.exe'
model=project/'咸宁校区_开放世界版.blend'
def render(code):
    assert code in ('campus','campusV')
    tall=code.endswith('V')
    mode='portrait' if tall else 'landscape'
    size=(1080,1920) if tall else (3840,2160)
    slug=('校区竖屏' if tall else '校区横屏')+datetime.now().strftime('%Y%m%d-%H%M%S')
    profile=qa/'环境'/slug
    profile.mkdir()
    root=shots/code
    root.mkdir(exist_ok=True)
    expected={f'{i:04d}.jpg' for a,b,*_ in timeline for i in range(a,b) if not 210<=i<221}
    expected.update(f'w{i:04d}.jpg' for i in range(210,249))
    assert len(expected)==1204
    good=0
    for p in sorted(root.glob('*.jpg')):
        try:
            assert p.name in expected
            with Image.open(p) as im:
                assert im.size==size and im.mode=='RGB'
                im.load()
            good+=1
        except (OSError,AssertionError):
            assert p.name.endswith('.tmp.jpg') or p.name in expected,p
            backup=qa/(slug+'未完成')
            backup.mkdir(exist_ok=True)
            p.rename(backup/p.name)
            print('已保存中断帧',backup/p.name,flush=True)
    print(code,'完好源帧',good,'需要生成',len(expected)-good,'日志',slug,flush=True)
    if good<len(expected):
        env=dict(os.environ,APPDATA=str(profile),LOCALAPPDATA=str(profile),TEMP=str(profile),TMP=str(profile))
        with (qa/(slug+'.log')).open('xb') as out,(qa/(slug+'.err')).open('xb') as err:
            subprocess.run([blender,'-b',model,'--python-exit-code','2','-P',here/'campus.py','--',mode],stdout=out,stderr=err,env=env,cwd=here,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
        assert 'CAMPUS CAMERA PASS '+mode in (qa/(slug+'.log')).read_text('utf8',errors='replace')[-1024:]
    check_images(code,expected)
if __name__=='__main__':
    for code in sys.argv[1:] or ['campus','campusV']:render(code)
