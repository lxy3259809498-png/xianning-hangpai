"""取景、试光、分段出片。仅横版；中断后逐张校验，接着拍。"""
from pathlib import Path
import sys,json,math,time,shutil
import bpy
from mathutils import Vector,Quaternion
from math import radians,pi,sin,cos
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
mode,tag,*selected=sys.argv[sys.argv.index('--')+1:]
s=bpy.context.scene
s.render.engine='CYCLES'
drone=bool(s.get('航拍'))
frames=json.loads((here/('drone' if drone else 'qa')/'横屏轨迹.json').read_text('utf8'))
assert len(frames)==1332 and frames[0]['i']==108
for sh in frames:
 assert 108<=sh['i']<1440
R=s.render
# 长序列曾在 1206 帧开始丢失湖面着色。正式航拍逐帧重建渲染数据。
R.use_persistent_data=not (drone and mode=='full');R.threads_mode='FIXED';R.threads=8
R.image_settings.file_format='JPEG';R.image_settings.quality=98;R.image_settings.color_mode='RGB'
lossless=mode=='full'
if lossless:
 R.image_settings.file_format='PNG';R.image_settings.color_depth='8';R.image_settings.compression=18
ext='.png' if lossless else '.jpg'
R.resolution_x=3840;R.resolution_y=2160
R.resolution_percentage={'quick':16,'look':35,'check':12,'full':100,'bench':100,'review':52,'proxy':35}[mode]
R.film_transparent=False
R.compositor_device='GPU'
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.get_devices_for_type('OPTIX')
for d in p.devices:d.use=(d.type=='OPTIX')
assert any(d.use for d in p.devices)
s.cycles.device='GPU';s.cycles.denoiser='OPTIX';s.cycles.use_denoising=True
s.cycles.samples={'quick':3,'look':6,'check':2,'full':14,'bench':14,'review':8,'proxy':5}[mode]
s.cycles.use_adaptive_sampling=False;s.cycles.use_auto_tile=False
s.cycles.use_animated_seed=False;s.cycles.max_bounces=4
s.cycles.transparent_max_bounces=9;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
s.cycles.sample_clamp_indirect=3.2
# 显影层含发光输出。不要将每棵树的每个叶片当作需重要性采样的网格灯，照明来自单独场灯和太阳。
for m in bpy.data.materials:m.cycles.emission_sampling='NONE'
animated='旅程 01 · relief' in s.objects
R.use_motion_blur=animated and mode in ('full','bench','review','proxy')
R.motion_blur_shutter=.46 if drone else .38
R.motion_blur_position='CENTER'
dest=here/('frames' if mode=='full' else 'qa')/tag
dest.mkdir(exist_ok=True,parents=True)
# 试机时在原机位中采样，正片用保存入工程的相机和运动模糊。
if not animated:
 for m in list(s.timeline_markers):s.timeline_markers.remove(m)
 c=bpy.data.objects.new('测试机位',bpy.data.cameras.new('测试机位'))
 s.collection.objects.link(c);s.camera=c;c.data.clip_start=.067;c.data.clip_end=9000
 c.data.sensor_width=36
sun=next(o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN')
back=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
orig=(sun.rotation_euler.copy(),sun.data.energy,tuple(sun.data.color),sun.data.angle,back.inputs['Strength'].default_value)
def direct(sh):
 global c
 name,i=sh['name'],sh['i']
 if animated:
  s.frame_set(i+1);c=s.camera
  assert c.name.endswith(name),(i,c.name)
  return
 eye,focus=Vector(sh['eye']),Vector(sh['focus'])
 c.location=eye;c.rotation_mode='QUATERNION';c.rotation_quaternion=(focus-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(sh['roll']))
 c.data.lens=sh['lens']
 c.data.dof.use_dof=name in ('bull','motto','books','lake','lane')
 c.data.dof.focus_distance=(focus-eye).length
 c.data.dof.aperture_fstop={'bull':3.6,'motto':3.3,'lake':4.,'books':4.,'lane':5.6}.get(name,6)
 sun.rotation_euler,sun.data.energy,sun.data.color,sun.data.angle,back.inputs['Strength'].default_value=orig
 s.view_settings.exposure={'bull':-.18,'dome':.2,'library':.09,'books':.2,'dining':.13,'lecture':.17,'lane':.24}.get(name,-.045)
 if name in ('dorm','stadium','field','return'):
  sun.rotation_euler=Vector((0,0,-1)).rotation_difference(Vector((.72,.65,-.42)).normalized()).to_euler()
  sun.data.energy=5.37;sun.data.angle=.045;sun.data.color=(1.,.678,.384)
  back.inputs['Strength'].default_value=orig[4]*.66
def check():
 deps=bpy.context.evaluated_depsgraph_get()
 report=[];last=None
 for sh in frames:
  i=sh['i'];name=sh['name'];eye,focus=Vector(sh['eye']),Vector(sh['focus'])
  q=(focus-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(sh['roll']))
  if name==last:
   dist=eye-prev
   hit,v,_,_,obj,_=s.ray_cast(deps,prev,dist.normalized(),distance=dist.length)
   if hit:report.append([i,name,'穿过',obj.name,round((v-eye).length,3)])
  prev=eye;last=name
  for u,v in [(0,0),(-.44,-.44),(.44,-.44),(-.44,.44),(.44,.44)]:
   d=(q@Vector((36*u,20.25*v,-sh['lens']))).normalized()
   hit,pt,_,_,obj,_=s.ray_cast(deps,eye,d,distance=5 if not u else 1.42)
   if hit:report.append([i,name,'四周' if u else '中心',obj.name,round((pt-eye).length,3)])
 (dest/'check.json').write_text(json.dumps(report,ensure_ascii=False),'utf8')
 bad=[r for r in report if r[2]=='穿过' or r[-1]<.21]
 print('check',len(frames),len(report),'obstructed',len(bad),bad[:2],flush=True)
 assert not bad,bad[:8]
def render():
 n=0
 mids={min((p for p in frames if p['name']==name),key=lambda p:abs(p['t']-.50001))['i'] for name in {r['name'] for r in frames}}
 for sh in frames:
  name=sh['name'];i=sh['i'];t=sh['t']
  if selected and name not in selected and str(i) not in selected:continue
  if mode!='full' and str(i) not in selected:
   if mode in ('bench','quick') and i not in mids:continue
   if mode in ('look','review') and t not in (0.,1.) and i not in mids:continue
  path=dest/f'{i:04d}{ext}'
  if path.exists():
   with path.open('rb') as st:
    tail=b'IEND\xaeB\x60\x82' if lossless else b'\xff\xd9'
    st.seek(-len(tail),2)
    assert path.stat().st_size>4500 and st.read()==tail,path
   continue
  ts=time.perf_counter()
  direct(sh)
  if lossless:
   assert shutil.disk_usage(dest).free>5*2**30,'余量不足 5 GiB'
   s.cycles.samples=32 if name in ('lake','bull','books','lane','return') else 24
   if drone:s.cycles.samples=48 if name in ('lake','bull','through','street','return','run') else 36
  tmp=path.with_suffix('.tmp'+ext)
  R.filepath=str(tmp);bpy.ops.render.render(write_still=True)
  assert tmp.stat().st_size>4500
  if lossless:
   with tmp.open('rb') as st:assert st.read(24)[16:24]==b'\x00\x00\x0f\x00\x00\x00\x08\x70'
  tmp.replace(path);n+=1
  print('SAVED',tag,name,i,round(time.perf_counter()-ts,2),flush=True)
 print('RENDER PASS',mode,tag,n,flush=True)
if mode=='check':check()
else:render()
