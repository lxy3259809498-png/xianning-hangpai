"""横屏校园篇。先做逐镜校光与标题，再与确认过的开场和授权立体声母带压缩包拼接。"""
from pathlib import Path
import os,sys,json,hashlib,subprocess
here=Path(__file__).resolve().parent
os.chdir(here)
sys.path.insert(0,str(here.parent/'finish'))
from 封装 import names,run,check,crc
from mix import ff
_,old,intro,_,audio=names('campus')
aerial='--drone' in sys.argv
takes=here/'frames'/('airline' if aerial else 'revision9')
qa=here/('drone' if aerial else 'qa')
body=qa/('航拍正片.mp4' if aerial else '光影正片_一栋.mp4')
version='校园航拍版' if aerial else '校园光影版'
out=qa/'发布' if aerial and '--published' not in sys.argv else here.parents[1]/'宣传片'/version
title='湖北商贸学院咸宁校区'
movie=out/(title+('_无人机视角' if aerial else '_光影版')+'_横屏4K.mp4')
review=out/'验收预览'/(version+'_带声预览.mp4')
encoder=['-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:v','libx264','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709','-threads','8','-preset','veryfast','-crf','16','-g','48','-movflags','+faststart']


def lettering():
 # 帧号统一以完整成片为准，ASS 轨从三维正文首帧计时。
 def timecode(i):
  t=(i-108)*100//24
  return f'0:00:{t//100:02d}.{t%100:02d}'
 text=["""[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Han,Source Han Serif SC Heavy,140,&H00F0F9FF,&H00FFFFFF,&H601B1208,&H76130D06,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Latin,Segoe UI Semibold,54,&H00EEF7FB,&H00FFFFFF,&H601B1208,&H76130D06,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]
 cream='F1FAFF';gold='92D8FF';white='F2F9FF'
 def event(z,a,b,style,fx,txt):
  assert 108<=a<b<=1440 and '\n' not in txt
  text.append(f'Dialogue: {z},{timecode(a)},{timecode(b)},{style},,0,0,0,,{{{fx}}}{txt}')
 def title(a,b,x,y,size,track,t,align=5,col=cream,latin=False,rise=27,fade=(380,320)):
  pos=rf'\move({x},{y+rise},{x},{y},0,{fade[0]+115})' if rise else rf'\pos({x},{y})'
  event(3,a,b,'Latin' if latin else 'Han',rf'\an{align}{pos}\fad({fade[0]},{fade[1]})\fs{size}\fsp{track}\1c&H{col}&\shad0\bord0',t)
 def box(a,b,x,y,w,h,c=gold,opacity='00',blur=0,fade=(370,335),layer=1,more=''):
  fx=rf'\an7\pos({x},{y})\p1\shad0\bord0\blur{blur}\1c&H{c}&\1a&H{opacity}&\fad({fade[0]},{fade[1]}){more}'
  event(layer,a,b,'Latin',fx,f'm 0 0 l {w} 0 {w} {h} 0 {h}')
 # 沙盘右边留给中文片名，划线与地表显影同色。
 def shade(a,b,x,y,r,s,fade):
  # 多层弧形消光，保留文字后方主体的层次。
  for k in range(9):
   u=round(r*(1-k*.065));v=round(s*(1-k*.065));du=round(.55228*u);dv=round(.55228*v)
   shape=f'm 0 {v} b 0 {v-dv} {u-du} 0 {u} 0 {u+du} 0 {2*u} {v-dv} {2*u} {v} {2*u} {v+dv} {u+du} {2*v} {u} {2*v} {u-du} {2*v} 0 {v+dv} 0 {v}'
   event(0,a,b,'Latin',rf'\an7\pos({x-u},{y-v})\p1\blur63\1c&H170E04&\1a&HEE&\fad({fade[0]},{fade[1]})',shape)
 shade(112,161,3410,1564,1733,1323,(450,410))
 title(113,160,3579,1185,123,16,'湖北商贸学院',6,white,False,36)
 title(116,161,3591,1412,266,19,'咸宁校区',6,cream,False,53,(480,392))
 box(118,161,2755,1593,799,5,gold,'00',0,(260,370),1,r'\fscx5\t(0,705,0.78,\fscx100)')
 title(120,161,3564,1683,60,11,'XIANNING CAMPUS',6,gold,True,12)
 # 只在长镜头落地点名，标注留在主体之外。
 def label(a,b,c,e):
  shade(a,b,143,2107,1662,1007,(366,367))
  box(a+1,b,223,1763,97,8,gold,'00',0,(356,345),1,r'\fscx4\t(0,436,\fscx100)')
  title(a+1,b,218,1854,138,10,c,4,cream,False,26,(342,340))
  title(a+4,b,225,1961,59,7,e,4,gold,True,12,(365,315))
 if aerial:
  # 地名只出现在有阅读时间的段落。终镜的右下角留给片名，校内路网不加全屏遮罩。
  for a,b,name in [(360,449,'天鹅湖'),(480,562,'教学大楼'),(615,645,'圆顶楼'),(675,764,'图书馆'),(825,891,'食堂'),(945,1005,'一栋早餐街'),(1102,1184,'田径场')]:
   fade=(184,154) if b-a<40 else (265,233)
   shade(a,b,210,2099,1240,760,fade)
   box(a,b,222,1766,98,7,gold,'00',0,fade,1,r'\fscx8\t(0,352,0.76,\fscx100)')
   title(a+1,b,217,1893,126,9,name,4,cream,False,15,fade)
  shade(1341,1440,3596,2124,1890,858,(793,0))
  title(1345,1440,3611,1466,93,17,'湖北商贸学院',6,white,False,23,(561,0))
  title(1349,1440,3619,1651,226,22,'咸宁校区',6,cream,False,42,(572,0))
  box(1353,1440,2557,1791,1041,5,gold,'00',0,(419,0),1,r'\clip(3597,1773,3612,1807)\t(0,694,0.87,\clip(2487,1773,3612,1807))')
  title(1356,1440,3603,1888,60,2.4,'GPT-6.3 Astra Persistent   /   Blender   /   UTSZ-3D   /   FFmpeg',6,gold,True,16,(552,0))
 else:
  label(370,453,'天鹅湖','SWAN LAKE')
  label(537,620,'教学大楼','ACADEMIC BUILDING')
  label(950,1041,'一栋早餐街','BREAKFAST STREET')
  label(1191,1258,'田径场','ATHLETICS FIELD')
  # 片尾只留片名和所用工具。
  box(1320,1440,-6,-6,3852,2172,'231507','AE',0,(885,0),0)
  title(1328,1440,1935,725,163,31,'湖北商贸学院',5,white,False,30,(643,0))
  title(1333,1440,1941,1035,342,47,'咸宁校区',5,cream,False,53,(654,0))
  # 从弧形采光顶向两端展开的金线。
  path='m 0 60 l 443 60 443 40 478 40 478 33 473 30 473 26 b 520 -3 610 -3 657 26 l 657 30 652 33 652 40 687 40 687 60 1130 60 1130 65 682 65 682 45 647 45 647 30 651 27 b 601 3 529 3 479 27 l 483 30 483 45 448 45 448 65 0 65'
  path+=' m 488 36 b 527 18 603 18 642 36 l 642 41 b 602 24 528 24 488 41'
  for u in [495,529,563,597,631]:
   h=int(26+(u-563)**2*.0027)
   path+=f' m {u} {h} l {u+5} {h} {u+5} 65 {u} 65'
  event(1,1337,1440,'Latin',rf'\an7\pos(1355,1244)\p1\1c&H{gold}&\fad(415,0)\clip(1918,1215,1922,1335)\t(0,885,0.78,\clip(1335,1215,2505,1335))',path)
  title(1340,1440,1920,1410,69,4.6,'GPT-6.3 Astra Persistent     /     Blender     /     UTSZ-3D     /     FFmpeg',5,gold,True,26,(600,0))
 box(108,116,-4,-4,3848,2168,'F4FCFE','00',0,(0,330),5)
 box(1420,1440,-4,-4,3848,2168,'100A04','00',0,(730,0),5)
 p=qa/'campus.ass'
 p.write_text('\n'.join(text)+'\n','utf-8-sig')
 return p


# 暖色高光、偏冷暗部与轻微镜头压角。一次性从 Blender 的 sRGB 无损图输出 BT.709。
grade=("format=gbrp,curves=r='0/0.008 .20/.186 .54/.557 .83/.856 1/.996'"
       ":g='0/.018 .23/.232 .53/.552 .8/.821 1/.994':b='0/.036 .16/.179 .45/.473 .77/.78 1/.981',"
       "vignette=PI/6.6:dither=0,scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=0")
# 镜面高光作轻微散射。只晕开较亮的窗、天空和金属反射，不模糊原始画面。
bloom=("split=2[sharp][high];[high]scale=960:540:flags=area:in_range=full:out_range=full,format=gbrp,"
       "lutrgb=r='clip((val-157)*2.65,0,255)':g='clip((val-157)*2.62,0,255)':b='clip((val-157)*2.42,0,255)',"
       "gblur=sigma=5.25:steps=2,scale=3840:2160:in_range=full:out_range=full:flags=bilinear,format=gbrp[diffuse];"
       "[sharp][diffuse]blend=all_mode=screen:all_opacity=.15")
grade=grade.replace('vignette=',bloom+',vignette=')
sub=f'ass={qa.name}/campus.ass'
if aerial:
 grade='format=gbrp,colorchannelmixer=rr=.944:rg=.044:rb=.012:gr=.021:gg=.972:gb=.007:br=.025:bg=.06:bb=.915,'+grade
 # 保留片头的 CRF 16 与 PPS。细化运动搜索并抵消 x264 启用心理视觉优化后的色度偏移。
 encoder[encoder.index('-x264-params')+1]+=':me=umh:subme=9:trellis=2:rc-lookahead=40:aq-mode=3:chroma-qp-offset=2:b-adapt=2'
def sample(ids):
 lettering()
 for code in ids:
  i=int(code)
  src=takes/f'{i:04d}.png'
  assert src.exists(),src
  run('-framerate','24','-i',src,'-an','-vf',f'{grade},setpts=PTS+{i-108},{sub},setpts=PTS-STARTPTS,scale=1366:768:flags=lanczos', '-frames:v','1','-q:v','2',qa/f'design-{i}.jpg')
  print(i,flush=True)


rows=json.loads((qa/'横屏轨迹.json').read_text('utf8'))
cuts={f['i']:f['name'] for f in rows if f['t']==0}
assert list(cuts)[0]==108 and len(cuts)==(33 if aerial else 16)
def encode(p,n):
 assert not p.exists()
 end=108+n
 assert 108<end<=1440
 lettering()
 for i in range(108,end):
  f=takes/f'{i:04d}.png'
  with f.open('rb') as s:
   assert s.read(24)==b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x0f\x00\x00\x00\x08\x70',f
   s.seek(-8,2);assert s.read()==b'IEND\xaeB\x60\x82',f
 tmp=p.with_suffix('.tmp.mp4')
 marks=','.join(str((i-108)/24) for i in cuts if i<end)
 print('调色与题字',108,end-1,flush=True)
 run('-filter_threads','6','-threads','4','-framerate','24','-start_number','108','-i',takes/'%04d.png',
     '-frames:v',str(n),'-an','-vf',grade+','+sub,'-force_key_frames',marks,'-forced-idr','1',*encoder,tmp)
 assert check('campus',tmp,n)==check('campus',intro,108)
 tmp.rename(p)
 print('正片',p,p.stat().st_size,flush=True)
def assemble(footage,p,n):
 assert not p.exists()
 assert check('campus',intro,108)==check('campus',footage,n)
 seq=qa/(footage.stem+'_顺序.txt')
 seq.write_text(f"file '{intro.as_posix()}'\nduration 4.500000000\nfile '{footage.as_posix()}'\n",encoding='utf8')
 tmp=p.with_suffix('.tmp.mp4')
 cap=[] if n==1332 else ['-t',str((108+n)/24)]
 run('-f','concat','-safe','0','-auto_convert','0','-i',seq,'-i',audio,
     '-map','0:v','-map','1:a','-c','copy','-bsf:v','setts=pts=PTS-STARTPTS:dts=(N-2)*512:duration=512',
     *cap,'-movflags','+faststart','-metadata','title=湖北商贸学院 · 咸宁校区',tmp)
 check('campus',tmp,108+n)
 tmp.rename(p)
 print('母片',p,p.stat().st_size,flush=True)
def make():
 review.parent.mkdir(parents=True,exist_ok=True)
 if not body.exists():encode(body,1332)
 if not movie.exists():assemble(body,movie,1332)
 if not review.exists():
  tmp=review.with_suffix('.tmp.mp4')
  run('-threads','6','-i',movie,'-map','0:v:0','-map','0:a:0','-vf','scale=1920:1080:flags=lanczos',
      '-pix_fmt','yuv420p','-c:v','libx264','-preset','faster','-crf','17','-threads','8','-c:a','copy','-movflags','+faststart',tmp)
  assert len([l for l in crc(tmp) if l.startswith('0,')])==1440
  tmp.rename(review)
  print('完整预览',review,review.stat().st_size,flush=True)
if __name__=='__main__':
 ids=[x for x in sys.argv[1:] if x not in ('--drone','--published')]
 if ids:sample(ids)
 else:make()
