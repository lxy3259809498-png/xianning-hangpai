"""把同机位旧照和复拍照并排，保留单张原始校样供放大查看。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import shutil,sys
here=Path(__file__).resolve().parent
out=here/'预览'/'同机位对比'
out.mkdir(exist_ok=True,parents=True)
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if bold else 'msyh.ttc'),size)
def page(name,views):
    im=Image.new('RGB',(2016,178+len(views)*622),'#0a2226')
    d=ImageDraw.Draw(im)
    d.text((48,24),name,font=font(47,True),fill='#fff5df')
    for i,t in enumerate(['实景修订版  /  原机位','开放世界版  /  同机位']):
        d.text((48+int(i*978),106),t,font=font(28,True),fill='#a7c8b7' if not i else '#ffd17b')
    for j,label in enumerate(views):
        y=169+j*622
        for i,prefix in enumerate(('旧高清','新高清定稿')):
            p=here/'试制'/prefix/(label+'.jpg')
            if not i:
                q=here/'试制'/'旧高清定稿'/p.name
                if q.exists():p=q
            if label in ('地图手记','街口落点'):
                root=(here/'qa/game-20261228-183703' if i else here.parent/'walk/qa/game-20261228-111200')
                p=root/'legacy'/('map28.png' if label=='地图手记' else 'site28.png')
            img=Image.open(p);img.load()
            assert img.size==(1600,900)
            x=48+i*978
            im.paste(img.resize((944,531),Image.Resampling.LANCZOS),(x,y))
            dst=out/((['前','后'][i])+'_'+label+p.suffix)
            if not dst.exists():shutil.copyfile(p,dst)
        d.text((48,y+543),label,font=font(27,True),fill='#e9efdf')
        d.line((48,y+596,1968,y+596),fill='#315357',width=2)
    dst=out/(name+'.jpg')
    if not dst.exists():im.save(dst,quality=96,subsampling=0)
if '--game' not in sys.argv:
    page('01 临榆炸鸡腿 · 正面与街角',['正招','街角','侧招'])
    page('02 临榆炸鸡腿 · 近看门店',['立体字','保温柜','柜台'])
    page('03 正门与临水亭',['门架','门岗','临水亭'])
    page('04 教学区',['教学楼','图书馆'])
page('05 离线漫游 · 五栋早餐街',['地图手记','街口落点'])
print('同机位对比',len(list(out.glob('*.jpg'))),'张 JPG，含 5 张索引')
