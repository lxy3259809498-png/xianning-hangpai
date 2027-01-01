"""按零起帧号从合成后的交付文件抽取原分辨率画面并制成验收索引。"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
from 封装 import here,names,paths,stage,delivery,codes,run
def sheet(src,dst,pts,tall,caption):
    w,h,n=(294,522,4) if tall else (542,305,3)
    bg=Image.new('RGB',(36+n*(w+12),94+((len(pts)+n-1)//n)*(h+49)+24),'#0c2227')
    draw=ImageDraw.Draw(bg)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',30)
    small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    draw.text((23,19),caption,fill='#f3ecdd',font=font)
    draw.line((24,74,bg.width-24,74),fill='#7fae9e',width=2)
    for i,j in enumerate(pts):
        x=24+i%n*(w+12);y=94+i//n*(h+49)
        with Image.open(src/f'{j:04d}.jpg') as im:
            bg.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+h+6),f'{j:04d}    {j/(30 if "游戏" in caption else 24):.2f} 秒',font=small,fill='#efc78b')
    bg.save(dst,quality=94,subsampling=0)

def export(code,base):
    p=paths(code,base)[0]
    game=code.startswith('game');tall=code.endswith('V')
    label=('游戏篇' if game else '校区篇')+('竖屏' if tall else '横屏')
    review=base/'验收预览'
    dst=review/'原幅抽帧'/label
    dst.mkdir(parents=True,exist_ok=True)
    intro=[0,1,2,round(40*(1 if game else .9)),round(48*(1 if game else .9)),round(66*(1 if game else .9)),round(85*(1 if game else .9)),round(110*(1 if game else .9))]
    if game:
        order=[152,207,295,355,386,404,418,433,463,545,594,644,674,704,716,750,840,844,885,944,973,1030,1124,1162]
        extra=[119,120,183,239,240,275,311,330,345,371,396,405,409,415,422,429,439,449,457,458,459,497,512,570,614,622,623,634,664,675,705,735,765,800,839,841,842,843,855,858,859,900,945,990,1080,1199]
        detail=[396,405,409,418,422,439,458,463,839,840,841,842,843,844,855,885]
    else:
        order=[126,169,219,236,258,309,360,428,498,564,632,698,758,816,876,926,988,1068,1140,1194,1232,1284,1344,1380]
        extra=[108,149,200,209,210,221,249,281,289,299,318,329,330,389,390,434,435,446,456,464,465,466,467,468,527,600,665,732,785,786,845,846,900,905,906,947,948,1028,1088,1103,1104,1175,1176,1211,1212,1253,1314,1404,1439]
        detail=[281,299,329,360,786,816,845,900,947,948,1103,1104,1140,1176,1211,1253]
    pts=sorted(set(intro+order+extra+detail))
    tmp=here/'qa'/('抽帧'+code)
    tmp.mkdir(exist_ok=True)
    assert not any(tmp.iterdir()),tmp
    filt='select='+'+'.join(f'eq(n\\,{i})' for i in pts)
    run('-i',p,'-an','-vf',filt,'-fps_mode','passthrough','-q:v','1','-threads','4',tmp/'%03d.jpg')
    files=sorted(tmp.glob('*.jpg'))
    assert len(files)==len(pts)
    for frame,file in zip(pts,files):
        with Image.open(file) as im:
            assert im.size==((1080,1920) if tall else (3840,2160))
            im.verify()
        target=dst/f'{frame:04d}.jpg'
        assert not target.exists(),target
        file.rename(target)
    for category,sel in [('片头与操作',intro),('正片索引',order),('转身与拍照' if game else '校门与早餐街',detail)]:
        sheet(dst,review/(label+'_'+category+'.jpg'),sel,tall,label+'    /    '+category)
    print(label,len(pts),'张原幅帧、三张索引',dst,flush=True)
if __name__=='__main__':
    for code in [i for i in sys.argv[1:] if i!='--stage'] or codes:export(code,stage if '--stage' in sys.argv else delivery)
