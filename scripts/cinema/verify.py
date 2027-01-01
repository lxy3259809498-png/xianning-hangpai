"""只读验收当前横屏校区片、工程与历史保留项。用 --check 核对画面生产前的条件。"""
import csv,json,sys,subprocess,hashlib
from pathlib import Path
import numpy as np
from cut import here,qa,takes,body,movie,review,intro,audio,cuts,crc,old,ff,aerial,rows
sys.path.insert(0,str(here.parent/'finish'))
from 验收 import 读取,sha
from 新版 import timing
from mix import rate,fx
root=here.parents[1]
project=root/'咸宁校区_光影版.blend'
if aerial:project=root/'咸宁校区_航拍版.blend' if '--published' in sys.argv else qa/'set-flight.blend'

def check_flight():
 model=json.loads((qa/'模型复核.json').read_text('utf8'))
 assert sha(project)==sha(qa/'set-flight.blend')
 assert sha(root/'咸宁校区_光影版.blend')==sha(qa/'原版/咸宁校区_光影版.blend')
 prior=next((root/'宣传片/校园光影版').glob('*.mp4'))
 assert sha(prior)==sha(qa/'原版'/prior.name)
 assert model['frames']==1332 and model['shots']==len(cuts)==33 and not model['missing']
 assert model['position_error_m']<.002 and model['images_packed']==13
 assert (here/'qa/airline/check.json').read_text('utf8')=='[]'
 assert [q['i'] for q in rows]==list(range(108,1440))
 pos=np.array([q['eye'] for q in rows])
 assert np.isfinite(pos).all() and np.linalg.norm(pos[285-108]-pos[284-108])<.6
 lift=[q['eye'][2] for q in rows if q['name']=='return']
 assert len(lift)==255 and np.all(np.diff(lift)>0) and lift[-1]>800
 text=(qa/'campus.ass').read_text('utf-8-sig')
 assert all(x in text for x in ('一栋早餐街','咸宁校区','GPT-6.3 Astra Persistent','Blender','UTSZ-3D','FFmpeg'))
 assert all(x not in text for x in ('五栋早餐街','Ender','河南科技大学','游戏篇'))
 assert sha(audio)=='87489e9834def0a70949efb694beaa2132119382125f18a815adc625efe9e595'
 print('飞行轨迹、机位、片尾、混音母带及原片备份检查通过。',flush=True)
 return {'模型':model,'终镜连续拉升帧数':len(lift),'相机路径近景命中':0,'航线SHA256':sha(qa/'横屏轨迹.json')}

def check_sources():
 assert sha(project)==sha(qa/'set-p9.blend')
 dorm=json.loads((qa/'set-p9-宿舍复核.json').read_text('utf8'))
 assert dorm['工程']=='set-p9.blend' and dorm['变更轨迹帧数']==168
 assert len(dorm['门面视线核对'])==16 and dorm['架空层招牌和门窗检查线数']==864
 assert (qa/'path9/check.json').read_text('utf8')=='[]'
 photos=sorted((review.parent/'宿舍区').glob('*.png'))
 assert len(photos)==dorm['宿舍静帧机位']==24
 for i,photo in enumerate(photos,1):
  assert photo.name.startswith(f'{i:02} ') and sha(photo)==sha(qa/'精剪待验/验收预览/宿舍区'/photo.name)
 ass=(qa/'campus.ass').read_text('utf-8-sig')
 assert '一栋早餐街' in ass and '五栋早餐街' not in ass
 assert sha(audio)=='87489e9834def0a70949efb694beaa2132119382125f18a815adc625efe9e595'
 assert sha(here/'ref/utsz_flight.txt')=='9f67b32fe1314c29be31de9aec101814aa26b958bb99b64fc00b930206a9bf92'
 cam=json.loads((qa/'模型复核.json').read_text('utf8'))
 assert cam['frames']==1332 and cam['shots']==16 and cam['missing']==[]
 assert cam['statue_plaza'][:2]==[-181.,-406.] and cam['position_error_m']<.002
 kept=0
 for name,base in [('原交付校验',root),('原脚本校验',here.parent/'explore')]:
  for line in (here.parent/'finish/qa'/(name+'.sha256')).read_text('utf-8-sig').splitlines():
   expected,rel=line.split(maxsplit=1)
   if '游戏篇' in rel or '竖屏' in rel:continue
   assert sha(base/rel)==expected,rel
   kept+=1
 assert kept==16,kept
 with (qa/'旧宣传片和预览清单.csv').open(encoding='utf-8-sig') as f,(qa/'旧片校样补充清单.csv').open(encoding='utf-8-sig') as g:
  removed=[*csv.DictReader(f),*csv.DictReader(g)]
 assert len(set(r['Media'] for r in removed))==8230
 assert all(not (root/r['Media']).exists() for r in removed)
 assert sum(r['Media'].endswith('.mp4') for r in removed)==110
 assert not any('游戏篇' in p.name or '竖屏' in str(p) for p in (root/'宣传片').rglob('*.mp4'))
 print('工程、音源及上游模块一致，原模型、游戏发行与脚本等保留',kept,'项，清单',len(removed),'项均已移出项目。',flush=True)
 return {'保留项哈希相同':kept,'移出项目':len(removed),'移出字节':sum(int(x['Bytes']) for x in removed),'模型':cam,'宿舍复核':dorm}

def stream(p,scale,n):
 lines=读取(p,'-map','0','-c','copy','-f','framecrc','-').decode().splitlines()
 h=dict(s[1:].split(': ',1) for s in lines if s.startswith('#'))
 assert h['dimensions 0']==scale and h['codec_id 0']=='h264' and 'media_type 2' not in h
 assert h['codec_id 1']=='aac' and h['channel_layout_name 1']=='stereo'
 assert h['tb 1']=='1/48000' and h['sample_rate 1']=='48000'
 t=int(h['tb 0'].split('/')[1])
 assert t%24==0 and h['tb 0'].startswith('1/')
 tick=t//24
 packets=[r for r in lines if r.startswith('0,')]
 pts=sorted(tuple(map(int,k.split(',')[2:4])) for k in packets)
 assert pts==[(i*tick,tick) for i in range(n)],'画面时间戳'
 assert all(int(k.split(',')[1])==(j-2)*tick for j,k in enumerate(packets)), '解码时间戳'
 a=[r[1:] for r in lines if r.startswith('1,')]
 if n==1440:
  assert a==[r[1:] for r in crc(audio) if r.startswith('0,')]
  assert len(a)==2814 and int(a[1].split(',')[2])==0 and sum(map(int,a[-1].split(',')[2:4]))==60*rate
 with p.open('rb') as f:
  buf=f.read(1024)
  assert buf[4:8]==b'ftyp' and b'moov' in buf,'faststart'
 print('逐包检查通过',p.name,scale,len(packets),len(a),flush=True)
 return packets

def opening(p,partial=None):
 assert [s for s in crc(intro) if s.startswith('0,')]==p[:108]
 tail=partial or body
 packets=[s for s in crc(tail,'-map','0:v') if s.startswith('0,')]
 assert [s.split(',')[4:] for s in p[108:]]==[s.split(',')[4:] for s in packets]
 def first(f):
  return [r for r in 读取(f,'-an','-frames:v','108','-f','framecrc','-').splitlines() if r.startswith(b'0,')]
 assert first(intro)==first(qa/'join-test-140.mp4' if partial else movie)==first(old)
 print('开场 108 帧解码一致，后',len(packets),'帧无二次压缩。',flush=True)

def soundtrack(p):
 a=np.frombuffer(读取(p,'-vn','-ac','1','-f','f32le','-'),'<f4')
 assert a.shape==(2880000,) and np.isfinite(a).all()
 keys=list(timing('campus'))
 assert len(keys)==33
 wave=fx['click'][:,0]
 for frame,speed,_ in keys:
  i=round(frame*rate/24-480/speed)
  pulse=np.diff(np.interp(np.arange(1750)*speed,np.arange(len(wave)),wave))
  assert np.correlate(np.diff(a[i-400:i+2150]),pulse).argmax()==400,frame
 summary=subprocess.run([ff,'-nostdin','-hide_banner','-xerror','-i',p,'-vn','-af','loudnorm=I=-15:TP=-1.6:LRA=15:print_format=json','-f','null','-'],capture_output=True,check=True).stderr.decode('utf8','ignore')
 levels=json.loads(summary[summary.rindex('{'):summary.rindex('}')+1])
 LU,TP=map(float,(levels['input_i'],levels['input_tp']))
 assert abs(LU+15)<2 and TP<-.1,(LU,TP)
 print('响度',LU,'LUFS，真峰值',TP,'dBTP，33 个动作同步。',flush=True)
 return {'时长秒':len(a)/rate,'采样率':rate,'声道数':2,'按键与点击':33,'响度LUFS':LU,'真峰dBTP':TP,'AAC包':2814}

def decode(p,n):
 # -err_detect explode、-xerror 全片严格解码。等面积缩小的亮度帧仅用于量化检查，不回写成片。
 raw=读取(p,'-map','0:v:0','-vf','scale=320:180:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-')
 a=np.frombuffer(raw,'u1').reshape(-1,180,320)
 assert a.shape==(n,180,320)
 print('严格解码',p.name,len(a),'帧',flush=True)
 return a

def visual(a,b):
 assert a.shape==b.shape
 means=a.mean(axis=(1,2))
 frame_diff=np.array([np.abs(x.astype('i2')-y).mean() for x,y in zip(a,a[1:])])
 diff=np.array([np.abs(x.astype('i2')-y).mean() for x,y in zip(a,b)])
 assert diff.max()<3,(diff.max(),diff.argmax())
 assert means[108]>240 and means[115]<157 and means[-1]<19 and means[-4]<44
 assert means[116:1419].min()>9 and means[116:1419].max()<218
 stats={}
 for i,j in zip(cuts,[*list(cuts)[1:],1440]):
  d=frame_diff[i:min(j-1,1436)]
  assert np.min(d)>0.01,('画面重复',i+int(d.argmin()))
  spikes=[]
  for k,v in enumerate(d):
   base=np.median(d[max(0,k-4):k+5])
   if v>4*base+2:spikes.append(i+k+1)
  stats[cuts[i]]=[i,j-1,round(d.min(),4),round(float(np.median(d)),4),round(d.max(),4),spikes]
  print(cuts[i],stats[cuts[i]])
 assert not any(v[-1] for v in stats.values()),'需检查局部异常帧差'
 return {'统计列':['起帧','尾帧','最小亮度帧差','中位帧差','最大帧差','突变清单'],'分镜':stats,'两版最大平均亮度差':round(float(diff.max()),4)}

def proxy_check(p):
 # 4K 与独立试片逐帧对照。全画面帧差容易漏掉远处水面等局部材质突然消失。
 def blocks(path):
  raw=读取(path,'-an','-vf','scale=32:18:flags=area:in_color_matrix=bt709,format=rgb24','-fps_mode','passthrough','-f','rawvideo','-')
  return np.frombuffer(raw,'u1').reshape(1440,18,32,3).astype('i2')
 error=abs(blocks(p)-blocks(qa/'航拍试片_720p.mp4')).mean(axis=3)
 worst=np.argmax(error.reshape(1440,-1).max(axis=1))
 assert error.max()<23,('局部色差过大，检查帧号',int(worst),float(error.max()))
 print('独立试片与 4K 逐帧分区复核通过',round(error.max(),2),int(worst),flush=True)
 return {'每帧分区':576,'帧数':1440,'分区最大RGB平均绝对误差':round(float(error.max()),3),'最大误差所在帧':int(worst)}

def verify():
 result=check_flight() if aerial else check_sources()
 if '--check' in sys.argv:
  if aerial:
   soundtrack(audio)
   return
  opening(stream(qa/'join-test-140.mp4','3840x2160',140),qa/'intro-test-32.mp4')
  soundtrack(audio)
  return
 assert sorted(x.name for x in takes.glob('*.png'))==[f'{i:04d}.png' for i in range(108,1440)]
 packets=stream(movie,'3840x2160',1440)
 stream(review,'1920x1080',1440)
 opening(packets)
 result['音轨']=soundtrack(movie)
 result['画面']=visual(decode(movie,1440),decode(review,1440))
 if aerial:result['分区色差']=proxy_check(movie)
 result['哈希']={f.name:sha(f) for f in (movie,review,project,audio)}
 result['规格']={'编码':'H.264','母片':'3840×2160','预览':'1920×1080','帧率':24,'帧数':1440,'片头':108,'三维':1332}
 (qa/'验收结果.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
 print('通过',result['哈希'],flush=True)
if __name__=='__main__':verify()
