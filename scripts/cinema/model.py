"""从已交付的模型另存校区横片镜头用场景，单位为米。"""
import bpy,bmesh,ast,sys,json,math,random
import numpy as np
from mathutils import Vector,Matrix,Euler
from math import cos,sin,atan2,pi,radians,sqrt,hypot,exp
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
sc=bpy.context.scene
assert Path(bpy.data.filepath).name=='咸宁校区_开放世界版.blend'
sc.frame_set(50)
bpy.context.view_layer.update()
sc.name='湖北商贸学院 · 咸宁校区 | 光影'
rng=random.Random(2718)
clays=[bpy.data.materials[n] for n in json.loads((here.parent/'walk/layout.json').read_text('utf8'))['mats']]
W,FR,MT,TR,GL,PA,SH,GR=40,9,8,47,55,35,68,58
vs=[];fs=[];ids=[];rounded=[];new_plants=[]
for src,names in [(root/'白模.py','group finish face quad box rect loop prism cyl bar border rail local smooth cam'),(here.parent/'walk/update.py','done letters ball tube material plant plant_mesh cut shell bollard scooter hedge_line bench')]:
 funcs=[n for n in ast.parse(src.read_text('utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name in names.split()]
 assert len(funcs)==len(names.split())
 exec(compile(ast.Module(funcs,[]),str(src),'exec'))
def smoothstep(t):
 t=np.clip(t,0,1)
 return t*t*(3-2*t)
def shift(x,y):
 # 圆场核心刚性平移，球场、楼宇及湖面为固定点。过渡区按两端零导数缓接。
 w=smoothstep((x+217)/19)*smoothstep((-x-19)/143)
 v=smoothstep((-y-222)/100)*smoothstep((y+493)/135)
 return -66*w*v
q=np.arange(-525,-185,.5)
assert np.diff(q+shift(-181,q)).min()>.12
assert json.loads((here/'qa/地标校对.json').read_text('utf8'))['adopted']==[-181,-406]
def deform(o):
 data=o.data
 p=np.empty((len(data.vertices),3),'f')
 data.vertices.foreach_get('co',p.ravel())
 T=np.array(o.matrix_world,dtype='f')
 world=p@T[:3,:3].T+T[:3,3]
 x,y=world[:,:2].T
 dy=shift(x,y)
 # 节点生成的树木仅移动种植点，树形保持原样。
 if o.get('实例数'):
  use=np.empty(len(p),bool)
  data.attributes['植点'].data.foreach_get('value',use)
  for j in np.flatnonzero(use&(np.hypot(x+181,y+340)<16.65)):
   x[j]=-200.4
  dy=shift(x,y)
  dy[~use]=0
 mask=np.abs(dy)>.0001
 if not mask.any():return
 assert data.users==1,o.name
 world[:,1]+=dy
 p[mask]=(world[mask]-T[:3,3])@np.linalg.inv(T[:3,:3]).T
 data.vertices.foreach_set('co',p.ravel())
 data.update()
 print('axis',o.name,int(mask.sum()),flush=True)
for ob in list(sc.objects):
 if ob.type=='MESH':
  if ob.users_collection[0].name.startswith('18 '):
   ob.location.y-=66
  elif ob.name in ['路网 · 环路与登山步道','卧龙山 · 校园台地','文体树池与图书馆缓坡石路缘','图书馆坡道 · 侧向收边'] or (ob.get('实例数') and not ob.users_collection[0].name.startswith('17 ')):
   deform(ob)
 if ob.type=='CAMERA' and '金牛' in ob.name:
  if ob.location.y<-330:ob.location.y-=66
  ob.rotation_euler=(Vector((-181,-406,12.1))-ob.location).to_track_quat('-Z','Y').to_euler()
bpy.context.view_layer.update()
def surface(x,y,*names):
 zs=[]
 for name in names or ('卧龙山 · 校园台地',):
  ob=bpy.data.objects[name];m=ob.matrix_world
  hit,p,_,_=ob.ray_cast(m.inverted()@Vector((x,y,100)),(0,0,-1))
  if hit:zs.append((m@p).z)
 return max(zs) if zs else None
z=surface(-181,-406,'路网 · 环路与登山步道')
print('plaza',z,surface(-181,-406),flush=True)
assert abs(z-9.58)<.12
ink=material('片场 · 粉末黑铝',(.017,.025,.034),.58,.31)
steel=material('片场 · 细砂银灰',(.36,.407,.428),.57,.33)
cream=material('片场 · 象牙白',(.77,.735,.65),.04,.54)
bronze=material('片场 · 黄铜包角',(.49,.27,.082),.81,.31)
teal=material('片场 · 棕榈防护布',(.012,.168,.146),0,.68)
concrete=material('片场 · 耐候挡边',(.28,.28,.248),.04,.82)
signal=material('片场 · 导视蓝',(.018,.087,.218),.2,.31)
glass=material('片场 · 深蓝灰玻璃',(.044,.091,.121),.57,.148)
rubber=material('片场 · 轮胎',(.012,.014,.016),0,.76)
lacquer=material('片场 · 交通红',(.46,.012,.008),.18,.28)
lit=material('片场 · 灯珠',(.96,.8,.60),0,.37)
cold=material('片场 · 球场灯芯',(.78,.88,1.),0,.34)
for mat,co in [(lit,(1.,.57,.23,1)),(cold,(.66,.81,1.,1))]:
 bs=clays[mat].node_tree.nodes.get('Principled BSDF')
 bs.inputs['Emission Color'].default_value=co
 bs.inputs['Emission Strength'].default_value=.12
def node(m):return clays[m].node_tree.nodes.get('Principled BSDF')
def add_lamp(x,y,z,h,angle):
 dx,dy=cos(angle),sin(angle)
 cyl(x,y,z-.23,.136,.73,ink,12)
 bar((x,y,z+.24),(x,y,z+h),.071,steel,10,.042)
 bar((x,y,z+h-.52),(x+.82*dx,y+.82*dy,z+h+.04),.035,steel)
 box(x+.92*dx,y+.92*dy,z+h,.68,.251,.098,ink,angle)
 box(x+.94*dx,y+.94*dy,z+h-.028,.517,.206,.034,lit,angle)
def bezel(ob,w=.014):
 mod=ob.modifiers.new('窄边接光','BEVEL')
 mod.width=w;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.7
 return ob
group('30 · 卫星位置校正 | 主轴、金牛与湖畔')
# 湖边挡墙、环形滴水线和木色指示桩
X,Y=-181.,-406.
for r,d,h,m in [(15.96,.047,.061,49),(15.29,.028,.034,bronze)]:
 for j in range(120):
  a=2*pi*(j+.5)/120
  box(X+r*cos(a),Y+r*sin(a),9.612,2*r*math.tan(pi/120),d,h,m,a+pi/2)
for j in range(60):
 a=j*pi/30
 if abs(sin(2*a))<.17:continue
 box(X+15.705*cos(a),Y+15.705*sin(a),9.624,.235,.055,.017,bronze,a)
for s in (-1,1):
 for j in range(8):
  x=-181.6+s*5.85;y=-241.6-20.3*j
  z=surface(x,y)
  if z is not None:
   cyl(x,y,z-.12,.092,.68,ink,12);cyl(x,y,z+.56,.087,.128,lit,12);cyl(x,y,z+.689,.102,.043,ink,12)
done('金牛圆场 · 嵌线与沿轴庭院矮灯')
# 保留亭子和湖岛，依校方 VR 给护岸增加整段条石、接缝及压顶。
shore=smooth([(-299,-399),(-284,-380),(-245,-381),(-220,-400),(-216,-425),(-238,-449),(-266,-468),(-286,-458),(-305,-437)],3,True)
for p,q in zip(shore,shore[1:]+shore[:1]):
 dx=q[0]-p[0];dy=q[1]-p[1];a=atan2(dy,dx);L=hypot(dx,dy)
 if -228<p[0]<-217 and p[1]>-404:continue
 n=max(1,round(L/1.2))
 for j in range(n):
  x=p[0]+(j+.5)*dx/n;y=p[1]+(j+.5)*dy/n
  box(x,y,.047,L/n+.008,.57,.447,concrete,a)
  box(x,y,.494,L/n-.016,.64,.104,47,a)
done('天鹅湖 · 条石护岸与分段压顶')
for j in range(34):
 x,y,a,n=(*shore[(j*5+23)%len(shore)],rng.uniform(0,6.28),rng.randint(6,11))
 if y>-398 or x>-227:continue
 u=atan2(y+419,x+258)
 for k in range(n):
  XX=x-.65*cos(u)+rng.uniform(-.31,.31);YY=y-.65*sin(u)+rng.uniform(-.31,.31)
  h=rng.uniform(.44,1.1);w=.013;dx=.14*cos(a+k);dy=.14*sin(a+k)
  bar((XX,YY,.21),(XX+dx,YY+dy,h),w,26,4,.004)
  if not k%3:bar((XX+dx,YY+dy,h),(XX+dx*1.15,YY+dy*1.15,h+.118),.017,45,5)
done('天鹅湖 · 岸线疏苇')

# 临水亭背后原坡面存在局部断崖。把坡脚和坡顶之间的 9.3 米落差分配至湖岸绿带。
def bank():
 road=bpy.data.objects['路网 · 环路与登山步道'];land=bpy.data.objects['卧龙山 · 校园台地']
 for ob in [road,land]:
  mesh=ob.data
  p=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',p.ravel())
  A=np.array(ob.matrix_world,dtype='f');q=p@A[:3,:3].T+A[:3,3]
  x,y,z=q.T
  w=smoothstep((x+218)/3)*smoothstep((-195-x)/5)*smoothstep((y+441)/19)*smoothstep((-376-y)/14)
  target=9.3*smoothstep((x+216.5)/20)
  use=np.flatnonzero((w>0)&(z>-.4))
  old=z[use] if ob==land else np.array([surface(*q[j,:2]) for j in use])
  z[use]+=(target[use]-old)*w[use]
  p[use]=(q[use]-A[:3,3])@np.linalg.inv(A[:3,:3]).T
  mesh.vertices.foreach_set('co',p.ravel());mesh.update()
  if ob==road:
   r=ob.data.materials.find(clays[34].name)
   if r<0:ob.data.materials.append(clays[34]);r=len(ob.data.materials)-1
   # 浅红色透水砖连至金牛圆场，平面位置沿用已有路网。
   remap=set(int(j) for j in np.flatnonzero((x>-216)&(x<-196)&(y<-386)&(y>-429)))
   for f in mesh.polygons:
    if f.vertices[0] in remap and mesh.materials[f.material_index].name.startswith(('步道','广场')):f.material_index=r
 bpy.context.view_layer.update()
 planted=0
 for ob in list(sc.objects):
  if not ob.get('实例数') or ob.users_collection[0].name.startswith('17 '):continue
  me=ob.data;T=ob.matrix_world;inv=T.inverted()
  for j,p in enumerate(me.vertices):
   if not me.attributes['植点'].data[j].value or me.attributes['树种'].data[j].value>6:continue
   x,y,h=T@p.co
   if not (-225<x<-194 and -442<y<-376):continue
   z=surface(x,y)
   assert z is not None
   p.co=inv@Vector((x,y,z-.184))
   planted+=1
  me.update()
 print('Regrounded',planted)
bank()
group('30b · 湖岸林下与校训花坛')
green=random.Random(3105)
for j in range(86):
 x=green.uniform(-214.,-198.5);y=green.uniform(-422,-378)
 if surface(x,y,'路网 · 环路与登山步道') is not None:continue
 if j%6==0:plant(x,y,surface(x,y)-.119,green.choice((0,2,4)),green.uniform(4.04,7.68))
 for i in range(green.randrange(3,9)):
  a=x+green.uniform(-1.02,1.02);b=y+green.uniform(-1.5,1.5)
  if surface(a,b,'路网 · 环路与登山步道') is not None:continue
  z=surface(a,b)
  r=green.uniform(.368,1.23)
  plant(a,b,z+.22*r,green.choice((7,7,7,8,11)),r,.875*r)
for j in range(63):
 x=green.uniform(-214.5,-199.1);y=green.uniform(-420,-381)
 if surface(x,y,'路网 · 环路与登山步道') is not None:continue
 s=green.uniform(.126,.457)
 ball(x,y,surface(x,y),s,s*1.27,.78*s,concrete,(.08,.29,1.42*j),8)
done('湖岸 · 坡脚卵石')
plant_mesh()
col.objects[-1].name='天鹅湖 · 分层复植与林下花灌木'
group('31 · 贺胜路与教学前庭 | 实景补足')
# 校方招生航拍里的两排停车区。车身分层，玻璃、轮眉、车灯与车位号独立。
paint=[material('车漆 · '+n,rgb,.54,.255) for n,rgb in [('珠白',(.71,.718,.732)),('墨灰',(.056,.072,.085)),('黑',(.016,.019,.021)),('银',(.32,.357,.361)),('海蓝',(.021,.129,.212)),('绛红',(.291,.015,.014))]]
def car(x,y,z,yaw,color,t):
 # 同一局部坐标系，带倒角的轮廓、车轮内外环和前后窗。
 start=len(vs)
 Z=z
 w=.906+.04*t;front=2.19+.127*t
 def ring(a,b,y0,y1,z,r):
  row=[]
  for j,(xx,yy) in enumerate(((a-r,y0+r),(b-r,y1-r),(-b+r,y1-r),(-a+r,y0+r))):
   for k in range(4):
    angle=(j-1+k/3)*pi/2
    row.append((xx+r*cos(angle),yy+r*sin(angle),z))
  return row
 def loft(rows,m):
  for p,q in zip(rows,rows[1:]):
   for j in range(len(p)):quad(p[j-1],p[j],q[j],q[j-1],m)
  b=len(vs);vs.extend(rows[-1]);face(tuple(range(b,b+len(rows[-1]))),m)
 belt=.873+.08*t
 loft([ring(w-.091,w-.067,-front+.118,front-.125,.188,.32),
       ring(w-.033,w-.031,-front+.037,front-.051,.264,.309),
       ring(w,w,-front,front,.465,.253),
       ring(w-.016,w-.016,-front+.008,front-.023,.722,.277),
       ring(w-.061,w-.066,-front+.102,front-.157,belt-.058,.357),
       ring(w-.099,w-.095,-front+.186,front-.324,belt,.361)],color)
 t1=1.381+.19*t
 base=ring(.842,.822,-1.728-.18*t,1.351,belt-.031,.194)
 top=ring(.706,.656,-1.147-.419*t,.56,t1,.191)
 loft([base,top],glass)
 loft([ring(.722,.673,-1.167-.419*t,.59,t1-.017,.213),
       ring(.686,.639,-1.102-.424*t,.521,t1+.045,.236),
       ring(.599,.516,-.975-.413*t,.454,t1+.077,.253)],color)
 for j in (2,5,10,13):bar(base[j],top[j],.052,color)
 for s in (-1,1):
  box(s*(w-.047),-.01,.194,.05,2.148,.089,ink)
  for b in (-1.423,1.393):
   # 车轮侧壁、五辐轮毂与轮眉。轮胎下沿贴住原车位。
   bar((s*(w-.187),b,.336),(s*(w+.021),b,.336),.331,rubber,28)
   bar((s*(w+.019),b,.336),(s*(w+.031),b,.336),.231,steel,24)
   bar((s*(w+.03),b,.336),(s*(w+.035),b,.336),.205,ink,24)
   for k in range(5):
    a=2*pi*k/5+.087
    bar((s*(w+.046),b,.336),(s*(w+.039),b+.207*cos(a),.336+.207*sin(a)),.042,steel,6,.022)
   bar((s*(w+.047),b,.336),(s*(w+.057),b,.336),.063,9,12)
   tube([(s*(w+.004),b+.358*cos(k*pi/14),.336+.358*sin(k*pi/14),.028) for k in range(15)],ink,7)
  # 车窗下沿及门把手
  bar((s*.846,-.231,belt-.018),(s*.694,-.187,t1),.054,ink)
  bar((s*.841,-1.539-.196*t,belt-.022),(s*.821,1.16,belt-.022),.019,steel)
  for j in (-.929,.053):
   box(s*(w-.025),j,.744+.049*t,.034,.211,.039,steel)
  bar((s*.823,.809,belt),(s*.973,.736,belt+.107),.032,ink)
  ball(s*.994,.726,belt+.109,.145,.106,.086,color,n=10)
  ball(s*.997,.654,belt+.113,.121,.053,.069,glass,n=10)
  box(s*.566,front-.039,.59,.457,.087,.114,glass)
  box(s*.566,front+.006,.648,.446,.013,.035,cold)
  box(s*.616,front-.006,.35,.249,.076,.085,ink)
  box(s*.621,front+.034,.351,.166,.021,.035,steel)
  box(s*.535,-front+.035,.591,.462,.067,.143,lacquer)
  box(s*.536,-front-.009,.674,.405,.031,.035,89)
  box(0,s*(front+.021),.458,.446,.017,.148,signal)
  box(0,s*(front+.03),.443,.405,.01,.009,steel)
 box(0,front-.038,.331,.844,.104,.272,ink)
 for j in range(3):box(0,front+.015,.36+j*.091,.781,.012,.021,steel)
 bar((0,front-.02,.681),(0,front+.011,.681),.067,steel,16)
 for j in range(start,len(vs)):
  a,b,c=vs[j];vs[j]=(x+a*cos(yaw)-b*sin(yaw),y+a*sin(yaw)+b*cos(yaw),Z+c)
parked=0
for x0,y,count in [(-263,-211,20),(-263,-198,20),(-156,-211,20),(-156,-198,20),(2,-302,23),(201,12,20),(327,12,22),(418,12,24)]:
 for i in range(count):
  if rng.random()>.37 or i in (0,1,count-1):continue
  a=x0+(i+.5)*2.6+rng.uniform(-.07,.07);b=y+rng.uniform(-.16,.16)
  z=surface(a,b,'停车位与教学广场')
  assert z is not None,(a,b)
  car(a,b,z-.004,rng.choice((0,pi))+rng.uniform(-.033,.033),rng.choices(paint,[47,11,20,13,5,4])[0],rng.randrange(2))
  parked+=1
done('教学及生活区 · 停放车辆 %d 辆'%parked)
# 门前路面虚线、停让线、识别杆和折叠栏。
for s in (-1,1):
 for k in range(4):
  u=-343.7+3.69*k
  box(u,-339+.128*(u+316)+s*3.15,.301,1.43,.113,.014,2,.124)
 for k in range(2):
  u=-332.3;y=-339+.128*(u+316)+s*(1.58+3.06*k)
  box(u,y,.317,2.07,.149,.013,2,.124)
  for side in (-1,1):box(u-s*.749,y-s*.09+side*.21,.317,.828,.115,.014,2,.124+s*side*.54)
 for j in range(5):
  x=-342.4+3.47*j;y=-339+.128*(x+316)+s*6.39
  cyl(x,y,.22,.096,.752,steel,12)
  cyl(x,y,.824,.097,.048,lacquer,12)
  cyl(x,y,.962,.097,.039,ink,12)
 add_lamp(-345.5,-342.84+13.5*s,.12,6.92,-s*pi/2)
# 植栽带在入口两侧，不挡标志和行车视线。
for s in (-1,1):
 for j in range(7):
  x=-312.4+5.85*j;y=-214+.129*(x+324)+s*5.53
  z=surface(x,y)
  if z==None:continue
  cyl(x,y,z-.02,.268,1.62,teal,12)
  for i in range(6):cyl(x,y,z+.096+.291*i,.277,.022,FR,12)
  cyl(x,y,z+.07,.591,.105,47,16);cyl(x,y,z+.177,.509,.032,57,16)
  for a in (0.,2.094,4.189):bar((x+cos(a)*.71,y+sin(a)*.71,z+.11),(x+cos(a)*.227,y+sin(a)*.227,z+1.27),.034,45,6)
  if j in (1,4):add_lamp(x+2.5,y+.94*s,z,5.3,-s*pi/2)
done('入口与行政楼 · 标线、止车柱、棕榈护套及三向支撑')
for t in (-1,1):
 for x in (-180+t*27.9,-180+t*77.5):
  add_lamp(x,-193.0,5.46,5.72,-pi/2)
 for j in range(2):
  y0=-186+j*18;b=5.54+j*2.7
  for k in range(18):
   y=y0+k*12/18
   box(-180+t*4.41,y+.058,b+(k+1)*.15+.002,6.55,.061,.005,concrete)
   box(-180+t*4.41,y-.011,b+(k+1)*.15-.042,6.709,.015,.04,47)
   for dx in (1.25,7.52):box(-180+t*dx,y+.027,b+(k+1)*.15-.09,.21,.054,.052,lit)
  for k in range(6):box(-180+t*6.89,y0+12.8+.87*k,b+2.701,.496,.81,.026,49)
 for y in (-189,-168,-153):
  for j in range(2):
   x=-180+t*(10.72+j*9)
   z=surface(x,y)
   if z is None:continue
   box(x,y,z-.18,.55,.55,.32,47);box(x,y,z+.14,.38,.38,.59,ink);box(x,y,z+.73,.41,.41,.175,lit);box(x,y,z+.91,.45,.45,.061,steel)
done('教学楼 · 踏步防滑槽、盲道与庭前矮灯')

group('32 · 青春运动场 | 场地与灯光')
# 卫星影像中直道有延伸起跑区。两端各补一条齐线，辅助线与罩灯不改跑道半径。
for side in (-1,1):
 for i in range(8):
  x=side*(36.5+1.22*(i+.5))
  for k in (-1,1):
   box(x,k*62.2,11.862,1.21,.079,.014,1)
   box(x,k*51.3,11.867,.226,.08,.014,1)
  # 白色分道数字是贴在水平跑道上的几何字形。
  a=len(vs)
  letters(str(i+1),0,0,0,.71,1.17,1,font='arialbd.ttf')
  for j in range(a,len(vs)):
   u,_,v=vs[j];vs[j]=(x+side*u,side*(-61.12+v),11.879)
  for k in range(8):
   y=-36+k*10.08
   for h in (-1,1):box(x+h*.458,y,11.878,.212,.046,.011,2)
 for k in range(58):
  y=-61.8+k*2.17
  box(46.69*side,y,11.754,.18,2.14,.047,steel)
  for j in range(8):box(46.69*side,y-.94+j*.263,11.801,.137,.054,.005,ink)
 for j in (-1,1):
  # 角球旗与角球区
  x=side*33;y=j*52.5
  cyl(x,y,11.894,.022,1.54,1,10)
  quad((x,y,13.43),(x+.209,y+.021,13.42),(x+.48,y-.043,13.28),(x,y,13.124),2)
  for k in range(10):
   a=pi*k/20;b=a+pi/20
   bar((x-side*cos(a),y-j*sin(a),11.895),(x-side*cos(b),y-j*sin(b),11.895),.039,1,5)
 for x in (-52.,62.):
  for y in (side*47.,side*67.):
   cyl(x,y,11.675,.427,.56,concrete)
   cyl(x,y,12.22,.306,.112,steel)
   for j in range(6):
    a=2*pi*j/6;cyl(x+.244*cos(a),y+.244*sin(a),12.313,.036,.067,ink,6)
   for j in range(18):
    box(x+.143,y,12.6+.718*j,.16,.42,.029,steel)
   for j in (-1,1):bar((x,y,27.03),(x,y+j*1.28,28.47),.046,steel)
   for j in range(4):
    for k in range(2):
     yy=y+(j-1.5)*.71;zz=11.75+16.8+k*.67+.26
     box(x-(-1 if x<0 else 1)*.2,yy,zz-.198,.034,.476,.393,cold)
# 仿真实际看台分区。给主席台加上顶板、红色檐带、台阶收边。
for j in (-1,1):
 for k in range(6):
  x=53.22+k*1.25
  for i in range(4):
   y=j*(10.89+10.5*i+9.38)
   box(x,y,11.835+.36*k,.54,1.06,.2,47)
   box(x+.40,y,12.006+.36*k,.24,1.06,.039,2)
 for i in range(4):
  y=(11+i*10.5+8.98)*j
  bar((52.,y,12.59),(59.87,y,14.88),.044,steel)
  for k in (0,2,4,6):
   x=52.18+k*1.25;cyl(x,y,11.76+.36*k,.038,.9,steel,8)
for u in (-8.42,-4.2,0,4.2,8.42):
 box(59.66,u,13.69,.115,.12,3.36,steel)
 bar((59.66,u,16.71),(55.36,u,17.09),.073,steel)
box(57.88,0,17.156,5.86,18.84,.125,cream)
box(54.92,0,16.91,.14,18.98,.383,lacquer)
for j in range(17):box(57.91,(j-8)*1.12,17.28,5.88,.044,.04,steel)
done('田径场 · 分道数字、角球区、排沟与看台雨棚')
group('33 · 屋面与窗廊 | 细部')
# 按既有公共建筑屋面标高摆设备，避开中庭、天井和楼梯间。
def heatpump(x,y,z):
 box(x,y,z,2.27,1.36,.205,concrete)
 box(x,y,z+.203,2.06,1.19,1.23,steel)
 for s in (-1,1):
  box(x,y+.6*s,z+.34,1.83,.025,.937,ink)
  for k in range(7):box(x,y+.622*s,z+.38+.137*k,1.839,.036,.04,steel)
  cyl(x+.504*s,y,z+1.425,.455,.055,ink,18)
  cyl(x+.504*s,y,z+1.477,.102,.032,steel,12)
  for k in range(3):box(x+.504*s,y,z+1.485,.84,.052,.024,steel,k*pi/3)
def roof_detail(x1,x2,y1,y2,z,n):
 for x in np.arange(x1+3,x2,5.2):box(x,(y1+y2)*.5,z,.027,y2-y1,.02,concrete)
 for y in np.arange(y1+3,y2,5.2):box((x1+x2)*.5,y,z,x2-x1,.023,.018,concrete)
 for j in range(n):
  x=x1+4.13+j*2.61;y=y1+4.15
  heatpump(x,y,z)
  bar((x,y+1,z+.56),(x,y+1,z+.18),.073,steel,8)
  bar((x,y+.43,z+.56),(x,y+1,z+.56),.073,steel,8)
 for j in range(2):bar((x1+2,y1+5.12+.24*j,z+.18),(x2-3,y1+5.12+.24*j,z+.18),.072,steel,10)
 for x in np.arange(x1+1.8,x2-2.9,3.6):box(x,y1+5.21,z,.151,.68,.136,47)
 for x in np.arange(x1+3,x2-2,9.41):
  for y in (y1+1.38,y2-1.35):
   cyl(x,y,z,.124,.672,steel,10)
   cyl(x,y,z+.65,.246,.15,ink,10);cyl(x,y,z+.81,.321,.09,steel,12)
for x in (-232.6,-127.4):roof_detail(x-24.6,x+24.6,-188,-169.9,27.631,5)
for x in (18.4,76):roof_detail(x-15,x+15,-379,-333,32.572,4)
roof_detail(2.8,91.2,-331.3,-308,32.572,6)
for y in (108.23,144.42):roof_detail(114.2,144.1,y-7.98,y+7.98,37.634,4)
# 外墙垂直雨水管与卡箍
for x in (-258.13,-207.11,-152.87,-101.94):
 cyl(x,-189.74,6.03,.08,21.41,steel,10)
 for k in range(8):cyl(x,-189.74,6.59+2.76*k,.102,.064,ink,10)
for x in (-.26,):
 for y in (-309.8,-338.66,-349.87,-377):
  cyl(x,y,9.22,.081,21.52,steel,10)
  for k in range(8):cyl(x,y,9.7+2.83*k,.1,.093,ink,10)
done('图书馆与教学楼 · 屋面分格、风机、管架与雨水管')
# 原工程为四组玻璃双开门，替换门拉手的旧块体，保留原有蓝色横条与铺装。
north=sc.objects['图书馆 · 北院六层｜底部两层架空连桥']
before=len(north.data.vertices)
cut(north,lambda x,y,z:-.899<x<-.31 and abs(y+348.52)<3.125 and 9.67<z<10.55)
assert before-len(north.data.vertices)==80,before-len(north.data.vertices)
for j in range(4):
 y=-348.52+(j-1.5)*1.575
 box(-.607,y,9.233,.018,1.472,.579,40)
 for s in (-1,1):
  a=y+s*.119
  bar((-.776,a,9.614),(-.776,a,10.427),.022,steel,12)
  for h in (9.685,10.352):bar((-.79,a,h),(-.427,a,h),.019,steel,10)
  box(-.578,y+s*.563,11.317,.083,.283,.063,9)
for i in range(8):
 y=-348.52+1.746*(i-3.5)
 box(.125,y,13.38,.041,.971,.047,cold)
done('图书馆 · 四组双开门五金、磨砂下栏与门厅灯带')
# 公示总图 40、42 的 1/7 栋路口。原路由一条 8 米长弯和一条 6 米东西路重叠，弯道切进了坡脚。
group('33b · 宿舍区 | 一栋路口与院落')
reg=json.loads((here/'ref/dorm/宿舍屋面校对.json').read_text('utf8'))
assert reg['中位残差米']<3 and reg['时间']==20240423
def dorm_road():
 ob=sc.objects['路网 · 环路与登山步道']
 me=ob.data
 assert not ob.rotation_euler.z and me.users==1 and not vs
 coords=np.empty((len(me.vertices),3),'f')
 me.vertices.foreach_get('co',coords.ravel())
 world=coords+np.array(ob.location)
 mat=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',mat)
 ends=np.r_[0,np.flatnonzero(np.diff(mat))+1,len(mat)]
 repaired=0
 for a,b in zip(ends[:-1],ends[1:]):
  if b-a<2500:continue
  lower=world[me.polygons[a].vertices[0]]
  upper=world[me.polygons[b-1].vertices[1]]
  if not (-285<lower[0]<-274 and -345<lower[1]<-336 and abs(upper[0]-69)<.01 and 81<upper[1]<84):continue
  asphalt=me.materials[mat[a]]==clays[59]
  n=4 if asphalt else 6
  i=next(j for j in range(a+n,b-n,n+2) if world[me.polygons[j].vertices[0],1]>27)
  start=me.polygons[i].vertices[0];end=me.polygons[b-1].vertices[-1]+1
  assert end-start==4*(b-i) and (b-i-n)%(n+2)==0
  rows=(b-i-n)//(n+2)
  prev=[tuple(world[me.polygons[j].vertices[0]]) for j in range(i,i+n)]
  prev.append(tuple(world[me.polygons[i+n-1].vertices[3]]))
  # 接缝沿用原截面，向 1 栋入口以后渐收至总图的 6 米，两侧各留 1.8 米人行带。
  x0,y0,z=np.mean(prev,axis=0)
  for j in range(1,rows+1):
   y=y0+(86.5-y0)*j/rows;f=(y-35)/44
   x=x0-4.37*smoothstep(f)
   slope=-4.37*6*f*(1-f)/44 if 0<f<1 else 0
   width=(8 if asphalt else 11.6)-2*smoothstep((y-28)/22)
   line=[]
   for l in range(n+1):
    u=width*(.5-l/n)/hypot(1,slope)
    line.append((x+u,y-u*slope,z))
   pairs=list(zip(line,line[1:]))
   if j==rows:
    for p,q in pairs:quad(p,q,(*q[:2],z-.45),(*p[:2],z-.45),0)
   for l,(p,q) in enumerate(pairs):quad(prev[l],p,q,prev[l+1],0)
   for p,q in [(line[0],prev[0]),(prev[-1],line[-1])]:
    quad(p,q,(*q[:2],q[2]-.45),(*p[:2],p[2]-.45),0)
   prev=line
  assert len(vs)==end-start and len(fs)==b-i
  coords[start:end]=np.array(vs)-np.array(ob.location)
  vs.clear();fs.clear();ids.clear()
  repaired+=1
 assert repaired==2
 me.vertices.foreach_set('co',coords.ravel());me.update()
 # 旧地形抬升过早，透过五栋坡道的透水砖。把上升段移至挡墙之后。
 ob=sc.objects['卧龙山 · 校园台地'];me=ob.data
 coords=np.empty((len(me.vertices),3),'f');me.vertices.foreach_get('co',coords.ravel())
 x,y,z=(coords+np.array(ob.location)).T
 mask=(x>87)&(x<173)&(y>=88)&(y<=94.1)
 coords[mask,2]=13+3.1*(1-smoothstep((x[mask]-86)/48))-ob.location.z
 me.vertices.foreach_set('co',coords.ravel());me.update()
 bpy.context.view_layer.update()
 assert abs(surface(175.55,76,'路网 · 环路与登山步道')-13.233)<.012
 assert surface(159,76,'路网 · 环路与登山步道') is None
dorm_road()
# 1 栋入口一侧补齐人行道，坡脚转角作圆弧退让，保留七栋入口的集散前坪。
def dorm_curbs():
 # 两个圆角之间填满至东西向车道的南边线，柏油低于既有车道 1 厘米。
 rect(165.94,83.23,185.06,83.89,12.96,.272,59)
 for sign in (-1,1):
  for y in range(29,71):
   if sign==1 and 45<=y<54:continue
   x=179.867-4.37*smoothstep((y+.5-35)/44)
   a=-atan2(-4.37*6*max(0,(y+.5-35)/44)*max(0,1-(y+.5-35)/44)/44,1)
   w=4-smoothstep((y+.5-28)/22)
   box(x+sign*(w+.098)*cos(a),y+.5+sign*(w+.098)*sin(a),13.145,.165,1.008,.158,47,a)
  # 在弯道前落横道，人行带两端渐变到车道标高。
  line=None
  for t in range(7):
   y=71+.97*t
   x=179.867-4.37*smoothstep((y-35)/44)
   edge=(x+sign*2.99,y,13.176 if t in (0,6) else 13.237)
   back=(x+sign*4.78,y,13.176)
   if line:
    a,b=line
    quad(*( (a,edge,back,b) if sign<0 else (b,back,edge,a) ),35)
    quad(a,edge,(*edge[:2],13.156),(*a[:2],13.156),35)
   line=edge,back
  cx=175.5+sign*9.55
  for j in range(16):
   a=(j+.5)*pi/32
   x=cx-sign*6.46*cos(a);y=76.82+6.46*sin(a)
   u=j*pi/32;v=(j+1)*pi/32
   def turn(t,r):return (cx-sign*r*cos(t),76.82+r*sin(t))
   prism([turn(u,6.46),turn(v,6.46),(cx-sign*6.84,76.82+6.46*sin(v)),(cx-sign*6.84,76.82+6.46*sin(u))],12.96,.271,59)
   prism([turn(u,6.46),turn(u,4.66),turn(v,4.66),turn(v,6.46)],12.928,.245,35)
   if sign>0 and j>=11:
    for i in range(len(vs)-4,len(vs)):
     px,py,pz=vs[i];vs[i]=(px,py,pz+smoothstep((px-182.2)/2.2)*(.045+.011*(py-80.2)))
   box(x,y,13.16,.165,.638,.147,47,-sign*a)
  a=sign*.52
  for x,y,z,angle in [(cx-6.81*sin(a),76.82+6.81*cos(a),13.232,a),(175.5+sign*8.1,89.36,13.251,0)]:
   box(x,y,z-.013,.792,.38,.017,ink,angle)
   for j in range(-5,6):box(x+j*.067*cos(angle),y+j*.067*sin(angle),z+.004,.028,.386,.005,steel,angle)
 for j in range(8):
  y=71.94+j*.567
  box(179.867-4.37*smoothstep((y-35)/44),y,13.235,5.95,.317,.009,1)
 # 横道落点接上一栋红砖步道，向路面缓抬 4 厘米，东侧让出第一棵行道树。
 rect(184.39,78.46,185.38,80.206,12.948,.269,34)
 k=len(vs)
 prism([(184.39,80.2),(188.21,80.2),(188.21,83.75),(185.04,83.75),(185.04,81.48),(184.39,81.48)],12.94,.278,35)
 for i in range(k+6,len(vs)):
  x,y,z=vs[i];vs[i]=(x,y,z+.011*(y-80.2))
 done('生活区 · 入口路缘、排水与过街标线')
dorm_curbs()
# 横道原先延到了路缘之外，贴合两侧的渐斜沥青边线，漆面高出路面约 3 毫米。
mark=sc.objects['生活区 · 斑马线、井盖与中心标线']
for v in mark.data.vertices:
 x,y,z=mark.matrix_world@v.co
 if 185<x<194:
  v.co.y+=(1.11 if y<85 else -.024)-.015*(x-185.7)
  v.co.z-=.023
 elif 194<x<262:v.co.z-=.016
 elif 290<x<370:v.co.z-=.006
mark.data.update()
# 两期影像叠看。1、3、4 栋东连廊呈浅色，5 栋双排与 7、8 栋 L 形主体为白屋面。
def dorm_roofs():
 white=material('屋顶 · 灰白隔热板',(.702,.67,.605),.15,.59)
 sand=material('屋顶 · 浅陶褐防水层',(.315,.198,.141),.025,.76)
 for i,x,y,z in [(1,187,73,35.395),(2,292,72,36.795),(3,417,72,36.795),(4,392,-6,37.595),(5,91.5,153,37.625)]:
  ob=next(o for o in sc.objects if o.name.startswith(str(i)+' 号学生公寓 ·'))
  me=ob.data
  index=len(me.materials);me.materials.append(clays[white]);me.materials.append(clays[sand])
  bright=0
  for f in me.polygons:
   if f.normal.z<.96 or f.area<136:continue
   c=ob.matrix_world@f.center
   if i in (1,3,4) and abs(c.x-x-74.74)<.15 and abs(c.z-z+.03)<.012:
    f.material_index=index
    for k in range(-9,10):box(c.x,c.y+k*1.11,c.z,6.05,.028,.014,steel)
   if abs(c.z-z)>.014:continue
   middle=abs(c.x-x-39)<9
   f.material_index=index+int(not middle and i!=5)
   bright+=int(middle)
  assert bright==2,(i,bright)
  for row in range(2):
   X=x+39+row*3.5 if i!=5 else 129
   Y=y-3.5-40*row if i!=5 else (144.42,108.23)[row]
   if i!=5:
    for u in range(-7,8):
     box(X+u*2,Y,z,.025,16.39,.018,steel)
    # 屋面条形设备与排气帽。机房靠中心，前缘另留检修带。
    for j in range(11):
     px=X+(j-5)*1.83
     box(px,Y-5.41,z+.02,1.78,1.21,.122,steel)
     box(px,Y-5.41,z+.14,1.69,1.124,.049,glass)
     for q in (-1,1):box(px+q*.278,Y-5.41,z+.19,.014,1.115,.006,steel)
    for q in (-1,1):
     for k in (-5.6,-2.,1.6,5.2):
      cyl(X+q*13.17,Y+k,z,.128,.724,steel,12)
      cyl(X+q*13.17,Y+k,z+.714,.218,.146,ink,12)
    for side in (-1,1):
     xx=X+side*15.51;yy=Y+(-8.66 if row else 8.66)
     base=(13.21 if i==1 else 14.61)
     cyl(xx,yy,base+.283,.071,z-base-.248,steel,10)
     for k in range(9):cyl(xx,yy,base+.51+2.57*k,.092,.054,ink,10)
   else:
    for a,b,cy in [(91.5,113.5,(140.19,106.26)[row]),(113.5,144.8,Y),(144.8,170.25,(140.71,106.81)[row])]:
     for t in np.arange(a+.8,b-.41,1.57):box(t,cy,z,.027,16.76,.018,steel)
    rect(159.9,cy-8.325,169.965,cy+8.32,z,.022,sand)
    for j in range(10):
     box(X+(j-4.5)*2.05,Y-6.49,z+.027,1.95,1.02,.085,glass)
  done(str(i)+' 栋 · 浅色屋面与检修带')
 for i,x,y,w,d,h,z in [(7,189,102,102,53.6,20.4,42.235),(8,310.6,103.95,65.6,39.45,18.6,43.635)]:
  ob=sc.objects[f'{i} 号学生公寓 · L 形']
  roof=[p for p in ob.data.polygons if p.normal.z>.99 and p.area>300 and abs((ob.matrix_world@p.center).z-z)<.012]
  assert len(roof)==2
  ob.data.materials.append(clays[white])
  for p in roof:p.material_index=len(ob.data.materials)-1
  for bx,by,bw,bd in [(x,y,w,h),(x if i==7 else x+w-h,y+h,h,d-h)]:
   for u in np.arange(bx+1,bx+bw-.4,2.2):box(u,by+bd/2,z,.036,bd-.61,.018,steel)
   for v in np.arange(by+1,by+bd-.4,5.4):box(bx+bw/2,v,z,bw-.61,.045,.024,steel)
   for side in (-1,1):
    for v in np.arange(by+1.74,by+bd-1,4.3):
     cx=bx+bw/2+side*(bw*.5-1.6)
     cyl(cx,v,z,.18,.56,steel,12);cyl(cx,v,z+.55,.249,.086,ink,12)
  for v in (-1.62,1.65):
   for j in range(9 if i==7 else 6):
    cx=x+w*.5+2.024*(j-4);cy=y+h*.5+v
    for step in (-.59,.59):box(cx+step,cy,z,.078,1.27,.324,steel)
    box(cx,cy,z+.302,1.94,1.196,.169,concrete)
    box(cx,cy,z+.47,1.77,1.07,.04,glass)
    for k in range(3):box(cx+.451*(k-1),cy,z+.509,.025,1.066,.021,steel)
  done(f'{i} 栋 · L 形屋面分缝、设备基座和通气管')
dorm_roofs()
# 两处公开地址曾明确指向架空层。用通用橱窗表达业态，店面范围由柱跨限定。
def ground_bay(num,x,front,ang,label,panel):
 # 正面为局部负 Y。两侧留出原结构柱，不封入口。
 h=3.068 if num==2 else 3.17
 floor=14.612
 box(0,1.43,.0,6.93,4.33,.037,19)
 box(0,1.57,h-.11,6.988,3.39,.118,39)
 for side in (-1,1):
  box(side*3.407,1.54,.035,.134,3.33,h-.075,39)
  box(side*3.256,.01,.039,.197,.22,h-.136,9)
 box(0,3.144,.033,6.876,.13,h-.042,44)
 box(0,-.547,2.438,6.96,.524,.594,panel)
 box(0,-.789,2.375,6.982,.822,.071,ink)
 box(0,-1.148,2.354,6.783,.039,.023,lit)
 box(0,-.795,2.994,6.992,.148,.057,steel)
 letters(label,0,-.825,2.724,4.24,.388,42)
 for u in (-2.62,-1.574,-.525,.525,1.574,2.62):
  box(u,.059,.087,1.0,.031,2.26,56)
  box(u,.011,1.09,1.0,.027,.084,panel)
  if abs(u)<1.0:
   t=math.copysign(.136,u)
   for e in (.87,1.44):bar((t,-.145,e),(t,.063,e),.016,steel)
   cyl(t,-.14,.852,.017,.627,steel,10)
 for u in range(-3,4):box(1.05*u,.036,.055,.063,.105,2.354,9)
 for z in (.04,1.978,2.339):box(0,.026,z,6.43,.086,.056,9)
 for u in (-2.063,2.063):
  box(u,1.54,2.873,1.976,.136,.048,41)
  box(u,2.814,.04,2.29,.382,2.009,45)
  for j in range(4):
   z=.57+.364*j
   box(u,2.473,z,2.276,.482,.044,44)
   box(u,2.237,z-.024,2.277,.032,.062,cream)
   for l in range(12):
    a=u+(l-5.5)*.183
    mat=(38,panel,89,signal,90,88)[(int(l/2)+j*2+len(label))%6]
    b=.184+.027*((l+j)%4)
    if (j+int(u>0))%2:
     box(a,2.385,z+.044,.151,.177,b,mat)
     box(a,2.29,z+b*.64,.114,.019,.075,cream)
    else:
     cyl(a,2.388,z+.044,.068,b,mat,10)
     cyl(a,2.388,z+b*.6,.07,.055,cream,10)
     cyl(a,2.388,z+b+.044,.042,.023,steel,10)
    if l%2:box(a,2.211,z-.017,.117,.022,.036,88)
  box(u,1.16,.038,2.108,.674,.826,45)
  box(u,1.16,.864,2.18,.74,.061,12)
  box(u-.24,1.16,.928,.325,.17,.266,ink)
  box(u-.24,1.073,.976,.283,.02,.193,15)
  for j in range(3):
   a=u+.44+j*.164
   bar((a,.983,.927),(a,.983,1.06),.045,38,12,.058)
   cyl(a,.983,1.06,.061,.016,panel,12)
  if num==4:
   for a in (u-.61,u+.594):
    cyl(a,1.16,2.2,.009,.769,9)
    bar((a,1.16,2.13),(a,1.16,2.39),.194,panel,12,.04)
    cyl(a,1.16,2.118,.18,.026,41)
   # 咖啡机和磨豆机，茶饮铺使用带龙头的茶桶。
   if '鲜' in label:
    for j in range(3):
     a=u+.23+j*.32
     cyl(a,1.304,.93,.14,.428,steel,16)
     cyl(a,1.304,1.35,.147,.061,ink,16)
     bar((a,1.181,1.009),(a,1.102,1.009),.024,ink)
   else:
    box(u+.453,1.35,.927,.928,.44,.083,ink)
    box(u+.453,1.475,1.01,.932,.141,.34,steel)
    box(u+.453,1.365,1.331,.96,.438,.194,panel)
    for k in (-1,1):
     a=u+.452+k*.209
     cyl(a,1.231,1.234,.074,.098,9)
     bar((a,1.197,1.251),(a+.111,.982,1.207),.023,ink)
     for j in range(3):cyl(a+.115*j,1.347,1.525,.046,.084,38,10)
    cyl(u-.71,1.276,.925,.121,.437,ink,16)
    bar((u-.71,1.276,1.362),(u-.71,1.276,1.591),.076,45,16,.142)
    cyl(u-.71,1.276,1.591,.144,.038,ink,16)
   box(u,2.54,2.074,2.317,.057,.601,panel)
   words=('鲜果茶','轻乳茶') if '鲜' in label else ('手冲咖啡','拿铁') if panel!=signal else ('生椰拿铁','美式咖啡')
   letters(words[int(u>0)],u,2.499,2.383,1.76,.255,42)
  elif u>0:
   for j in range(3):
    a=u+.661*j-.683
    box(a,1.164,.926,.615,.29,.074,44)
    for k in range(4):
     box(a+(k-1.5)*.141,1.157,1.,.117,.185,.163+.052*(k%2),(89,88,90,panel)[(j+k)%4])
  else:
   box(u,.802,.122,1.963,.029,.617,panel)
   letters('便 民 服 务' if '超市' in label else '收 银 台',u,.778,.447,1.26,.172,42)
 if num==2:
  # 玻璃冷柜、饮品排面及价签。各店独立陈设，留出中间通道。
  box(0,2.728,.04,1.771,.657,2.264,ink)
  for j in range(6):
   z=.184+j*.301
   box(0,2.306,z,1.703,.412,.039,steel)
   for k in range(14):
    a=(k-6.5)*.117
    mat=(teal,89,panel,88,signal,38)[(k//3+j+len(label))%6]
    cyl(a,2.22,z+.04,.047,.168,mat,8)
    cyl(a,2.22,z+.11,.048,.054,cream,8)
    cyl(a,2.22,z+.204,.026,.049,mat,8)
  for a in (-.853,0,.853):
   box(a,2.041,.129,.042,.083,1.958,9)
   if a:box(a*.94,2.075,.14,.016,.039,1.894,41)
  box(0,2.068,.131,1.66,.027,1.914,56)
  box(0,2.184,2.027,1.762,.371,.28,panel)
  letters('冷 藏 饮 品',0,1.987,2.171,1.318,.16,42)
  for a in (-.26,.26):
   box(a,-.043,1.404,.095,.019,.159,panel)
   letters('推',a,-.062,1.485,.076,.083,42)
 if label=='美宜佳':
  # 店铺相册中横向灯带绕过转角，门外有红色地垫、折叠桌和周转箱。
  for z in (2.463,2.943):
   box(0,-.816,z,6.976,.026,.036,41)
   box(3.482,-.276,z,.025,1.052,.036,41)
  box(3.394,-.274,2.437,.16,1.066,.592,lacquer)
  letters(label,3.503,-.28,2.722,.86,.29,42,pi/2)
  box(0,-.487,.039,2.089,.764,.014,lacquer)
  for j in range(-4,5):
   cyl(j*.717,-.63,2.325,.064,.036,41,10)
  for u,v,w,d,h in [(-2.25,-1.363,1.37,.604,.743),(-3.25,-1.408,.38,.381,.42),(-1.253,-1.452,.38,.382,.42)]:
   box(u,v,h,w,d,.035,cream)
   for k in (-1,1):
    for t in (-1,1):
     bar((u+k*w*.37,v+t*d*.4,.04),(u+k*w*.37,v-t*d*.389,h),.018,steel)
  for j in range(3):
   z=.042+.279*j
   box(3.025,-.516,z,.591,.392,.259,signal)
   for k in range(7):box(2.802+k*.074,-.713,z+.048,.017,.012,.188,ink)
   box(3.025,-.516,z+.246,.615,.413,.038,90 if j==2 else 4)
 obj=done(f'{num} 栋 · 架空层 {label}',(x,front,floor),ang)
 lamp=bpy.data.lights.new(f'{num} 栋 · 店内照明','AREA')
 lamp.shape='RECTANGLE';lamp.size=5.5;lamp.size_y=1.09;lamp.energy=148
 lamp.color=(1.,.781,.525) if num==4 else (1.,.958,.824)
 light=bpy.data.objects.new(lamp.name,lamp);col.objects.link(light)
 light.parent=obj;light.location=(0.,1.51,2.794)
 if label=='美宜佳':
  lamp=lamp.copy();lamp.energy=106;lamp.size_y=.34;lamp.color=(1.,.769,.517)
  light=bpy.data.objects.new('美宜佳 · 门檐照明',lamp);col.objects.link(light)
  light.parent=obj;light.location=(0.,-.941,2.289)
 obj['资料']='2023 年食品抽检中 2 号楼南面自西向东第五及第六门面，店名待复核' if num==2 else '北面架空层，第二间瑞幸来自地图门牌。另一个茶饮铺仅按品类和柱跨示意。'
 return obj
group('33c · 生活区 | 架空层服务店面')
# 原来额外添加的阳台分隔板一直落到地面，截断了 2 栋第五、六间之间的门。保留两侧承重柱。
post=sc.objects['2 栋 · 外廊阳台与设备']
bottom=[v for v in post.data.vertices if 314.55<(post.matrix_world@v.co).x<314.99 and v.co.z<.1]
assert len(bottom)==4,len(bottom)
for v in bottom:v.co.z=22.1/6
post.data.update()
ground_bay(2,295.5+23*5/6-.23,25.94,0,'便 利 店',90).scale.x=.914
ground_bay(4,392+23/6+.23,-6.94,pi,'鲜  茶',90).scale.x=.914
ground_bay(4,392+23/2,-6.94,pi,'瑞幸咖啡   luckin coffee',signal)
for i,edge in [(2,13.),(4,-.5)]:
 ob=sc.objects[str(i)+' 号公寓 · 室外地台']
 for point in ob.data.vertices:
  x,y,z=ob.matrix_world@point.co
  if abs(y-edge)<.08 and z>14.92:point.co.z-=.34
 ob.data.update()
for x1,x2,y1,y2 in [(310.48,318.63,11.44,25.24),(391.82,407.472,-6.29,1.77)]:
 rect(x1,y1,x2,y2,14.365,.278,35)
 for i in np.arange(x1+.45,x2,.697):box(i,(y1+y2)*.5,14.643,.009,y2-y1,.006,47)
 for y in np.arange(y1+.32,y2,.67):box((x1+x2)*.5,y,14.643,x2-x1,.009,.006,47)
done('2、4 栋 · 沿街铺地')
# 从老工程复用店内实物。连续排水井、隔离桩留在隐藏的旧集合，按新街沿重做。
for zone in sc.collection.children:
 if zone.name.startswith('21 · '):
  zone.hide_render=True;zone.hide_viewport=True
group('33d · 生活区 | 五栋下坡收口')
rect(137.198,93.774,165.404,94.276,12.85,3.446,51)
rect(137.185,93.697,165.394,94.325,16.298,.154,47)
for x in np.arange(137.35,165.39,3.48):
 box(x,93.723,13.066,.076,.127,3.243,47)
for x in (140.661,149.211,159.72):
 cyl(x,93.645,13.284,.067,3.05,steel,10)
 for z in (13.64,15.9):cyl(x,93.645,z,.089,.053,9,10)
done('五栋 · 台阶东侧挡墙及落水管')
cut(sc.objects['五栋 · 连通入口、下坡步道和室外台阶'],lambda x,y,z:132<x<146.1 and 76<y<83)
prism([(169.124,89.34),(172.34,89.34),(172.34,93.82),(169.124,93.82)],12.985,.32,35)
for j in range(4,8):
 x,y,z=vs[j]
 if x>172:vs[j]=(x,y,13.173)
done('五栋 · 挡墙转角人行道坡口')
# 主层保留真实开间。抬高原来封住北立面底层的实心楼芯，留出 4.6 米进深及两端支承。
def remove_parts(ob,inside):
 # 原有墙板、窗框和落水管各自是封闭构件。只删选区内的顶点会留下半个窗框。
 bm=bmesh.new()
 bm.from_mesh(ob.data)
 m=ob.matrix_world
 selected={v for v in bm.verts if inside(*(m@v.co))}
 todo=list(selected)
 while todo:
  v=todo.pop()
  for e in v.link_edges:
   w=e.other_vert(v)
   if w not in selected:selected.add(w);todo.append(w)
 assert selected and max((m@v.co).z for v in selected)<18.6,ob.name
 bmesh.ops.delete(bm,geom=list(selected),context='VERTS')
 bm.to_mesh(ob.data);bm.free();ob.data.update()
def arcade(num,x,y,z):
 ob=sc.objects[f'{num} 号学生公寓 · 错列双翼']
 m=ob.matrix_world
 slab=[]
 for v in ob.data.vertices:
  a,b,h=m@v.co
  if abs(h-z)<.005 and abs(abs(a-x-16)-15.69)<.003 and abs(abs(b-y+8.55)-8.24)<.003:slab.append(v)
 assert len(slab)==4,(num,len(slab))
 for v in slab:v.co.z+=3.16
 ob.data.update()
 remove_parts(ob,lambda a,b,h:x-.08<a<x+32.08 and y-.38<b and h<z+3.095)
 if num==1:
  remove_parts(sc.objects['1 栋 · 外廊阳台与设备.003'],lambda a,b,h:h<z+3.14)
  remove_parts(sc.objects['1 栋 · 外廊阳台与设备.001'],lambda a,b,h:h<z+3.14)
  remove_parts(ob,lambda a,b,h:186.9<a<210 and 73.16<b<74.97 and h<z+3.18)
 rect(x,y-4.84,x+32,y-4.62,z,3.23,50)
 rect(x,y-4.71,x+32,y+.6,z-.014,.05,19)
 rect(x,y-4.81,x+32,y+.83,z+3.093,.202,39)
 for j in range(5):
  u=x+.202+7.899*j
  box(u,y-.034,z,.402,.66,3.211,50)
  box(u,y-.028,z,.432,.71,.226,47)
  if j in (0,4):box(u,y-2.33,z,.39,4.59,3.245,50)
 # 保留首层的结构梁和内侧门廊。
 rect(x-.02,y-.22,x+32.02,y+.58,z+3.04,.233,50)
 rect(x,y+.58,x+32,y+.62,z+3.045,.048,steel)
 done(f'{num} 栋 · 首层通廊与结构柱')
# 实际楼号以公示图为准。地图上夸父炸串、跑得快驿站落在第一排中段，门宽和进深按柱网估算。
group('33e · 一栋早餐街 | 一栋楼下')
arcade(1,210,78.05,13.21)
arcade(4,415,-.95,14.61)
def relocate(objects,origin,at,note):
 # 原始几何用世界坐标摆放，连同子招牌与四盏灯统一转向，原工程不动。
 change=Matrix.Translation(at)@Matrix.Rotation(pi,4,'Z')@Matrix.Translation(-Vector(origin))
 for ob in objects:
  src,=ob.users_collection
  assert src.name.startswith('21 · ') and not ob.parent,ob.name
  col.objects.link(ob);src.objects.unlink(ob)
  ob.matrix_world=change@ob.matrix_world
  ob['定位依据']=note
chicken=next(c for c in sc.collection.children if c.name.startswith('21 · ') and '临榆' in c.name)
assert len(chicken.objects)==13
relocate(list(chicken.objects),(161.537,91.48,13.316),(191.248,77.372,13.248),'炸鸡腿由用户确认。沿用旧版临榆门头，品牌与左右次序未经实拍。')
for label,x,y in [('生活街 · 手工包子铺',198.087,77.372),('五栋沿街 · 可多便利店与开门通道',205.412,77.372),('生活街 · 热干面',214.04,77.811)]:
 ob=sc.objects[label]
 relocate([ob],ob.location.copy(),(x,y,13.248),'一栋临街，沿用可多与早点类型。具体开间及相邻关系为估排。')
 if '可多' in label:ob.name='一栋沿街 · 可多便利店与开门通道'
# 西段在退进的外廊下，门头和墙体之间接连续压顶；不遮挡公寓西门。
rect(187.21,73.02,209.96,77.712,16.315,.177,39)
rect(187.19,77.65,209.98,77.785,16.396,.145,47)
for i,x in enumerate([187.32,195.118,201.046,209.838]):
 box(x,77.33,13.232,.145,.25,3.094,9)
 if i<3:
  for q in (-1,1):box(x+.067*q,77.49,13.348,.028,.067,.447,47)
for x in [210.77,217.41]:
 box(x,75.95,13.25,.58,4.04,3.081,50)
done('一栋 · 底商压顶与分隔柱')
leaf,ochre=85,89
def stall():
 # 炸串的分格盘、串签、滑窗、明档灯带与收银位。
 shell(7.35,4.19)
 box(0,-.233,2.351,7.314,.232,.604,88)
 letters('夸父炸串',-.574,-.358,2.645,3.94,.477,86)
 letters('现炸现卖',2.516,-.36,2.643,1.45,.229,86)
 box(-.59,.27,.013,5.89,.862,.927,88)
 box(-.59,.26,.937,5.99,.932,.061,8)
 for z in (.113,.743):box(-.59,-.166,z,5.835,.026,.046,86)
 letters('自选炸串     ·     现炸现取',-.61,-.179,.459,4.66,.249,86)
 for x in (-3.48,-1.474,.539,2.31):
  box(x,-.105,.98,.048,.072,1.305,8)
 for z in (1.426,1.937):box(-.582,-.099,z,5.888,.045,.042,9)
 box(-.586,-.121,1,5.866,.024,.423,56)
 box(-.586,-.112,1.958,5.866,.031,.308,56)
 box(2.95,0,.011,1.096,.06,2.308,56)
 cyl(2.62,-.104,.827,.017,.643,8,10)
 for i in range(8):
  u=-3.123+.554*i
  box(u,.293,1,.52,.611,.077,10)
  box(u,.292,1.075,.475,.562,.011,ink)
  for k in range(5):
   v=u+(k-2)*.085
   bar((v,.642,1.092),(v,-.017,1.188),.008,44,6)
   for j in range(4):
    ball(v,.525-.112*j,1.12+.016*j,.04,.051,.033,(82,84,89,83,85)[i%5],n=8)
 box(1.84,.177,1,.58,.302,.417,9)
 box(1.84,.014,1.062,.515,.013,.301,15)
 for i,t in enumerate(('自选荤串','时蔬小食','炸鸡小串')):
  u=(i-1)*2.22
  box(u,2.814,1.674,2.17,.158,.79,86)
  letters(t,u,2.714,2.115,1.86,.276,88)
 done('一栋 · 夸父炸串明档与取餐柜',(221.996,77.814,13.248),pi)
stall()
# 正面朝北，驿站及快递柜嵌进架空层。
def pickup(label,x,y,z,panel):
 shell(7.29,4.185)
 box(0,-.238,2.338,7.26,.25,.617,panel)
 letters(label,0,-.376,2.654,5.757,.442,42)
 for side in (-1,1):
  box(2.148*side,.044,.04,2.48,.036,2.2,56)
  for u in (.851,2.15,3.438):box(side*u,.008,0,.078,.091,2.36,9)
  box(2.15*side,.007,1.17,2.53,.066,.108,panel)
  box(2.15*side,1.18,.025,2.42,.795,.948,45)
  box(2.15*side,1.18,.972,2.491,.844,.057,39)
  box(1.47*side,1.205,1.03,.406,.081,.374,9)
  box(1.47*side,1.16,1.097,.338,.01,.243,15)
 for i in range(3):
  u=2.257*(i-1)
  for v in (-1.,1.):box(u+v*1.099,3.31,0,.065,.733,2.663,9)
  for j in range(4):
   h=.183+j*.595
   box(u,3.28,h,2.169,.784,.067,10)
   for k in range(5):
    a=u+.418*(k-2);b=.23+.077*((k+i+2*j)%4)
    box(a,3.266,h+.067,.387,.608,b,44 if (j+k)%4 else 39)
    box(a,2.957,h+.089,.038,.012,b-.03,87)
    box(a-.088,2.951,h+.161,.101,.012,.07,38)
 done(f'{label} · 入取件通道与包裹架',(x,y,z),pi)
def parcel_lockers(x,y,z):
 for j in range(15):
  u=(j-7)*.424
  box(u,0,0,.421,.681,2.078,9)
  if j==7:
   box(u,.354,0,.42,.153,2.037,85)
   box(u,.437,1.13,.328,.06,.485,ink)
   box(u,.478,1.2,.284,.02,.349,15)
   continue
  for k in range(7):
   h=.069+k*.281
   box(u,.353,h,.406,.079,.266,38 if k<6 else 85)
   box(u+.139,.396,h+.126,.047,.012,.027,9)
 box(0,.043,2.08,6.434,.87,.344,86)
 letters('快 递 自 提 柜',0,.494,2.246,3.292,.198,42,pi)
 done('校园快递 · 智能柜',(x,y,z))
pickup('跑得快驿站',237.88,77.8,13.248,signal)
pickup('菜鸟驿站',434.93,-1.16,14.648,signal)
parcel_lockers(427.04,-1.814,14.649)
# 高德地址及评价都指向四栋菜鸟旁。平台间店址不一致，只表现咖啡业态。
ground_bay(4,442.84,-1.448,pi,'现磨咖啡   COFFEE',72)['资料']='参考 4 栋北侧菜鸟驿站旁的咖啡店记录。具体铺位、在营品牌未核实。'
# 其余柱跨为内退的入口，取件处外侧留通道。
for x,y,z in [(229.92,78.05,13.21),(419.11,-.95,14.61),(427.04,-.95,14.61)]:
 for j in (-1,1):
  box(x+3.675*j,y-2.18,z,.119,4.53,3.098,50)
  box(x+2.58*j,y-1.459,z+2.963,1.833,.133,.076,41)
 for k in range(6):
  u=x+(k-2.5)*1.184
  box(u,y-4.411,z+.074,1.126,.1,2.711,55)
  box(u-.59,y-4.334,z,.059,.073,2.862,9)
  if abs(u-x)<1:cyl(u-.412*math.copysign(1,u-x),y-4.146,z+.89,.026,.676,10)
 box(x,y-4.322,z+2.767,7.28,.143,.095,9)
done('一、四栋 · 架空层内退门廊')
group('33f · 一栋早餐街 | 路口对面')
across=[sc.objects['生活街 · '+n] for n in ('早餐铺','煎饼豆浆','侧面灯箱.001','侧面灯箱.002')]
relocate(across,(139.246,79.91,13.294),(194.856,97.49,13.265),'根据从五栋往一、七栋方向两边均有店铺的描述，七栋侧两间为示意。')
rect(188.956,97.164,200.739,101.976,16.346,.199,39)
rect(188.95,97.08,200.744,97.21,16.431,.157,47)
for x in (189.065,194.85,200.673):box(x,97.567,13.254,.113,.151,3.112,9)
done('七栋 · 靠路口门面与檐口')
sc['早餐街']='一栋早餐街。由五栋下坡，右为一栋、左为七栋。店排位置按反馈和参考图估设，非逐户实测。'
sc['生活区依据']='公示总图、2024-04 卫星图与百度地图地球图层。4 栋北面第二间瑞幸按公开地址，菜鸟、夸父炸串等参考地图点位。'
sc['修订说明']='一栋早餐街、五栋下坡路、宿舍底商和内院。路口两侧均有铺面，可多便利店、早餐与炸鸡腿由用户确认。临榆门头沿用原版，店序、宽度和品牌细节为估拟。'
sc['机位']='时间线跟随 16 段横屏动态机位。早期固定机位作为历史参考。'
bpy.data.collections.remove(chicken)
# 店门前连续通行带接入斑马线。沿用原来的路面网格和电动车，树木移回庭院。
group('33g · 宿舍区 | 街沿与内院')
trees=sc.objects['道路行树与中轴花园']
def replant():
 me=trees.data
 moved=0
 for v in me.vertices:
  if not me.attributes['植点'].data[v.index].value:continue
  x,y,z=trees.matrix_world@v.co
  if 80.9<y<81.1 and 188<x<221:
   x,y,z=[(219.93,46.81,13.42),(226.17,46.62,13.42),(231.24,46.87,13.42),(245.42,46.66,13.42),(253.1,46.79,13.42)][round((x-189)/7.9)]
  elif 91.4<y<91.6 and 189<x<200:
   x,y,z=(184.57,96.38,13.037) if x<195 else (242.87,151.85,surface(242.87,151.85))
  elif 80.9<y<81.1 and 226<x<241:
   x=225.90 if x<231 else 233.65
   z=13.177
  else:continue
  v.co=trees.matrix_world.inverted()@Vector((x,y,z));moved+=1
 assert moved==9,moved
 me.update()
 hedge=sc.objects['生活区与文体 · 行树、石楠和花池']
 cut(hedge,lambda x,y,z:(188<x<200.8 and 92<y<93.15) or (227<x<242.44 and 78.2<y<79.52))
 hedge['实例数']=len(hedge.data.vertices)
 # 车架与停车点一起退至铺前，保留七栋门前的完整通道。
 for name in ('公寓 · 路边停放的电动车','7 栋 · 入口花池、路桩和停车架'):
  obj=sc.objects[name]
  for p in obj.data.vertices:
   x,y,z=obj.matrix_world@p.co
   if 195.34<x<200.012 and 94.09<y<97.2:
    p.co.x-=5.36;p.co.y-=2.76
    if '电动车' in name:p.co.z+=.247+.007-(.26 if x<198.5 else .24)
  obj.data.update()
 # 七栋灯杆从两间店的橱窗前退到拼缝处，整根连同两侧灯臂移动。
 for p in me.vertices:
  x,y,z=trees.matrix_world@p.co
  if 195.31<x<198.69 and 93.79<y<94.21 and not me.attributes['植被代理'].data[p.index].value:
   p.co.x-=2.12
 me.update()
replant()
# 人行台与过街处高差小于一阶。树池留在路段两端。
edge=sc.objects['1 号公寓 · 室外地台']
for p in edge.data.vertices:
 x,y,z=edge.matrix_world@p.co
 if abs(y-78.5)<.08 and z>13.28:p.co.z-=.107
edge.data.update()
def shopwalk(xa,xb,ya,yb,z):
 rect(xa,ya,xb,yb,z-.34,.34,35)
 for x in np.arange(xa+.735,xb,.736):box(x,(ya+yb)/2,z,.009,yb-ya,.004,47)
 for y in np.arange(ya+.73,yb,.731):box((xa+xb)/2,y,z,xb-xa,.009,.004,47)
 for y in (ya+.102,yb-.104):
  box((xa+xb)/2,y,z,xb-xa,.135,.006,47)
shopwalk(188.2,242.04,78.48,82.31,13.236)
shopwalk(187.04,203.18,91.448,97.61,13.247)
shopwalk(407.468,447.20,-.44,3.144,14.642)
for x1,x2,y1,y2,h in [(188.21,193.88,82.307,83.778,13.238),(185.38,193.88,91.452,89.69,13.249)]:
 k=len(vs)
 prism([(x1,y1),(x2,y1),(x2,y2-.015*(x2-185.7)),(x1,y2-.015*(x1-185.7))],12.97,h-12.97,35)
 for i in range(k+4,k+8):
  x,y,z=vs[i]
  if abs(y-y1)>.01:vs[i]=(x,y,13.253)
prism([(185.38,91.45),(187.045,91.45),(187.045,97.61),(185.38,95.78)],12.94,.307,35)
rect(187.21,77.386,209.964,78.489,12.942,.299,19)
rect(188.945,97.52,200.75,99.61,12.923,.327,19)
rect(415.02,-.99,446.98,-.415,14.502,.138,19)
rect(407.45,-6.276,414.96,-.382,14.367,.277,35)
for u in [192.62,197.44,202.14,208.63,216.39,223.42,233.435]:
 bollard(u,82.164,13.24)
for x in (187.85,190.01,195.97,201.18):bollard(x,91.757,13.254)
for x,y,z in [(184.85,91.19,13.17),(203.43,91.7,13.26),(225.9,81.,13.248),(233.65,81.,13.248),(420.5,2.74,14.65),(446.7,2.74,14.65),(165.65,91.18,13.3)]:
 add_lamp(x+(1.72 if y==81. else .0),y,z,5.16,pi/2 if 77<y<86 else -pi/2)
for x in (225.9,233.65):
 for side in (-1,1):
  box(x+.503*side,81,13.238,.096,1.106,.112,47)
  box(x,81+.502*side,13.238,.939,.098,.112,47)
 box(x,81,13.237,.96,.962,.021,57)
for j in range(3):
 x=190.544+j*1.388
 box(x,92.9,13.252,.045,2.46,.009,1)
for j in range(6):
 x=416.15+1.034*j
 box(x,1.43,14.65,.042,1.89,.008,1)
 if j in (1,2,4):scooter(x-.51,1.445,14.656,.16*(j-2),[9,38,81,5,80][j],j)
done('两侧人行道、树池、停放区与路灯')
# 内院可见的长条树列与中间红砖步道，利用原有花池和东侧连廊。
new_plants.clear()
for n,x,y,z in [(1,187,73,13.21),(2,292,72,14.61),(3,417,72,14.61),(4,392,-6,14.61)]:
 end=x+(57.6 if n==2 else 71.27)
 rect(x+22.71,y-20.53,end,y-17.37,z,.035,34)
 for u in ([39] if n==2 else [39,61]):
  X=x+u;Y=y-26.2
  rect(X-6.21,Y-4.642,X+6.21,Y+4.642,z+.252,.029,57)
  if n!=1:
   for dx in (-4.67,0,4.67):plant(X+dx,Y,z+.228,2,5.69+.38*cos(n*dx))
  for side in (-1,1):
   hedge_line((X-5.61,Y+3.912*side,z+.304),(X+5.61,Y+3.912*side,z+.304),.74,.67)
  for i in (-5.81,5.81):
   cyl(X+i,Y+3.63,z+.286,.116,.683,9,10);cyl(X+i,Y+3.63,z+.966,.125,.139,41,12)
 for u in (27.6,46.3):add_lamp(x+u,y-18.727,z+.03,3.94,pi)
done('一至四栋 · 连廊内侧树径和庭院灯')
for n,x,y,z in [(1,187,73,13.21),(2,292,72,14.61),(3,417,72,14.61),(4,392,-6,14.61)]:
 for d in (35,43):bench(x+d,y-19.59,z+.036)
for j in range(4):
 x=120+12.2*j
 rect(x-5.341,120.099,x+5.344,127.9,16.358,.243,57)
 border(x,124,10.76,7.85,16.38,.245,.168,47)
 for dx in (-2.864,2.864):plant(x+dx,124.23,16.52,2,5.14+.82*sin(j+dx))
 hedge_line((x-4.878,120.841,16.61),(x+4.878,120.841,16.61),.796,.53)
rect(110.22,128.19,169.43,131.39,16.301,.056,34)
rect(110.22,117.05,169.43,119.91,16.301,.056,34)
for x in (114.,126.11,138.31,150.51,162.71):
 add_lamp(x,129.37,16.354,4.313,-pi/2)
for y in (117.41,128.48):
 for x in np.arange(114,169,.846):box(x,y+.977,16.357,.009,2.43,.005,47)
done('五栋 · 双排之间的种植池与步道')
for x in (119,132.8,146.2,158.6):bench(x,128.77,16.367)
plant_mesh()
col.objects[-1].name='宿舍内院 · 树列与围合绿篱'
# 校方开工照中七栋是红褐色竖井和细密的两排小窗。八栋按 2025 年公示立面，不把效果图当竣工实测。
group('33h · 七、八栋 | 楼梯间、窗间墙与门廊')
buff=material('公寓 · 暖砂色面砖',(.495,.336,.217),.02,.799)
ivory=material('公寓 · 灰白色框带',(.686,.623,.524),.02,.726)
claret=material('公寓 · 陶红色砖墙',(.252,.055,.038),.015,.763)
for x in (218.2,262.64):
 box(x,101.041,13.21,6.32,.504,30.63,53)
 box(x,100.76,43.725,6.39,.678,.106,47)
 for j in range(8):
  for k in range(2):
   z=14.014+3.619*j+k*1.32
   for i in (-1,0,1):
    u=x+1.584*i
    box(u,100.761,z,.632,.097,.659,9)
    box(u,100.701,z+.042,.544,.039,.565,55)
    box(u,100.673,z-.028,.706,.229,.069,47)
    if (j*3+i+k)%5==1:
     first=len(vs)
     box(u,100.651,z+.078,.545,.031,.531,glass)
     for t in range(first,first+4):
      a,b,h=vs[t];vs[t]=(a,b-.164,h+.026)
     box(u,100.488,z+.09,.554,.032,.039,10)
done('七栋 · 双红砖竖井与错开的悬窗')
# 铺在原来阳台边缘的压梁和分隔墙。仅处理有阳台的跨，不封楼门。
for j in [0,1,2,*range(9,18),20,25]:
 x=189+(j+.5)*102/26
 for k in range(1,8):
  z=13.2+28.95*k/8
  box(x,101.073,z-.205,3.932,.275,.438,buff)
 if 9<=j<18:
  box(x-1.842,101.151,13.2,.34,.322,29.095,buff)
  box(x-1.395,101.158,13.398,.615,.257,28.75,51)
  for k in range(8):
   z=14.83+28.95*k/8
   box(x-1.39,101.018,z,.395,.078,.904,39)
   box(x-1.39,100.971,z+.045,.313,.025,.812,glass)
done('七栋 · 阳台压梁与窗间窄窗')
for n,x,y,z in [(7,207.3,99.15,13.2),(8,323.,101.1,14.6)]:
 # 门牌、门禁和门扇沿用原物，红色外框跨两层。
 sc.objects[f'{n} 栋 · 门牌'].location.y-=.241
 for sign in (-1,1):
  box(x+6.208*sign,y+.996,z,.794,2.039,7.606,51)
  box(x+6.208*sign,y+.946,z,.851,2.178,.242,47)
 for j in range(5):
  box(x-5.62+j*1.218,y+.832,z+.028,.231,1.024,7.282,51)
 for j in range(6):box(x-.36+1.178*j,y+1.339,z+3.812,.067,.308,3.454,9)
 box(x+2.614,y+1.293,z+5.733,5.944,.245,.061,9)
 box(x,y+.345,z+7.167,13.364,.908,.622,51)
 box(x,y+.335,z+7.749,13.429,.981,.065,steel)
 done(f'{n} 栋 · 双层红砖门框和玻璃门厅')
# 8 栋西端为实墙，南立面浅框横竖相接，东端有红色收边。
rect(310.154,103.929,310.659,122.568,14.6,7.281,51)
rect(310.143,103.902,310.672,122.594,21.879,23.465,ivory)
rect(310.127,103.903,310.686,122.602,45.281,.067,47)
for j in range(17):
 x=310.6+4.1*j
 low=21.904 if 1<=j<=4 else 14.6
 m=ivory if j<15 else 51
 box(x,103.363,low,.409,.918,45.28-low,m)
 if j==16:continue
 # 柱旁的陶红板与窄窗，公共入口以上才有寝室开间。
 base=2 if j<=4 else 0
 side=x+(.719 if j%2==0 else 3.381)
 box(side,103.412,14.774+3.619*base,1.026,.84,28.856-3.619*base,51)
 for k in range(base,8):
  z=16.089+3.619*k
  box(side,102.977,z,.491,.107,1.092,9)
  box(side,102.911,z+.043,.421,.032,.995,55)
  box(side,102.893,z+.512,.424,.026,.033,10)
for j in range(1,9):
 z=14.6+28.95*j/8
 left=329.73 if j==1 else 310.40
 rect(left,102.849,368.13,103.36,z-.198,.426,51 if j<=2 else ivory)
 rect(368.13,102.838,376.409,103.41,z-.157,.41,51)
 rect(376.109,103.78,376.504,143.587,z-.211,.442,51 if j<=2 else ivory)
for j in range(11):
 box(376.244,103.95+3.945*j,14.607,.51,.354,30.65,ivory)
rect(310.34,102.863,368.125,103.987,43.756,1.576,ivory)
rect(368.125,102.861,376.482,104.012,43.787,1.549,51)
rect(376.08,104.013,376.52,143.567,43.75,1.59,ivory)
rect(310.28,102.818,376.515,104.021,45.277,.073,47)
done('八栋 · 浅色格梁、山墙与东端红砖收边')
group('33i · 宿舍区 | 早点摊与取件区细部')
# 敞开明档内的工作灯和取餐口，避免玻璃在反射时变成白屏。
for x,y,z,d,p in [(198.12,75.857,15.946,1,227),(205.44,75.073,15.922,1,361),(214.323,76.342,15.935,1,194),(222,76.328,15.955,1,207),(237.86,75.697,15.94,1,294),(191.76,98.958,15.977,-1,214),(197.646,99.027,15.999,-1,229),(434.9,-3.318,17.292,1,304)]:
 lamp=bpy.data.lights.new('生活街 · 檐下工作灯','AREA')
 lamp.shape='RECTANGLE';lamp.size=3.72;lamp.size_y=.47;lamp.energy=p
 lamp.color=(1.,.741,.513) if p<250 else (1.,.957,.868)
 ob=bpy.data.objects.new(lamp.name,lamp);col.objects.link(ob)
 ob.location=(x,y,z);ob.rotation_euler.x=d*.37;ob.visible_glossy=False
# 招牌下方的折叠菜单牌留在柱线旁，地面保留通行宽度。
for x,y,z,a,lines in [(195.031,78.874,13.24,pi-.244,('早 点','鲜肉包','热豆浆')),(217.72,79.283,13.24,pi+.174,('面 食','热干面','牛肉面')),(194.915,96.04,13.249,.228,('早餐铺','煎 饼','豆 浆'))]:
 for t in (-1,1):
  for u in (-1,1):bar((t*.299,u*.234,.008),(t*.299,u*.011,1.109),.029,44,8)
  bar((-.321,t*.173,.32),(.321,t*.173,.32),.026,44)
 box(0,-.097,.242,.603,.051,.841,teal)
 for h in (.209,1.065):box(0,-.118,h,.652,.066,.062,44)
 for t in (-1,1):box(.295*t,-.117,.258,.044,.063,.809,44)
 for j,label in enumerate(lines):letters(label,0,-.133,.913-j*.231,.457,.138 if j else .172,cream if j else 88)
 box(0,-.133,.788,.426,.008,.015,44)
 done('早餐街 · 手写菜单架',(x,y,z),a)
for x,y,z in [(197.069,77.121,14.235),(212.558,77.461,14.235),(199.14,97.831,14.251),(221.49,77.311,14.248)]:
 for t in (-.118,.118):
  box(x+t,y,z,.216,.153,.284,44)
  box(x+t,y,z+.269,.225,.163,.018,45)
  for d in (-1,1):
   tube([(x+t-.057,y+d*.047,z+.284,.006),(x+t-.041,y+d*.043,z+.358,.006),(x+t+.04,y+d*.043,z+.358,.006),(x+t+.057,y+d*.047,z+.284,.006)],45,6)
   box(x+t,y+.077*d,z+.096,.087,.005,.103,cream)
done('早餐街 · 打包袋与封条')
new_plants.clear()
for x,y,z in [(187.83,77.93,13.244),(200.94,78.243,13.247),(210.36,79.21,13.239),(225.62,78.993,13.237),(189.37,96.66,13.247),(200.511,96.657,13.247)]:
 bar((x,y,z),(x,y,z+.449),.193,45,16,.278)
 cyl(x,y,z+.423,.293,.043,44,16)
 cyl(x,y,z+.459,.264,.014,57,16)
 plant(x,y,z+.811,11,.409,.462)
scooter(209.782,80.948,13.246,.522,9,2)
scooter(210.941,80.991,13.245,.288,38,1)
scooter(201.944,93.74,13.254,-.284,signal,2)
done('一七路口 · 停车及盆栽')
plant_mesh()
col.objects[-1].name='早餐街 · 店铺边绿植'
# 沿街外廊的水平杆回折到端墙，连接原有的窗台栏板。
for n,x,y,z,h in [(1,187,73,13.21,22.1),(2,292,72,14.61,22.1),(3,417,72,14.61,22.1),(4,392,-6,14.61,22.9)]:
 for a,w,b in [(0,23,y+.05),(23,32,y+5.05),(55,25,y+.05)]:
  for j in range(1,6):
   floor=z+j*h/6
   box(x+a+w*.5,b+.967,floor-.031,w,.329,.171,47)
   for u in (x+a+.046,x+a+w-.046):
    box(u,b+.564,floor+.105,.091,1.102,.573,50)
    for t in (.772,1.145):box(u,b+.564,floor+t,.068,1.11,.064,10)
    for t in (.486,1.091):box(u,b+t,floor+.658,.069,.07,.547,10)
   for i in range(round(w/3.87)+1):
    box(x+a+.068+(w-.136)*i/round(w/3.87),b+.979,floor+.642,.053,.29,.132,9)
 done(f'{n} 栋 · 临街廊板与栏杆收口')
# 精细植点已重排，旧的简模树只在视口里存在。宿舍区域默认使用渲染时的植点。
for ob in (trees,sc.objects['生活区与文体 · 行树、石楠和花池'],sc.objects['宿舍内院 · 树列与围合绿篱'],sc.objects['早餐街 · 店铺边绿植']):
 mod=ob.modifiers[-1]
 mod[mod.node_group.interface.items_tree['视口显示精细枝叶'].identifier]=True
 ob.update_tag()
# 保留原编号的查看相机。45、46、50–53 一并跟随一栋的店面，不再朝向原先的挡墙。
for n,loc,aim,lens in [
 (45,(198.42,89.54,15.06),(198.58,77.43,15.48),17.4),
 (46,(194.86,86.06,15.28),(194.85,97.19,15.19),25),
 (50,(191.25,84.4,14.94),(191.25,77.39,14.94),23),
 (51,(186.58,85.46,15.16),(199.74,77.9,15.31),21),
 (52,(191.666,79.707,14.723),(191.47,77.223,14.631),23),
 (53,(181.859,79.823,15.262),(187.215,76.55,15.204),34)]:
 ob,=[o for o in sc.objects if o.type=='CAMERA' and o.name.startswith(str(n)+' ')]
 ob.location=loc;ob.data.lens=lens
 ob.rotation_euler=(Vector(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
group('33j · 宿舍区 | 后塘与坡边泊位')
# 百度地球影像的轮廓落在西北尖、东南宽的池面。位置用周围屋面估算，岸高与树列属示意。
def pond():
 info=json.loads((here/'ref/dorm/后塘与宿舍定位.json').read_text('utf8'))
 assert info['内部残差中位数米']<3
 pts=smooth([tuple(p) for p in info['后塘模型参考米']],3,True)
 old=sc.objects['宿舍后塘']
 assert old.data.materials[1]==clays[37]
 prism(pts,14.33,.166,37)
 board=[]
 for j,(x,y) in enumerate(pts):
  nxt=pts[(j+1)%len(pts)]
  normal=Vector((pts[j-1][1]-nxt[1],nxt[0]-pts[j-1][0])).normalized()
  def rim(d,z):
   u=x+normal.x*d;v=y+normal.y*d
   return (u,v,z if z else surface(u,v)-.043)
  board.append([rim(-.39,14.441),rim(.185,14.52),rim(.627,14.607),rim(1.78,14.582),rim(4.15,None)])
 for i,row in enumerate(board):
  pre=board[i-1]
  for j,mat in enumerate((57,57,58,58)):quad(pre[j],row[j],row[j+1],pre[j+1],mat)
  if i%3!=1:
   x,y,_=row[1]
   ball(x,y,14.508,.162+.093*sin(i),.211+.063*cos(i),.106+.023*sin(i*4),47 if i%5 else 57,(0,.21*sin(i),i*.383),8)
 mesh=done('新塘面')
 prior=old.data;old.data=mesh.data
 old.location=mesh.location.copy()
 assert 254<old.location.x<264 and 175<old.location.y<185,old.location
 bpy.data.objects.remove(mesh,do_unlink=True)
 bpy.data.meshes.remove(prior)
 old['来源']='百度地球目视 12 点，参见后塘与宿舍定位.json。岸宽和水位估算。'
 # 后路的转弯点及长直段北移约六米，接回原有 8 栋内侧车道。横断面和高差随地形。
 rd=sc.objects['路网 · 环路与登山步道']
 m=rd.matrix_world;back=m.inverted()
 heights={}
 for v in rd.data.vertices:
  x,y,z=m@v.co
  if not (218<x<310 and 123<y<158):continue
  if (x,y) not in heights:
   d=6.21*smoothstep((x-218)/22)*smoothstep((310-x)/19)*smoothstep((y-123)/8)*smoothstep((158-y)/16)
   heights[x,y]=(d,surface(x,y+d)-surface(x,y))
  d,dz=heights[x,y]
  v.co=back@Vector((x,y+d,z+dz))
 rd.data.update()
 bpy.context.view_layer.update()
 new_plants.clear()
 for i,(x,y) in enumerate([(233,172),(235,165.7),(237,160),(246,150.4),(254,149.3),(261,149.8),(270,149.3),(281.4,149.47),(289,150),(296,156),(299,165),(297,176),(290,183),(281,188),(273,192),(265,196.7),(256,201.3),(247,204.8),(238,209.3)]):
  z=surface(x,y)
  assert z is not None
  plant(x,y,z-.026,2 if i%4 else 1,3.81+.603*cos(i*1.61)+min(2.13,i*.098))
  for j in (-1,1):plant(x+j*1.51,y+j*.46,surface(x+j*1.51,y+j*.46)+.446,7 if i%4 else 8,.741,.561)
 for i in (6,13,23,31,43,53,59,63,67,71,76,79,87,90):
  x,y,z=board[i][2]
  for j in range(3):plant(x+.358*cos(j*2),y+.39*sin(j*2),z+.237,7,.432,.319)
 plant_mesh();col.objects[-1].name='后塘 · 岸草及路旁小乔木'
pond()
# 五栋下坡一侧的短排泊位，车与轮挡共同贴合坡度。给原有树列和坡顶留出退距。
def parking5():
 global parked
 colors={0:0,2:1,3:0,7:3,8:2,11:0}
 def h(x):return 13.247+3.10*(1-smoothstep((x-86)/48))
 def fit(start):
  for j in range(start,len(vs)):
   u,v,b=vs[j];vs[j]=(u,v,b+h(u))
 for j in range(13):
  a=116.48+2.645*j;b=a+2.645;x=(a+b)/2
  k=len(vs)
  rect(a,77.57,b,83.246,-.61,.61,59)
  rect(a,76.17,b,77.552,-.75,.863,35)
  box(a,80.288,.001,.082,5.42,.005,1)
  box(x,77.557,-.119,2.644,.174,.249,47)
  for side in (-1,1):
   box(x+.708*side,78.404,.001,.581,.154,.117,5)
   box(x+.708*side,78.404,.117,.354,.158,.011,2)
  fit(k)
  if j in colors:
   k=len(vs);car(x,80.145,-.003,pi if j in (3,8) else .0,paint[colors[j]],j%2)
   # 车辆使用刚性俯仰，避免直接把车身按地形弯曲。
   a=atan2(h(x+.753)-h(x-.753),1.506)
   for i in range(k,len(vs)):
    u,v,b=vs[i];vs[i]=(x+(u-x)*cos(a)-b*sin(a),v,h(x)+(u-x)*sin(a)+b*cos(a))
   parked+=1
 k=len(vs);box(150.823,80.288,.001,.082,5.42,.005,1);fit(k)
 done('五栋 · 坡侧泊车带与挡轮器')
 new_plants.clear()
 for j in range(8):
  x=109.9+j*6.667;y=74.54+.796*cos(2.18*j)
  plant(x,y,surface(x,y)-.06,2,4.06+.681*cos(j))
  for r in (-1.,1.):plant(x+r*1.872,y+.388,surface(x+r*1.872,y+.388)+.334,7,.595,.462)
 plant_mesh();col.objects[-1].name='五栋 · 坡边树列'
parking5()
# 2 栋东侧，入口两旁各留一跨。底层退进，保持上面的宿舍、连廊和大门完整。
group('33k · 二栋 | 东院及配套')
def east_court():
 ob=sc.objects['2 号学生公寓 · 错列双翼']
 bm=bmesh.new();bm.from_mesh(ob.data)
 v=list(bm.verts)
 p=np.array([ob.matrix_world@u.co for u in v])
 def corner(x,y,z):
  i,=np.flatnonzero(np.max(abs(p-(x,y,z)),axis=1)<.002)
  return i
 # 白模 block 逐面建壳。按相邻梁端截取两个首层立面，保留层梁，并分离原先嵌入楼内的附房。
 for a,b,n in [(corner(375.5,32.05,17.863)+8,corner(350.5,32.05,17.763),368),
               (corner(347,54.95,17.863)+8,corner(372,54.95,17.763),560),
               (corner(369.16,59.11,14.61),corner(363.07,36.7,14.61),488)]:
  assert b-a==n and p[a:b,2].max()<19.81
  bmesh.ops.delete(bm,geom=v[a:b],context='VERTS')
 for x,y in ((350.81,15.26),(347.31,55.26)):
  i=corner(x,y,14.61)
  assert np.allclose(p[i+2],(x+24.38,y+16.48,14.61))
  for u in v[i:i+4]:u.co.z+=3.16
 bm.to_mesh(ob.data);bm.free();ob.data.update()
 for x,y,side,cx in ((350.5,32.05,1,360.455),(347,54.95,-1,365.64)):
  box(x+12.5,y-side*3.68,14.609,24.52,.25,3.235,50)
  box(x+12.5,y-side*1.88,17.707,24.997,4.374,.18,39)
  box(x+12.5,y+side*.024,17.69,25,.322,.313,50)
  for a,b in ((x,cx-3.503),(cx+3.503,x+25)):
   n=max(1,round((b-a)/4))
   box((a+b)/2,y-side*.862,14.61,b-a,.127,3.128,55)
   box((a+b)/2,y-side*.792,14.61,b-a,.195,.617,50)
   for j in range(n+1):
    u=a+.214+(b-a-.428)*j/n
    box(u,y-side*.319,14.607,.426,1.11,3.145,50)
    box(u,y-side*.314,14.612,.452,1.141,.272,47)
    if j<n:box(u+(b-a-.428)*.5/n,y-side*.767,15.128,.083,.097,2.595,9)
  box(cx,y-side*1.81,14.59,7.154,4.38,.054,19)
 # 公寓内院立面。沿楼板设细落水管，窗下深色百叶和陶红色竖向分隔。
 for x in (351.076,364.488,374.914):
  cyl(x,32.324,14.621,.066,22.22,38,10)
  for j in range(6):cyl(x,32.324,15.28+3.68*j,.091,.066,9,10)
 for j in range(6):
  x=350.5+(j+.5)*25/6
  box(x-1.423,32.146,18.308,.394,.203,18.36,claret)
  for i in range(1,6):
   z=14.61+22.1*i/6
   box(x+.618,32.143,z+.227,1.48,.147,.824,ink)
   for k in range(7):box(x+.618,32.228,z+.295+.11*k,1.45,.044,.026,steel)
   box(x-.757,32.127,z+.183,.822,.181,.851,51)
 rect(350.55,32.05,374.91,39.95,14.581,.062,34)
 rect(347.02,48.68,374.994,54.96,14.582,.061,34)
 rect(350.52,39.95,375.11,48.68,14.58,.066,35)
 for y in (38.85,49.314):
  cyl(360.49,y,14.64,.349,.011,ink,24);cyl(360.49,y,14.651,.311,.007,9,24)
  for k in range(-2,3):box(360.49+.092*k,y,14.658,.025,.364,.005,5)
 box(355.069,32.539,14.658,1.196,.574,.891,39)
 for k in range(14):box(355.06,32.843,14.76+.048*k,.939,.035,.017,ink)
 done('2 栋 · 内院架空层、百叶及砖铺地')
 for x,y,a,name,mat in ((360.455,32.239,pi,'美宜佳',lacquer),(365.64,54.883,0,'商贸学院超市',teal)):
  ob=ground_bay(2,x,y,a,name,mat)
  ob['资料']='地图检索与店面相册参照。分配到 2 栋东院两侧，门牌位置未经实拍确认。'
 # 总平面图的独立附房，平面约 7.5 × 11 米，标高 4.5 米。
 rect(382.94,59.4,393.32,72.75,14.252,.283,35)
 rect(384.01,60.72,391.63,71.79,14.527,4.28,50)
 rect(383.82,60.56,391.82,71.95,18.793,.218,47)
 rect(384.21,60.944,391.409,71.57,19.011,.019,39)
 for dx in (385.81,389.812):
  box(dx,60.634,14.538,2.506,.183,3.031,ink)
  for k in range(16):box(dx,60.517,14.8+.158*k,2.408,.115,.079,9)
  box(dx,60.46,14.547,.054,.082,2.97,10)
 for y in (62.325,66.11,69.886):
  box(391.664,y,16.471,.173,2.096,1.233,ink)
  for j in range(9):box(391.776,y,16.561+j*.122,.073,2.071,.046,9)
 done('二栋东侧 · 配电房')
 # 东院雨廊灯条照亮砖铺地，东西向留出直通门厅的空位。
 for y in (37.99,44.3,49.667):
  for x in (365.55,372.83):
   box(x,y,19.031,2.115,.181,.082,ink)
   box(x,y,19.018,2.069,.129,.019,41)
   lamp=bpy.data.lights.new('二栋 · 檐下灯带','AREA')
   lamp.shape='RECTANGLE';lamp.size=2.056;lamp.size_y=.189;lamp.energy=68
   lamp.color=(1.,.859,.687)
   light=bpy.data.objects.new(lamp.name,lamp);col.objects.link(light)
   light.location=(x,y,19.)
 done('2 栋 · 雨廊顶灯')
 # 公示平面中门外通路两边有空地。窄顶按影像宽度作停车遮雨棚，留出东侧绕行线。
 rect(379,48.67,395.04,54.62,14.291,.34,35)
 rect(379,47.64,395.04,48.67,14.291,.359,47)
 rect(385.41,54.62,390.42,59.4,14.286,.245,35)
 for j in range(3):box(387.915,54.626+j*.194,14.502,5.01,.194,.129-.039*j,47)
 for j in range(16):
  x=379.76+.964*j
  box(x,51.918,14.631,.04,2.786,.007,1)
  if j in (0,5,10,15):
   box(x,53.39,14.629,.112,.112,2.416,9)
   bar((x,53.418,16.11),(x,52.251,17.024),.055,10)
   bar((x,53.52,16.95),(x,50.42,17.181),.053,10)
  if j in (1,2,3,5,8,9,12,14):
   scooter(x+.46,51.927,14.634,.14*sin(j),(38,signal,lacquer,ink)[j%4],j%2)
 for j in range(11):box(386.99,53.531-.29*j,17.02+.0216*j,14.862,.308,.06,10)
 for y,z in ((50.625,17.173),(53.504,16.94)):box(387.,y,z,14.951,.094,.159,39)
 done('二栋东侧 · 雨棚和停车分格')
 new_plants.clear()
 for x,y in ((382.63,57.23),(392.83,57.31),(386.68,35.27),(394.31,31.81),(382.87,26.01),(392.27,74.32),(382.79,74.75)):
  plant(x,y,14.38,2,4.26+.509*cos(x))
  for j in (-1.,0.,1.):plant(x+1.25*j,y+.83,14.848,7,.759,.529)
 plant_mesh();col.objects[-1].name='二栋东侧 · 院口行道树'
east_court()
# 公示平面的充电车位在五栋背面。原有四个终端、车位线和电动车棚继续使用。
group('33l · 五、七栋 | 后场接路')
def charge_drive():
 global parked
 pad=sc.objects['五栋 · 充电位与车棚地台']
 # 四个进出边界和车道平齐。原车道端头离环路约 3 至 8 米，按路弯斜接。
 for v in pad.data.vertices:
  if (pad.matrix_world@v.co).z>16.39:v.co.z-=.057
 pad.data.update()
 road=sc.objects['路网 · 环路与登山步道']
 m=road.matrix_world;mi=m.inverted()
 for y in np.linspace(166.97,173.38,33):
  # 弯道有高出人行路缘的沥青面，沿每条横断面寻找第一处沥青。
  for u in np.arange(178.7,188,.049):
   ok,p,_,k=road.ray_cast(mi@Vector((u,y,22)),(0,0,-1))
   if ok and road.data.materials[road.data.polygons[k].material_index].name.endswith('沥青'):break
  else:raise ValueError(('未接上五栋车道',y))
  x=u+.188;h=(m@p).z
  assert 16.142<h<16.386,(x,y,h)
  row=[(178.456,y,16.355),(x,y,h+.002),(x,y,15.871),(178.456,y,15.871)]
  if y>166.97001:
   for i in (0,1,3):quad(last[i],last[(i+1)%4],row[(i+1)%4],row[i],59)
  last=row
 rect(154.37,153.96,158.22,159.237,16.006,.311,35)
 for x in (155.15,157.44):bollard(x,156.1,16.319)
 for i,y in enumerate((161.942,164.526,175.322,177.906)):
  box(172.948,y,16.346,.219,2.375,.007,90)
  if i in (1,3):
   car(171.174,y,16.341,-pi/2,paint[4 if i==1 else 3],0);parked+=1
   tube([(168.012,y-.294,17.46,.022),(168.305,y-.471,16.806,.022),(168.655,y-.962,16.616,.022),(169.45,y-1.078,16.596,.022),(169.661,y-1.009,17.046,.022),(169.661,y-.929,17.098,.022)],7,8)
  else:
   # 空车位上保留白边线及方向标识。
   box(170.922,y,16.346,1.94,1.39,.008,90)
   prism([(170.353,y+.223),(171.14,y-.47),(171.1,y-.076),(171.623,y-.21),(170.801,y+.502),(170.87,y+.101)],16.355,.005,1)
 done('五栋 · 充电泊位、车辆与接路坡口')
charge_drive()
# 七栋后侧的地下车库出入口按公示位置建至可见坡底。未推测地下车库内部布置。
def garage7():
 x=220.12;left=x-3.843;right=x+3.843
 near,far=125.663,144.613
 # 让出真实的下坡槽。地台顶面、松土和接路边沿一起处理，保留主体及两翼。
 pad=sc.objects['7 号公寓 · 室外地台']
 remove_parts(pad,lambda u,v,z:z<12.4 or v>156.79 and z>13.29)
 for a,b,c,d in [(187,99.5,left,156.8),(right,99.5,293,156.8),(left,99.5,right,near),(left,far,right,156.8)]:
  rect(a,b,c,d,12.05,1.15,35)
 for a,b in ((187,214.51),(223.09,293)):
  rect(a,156.44,b,156.8,13.2,.11,47)
 dirt=sc.objects['卧龙山 · 校园台地']
 for p in dirt.data.vertices:
  a,b,z=dirt.matrix_world@p.co
  if left-2<a<right+2 and near-2.2<b<far+2.2 and z>10:p.co.z-=3.47
 dirt.data.update()
 # 原先放在车道口的行道树回到车库左边的绿带。
 for p in trees.data.vertices:
  a,b,z=trees.matrix_world@p.co
  if abs(a-218.6)<.02 and abs(b-165)<.02 and trees.data.attributes['植点'].data[p.index].value:
   p.co=trees.matrix_world.inverted()@Vector((212.6,151.786,13.146))
 trees.data.update()
 rise=2.617/(far-near)
 def bed(y):return 13.216-(far-y)*rise
 def ramp(a,b,c,d,offset,t,mat):
  start=len(vs);rect(a,b,c,d,offset,t,mat)
  for j in range(start,len(vs)):
   u,v,z=vs[j];vs[j]=(u,v,z+bed(v))
 ramp(left,near,right,far,-.35,.35,59)
 ramp(x-.079,near,x+.079,far,0,.012,1)
 for y in np.arange(near+.43,far-.067,.394):
  for u in (x-1.86,x+1.86):ramp(u-1.489,y,u+1.489,y+.069,0,.009,47)
 for u in (left,right):
  box(u,135.167,9.931,.42,19.186,3.707,39)
  box(u,135.173,13.635,.52,19.267,.082,47)
  for k in range(7):
   y=135.031+k*1.514
   cyl(u,y,13.711,.033,.652,9)
  for z in (14.047,14.35):bar((u,134.58,z),(u,144.16,z),.039,9)
  for y in (126.4,130.37,134.487):box(u,y,13.67,.162,.162,1.52,9)
  for j in range(17):
   y=near+j*1.068
   box(u+(.22 if u<x else -.22),y+.494,bed(y+.494)+.156,.045,1.061,.214,88 if j%2 else ink)
 # 半透明顶棚、灯带、百叶门及通道朝向。
 rect(left-.37,125.277,right+.37,134.74,15.156,.134,glass)
 for j in range(7):box(x,125.499+j*1.514,15.042,8.32,.129,.145,9)
 for u in (left,x,right):box(u,130.012,15.001,.173,9.697,.23,9)
 for u in (x-1.829,x+1.829):
  box(u,129.946,14.968,.126,7.593,.058,41)
  box(u,125.84,10.461,3.567,.358,3.16,ink)
  for j in range(21):box(u,126.043,10.623+.139*j,3.49,.062,.095,9)
  for v in (128.34,133.19):box(u,v,14.926,1.97,.11,.057,41)
  lamp=bpy.data.lights.new('七栋 · 坡底灯带','AREA')
  lamp.shape='RECTANGLE';lamp.size=1.96;lamp.size_y=.192;lamp.energy=157;lamp.color=(.882,.919,1.)
  light=bpy.data.objects.new(lamp.name,lamp);col.objects.link(light)
  light.location=(u,128.34,14.882);light.rotation_euler.x=-.628
 box(x,125.719,13.362,7.65,.422,1.699,39)
 box(x,134.683,14.647,8.29,.219,.621,signal)
 letters('地下车库',x,134.808,14.936,3.06,.381,42,pi)
 for u in (x-2.789,x+2.789):
  letters('P',u,134.809,14.963,.58,.39,42,pi)
 # 坡顶至环路切点。保留曲线外的草地和两侧人行道。
 for j in range(19):
  t=j/18;y=far+(169.42-far)*t
  cx=x-1.448*smoothstep(t*1.58)
  z=13.216+.082*smoothstep(t*1.29)-.023*smoothstep((t-.88)/.12)
  row=[(cx+d,y,z if k<2 else 12.846) for k,d in enumerate((-3.756,3.756,3.756,-3.756))]
  if j:
   for k in (0,1,3):quad(last[k],last[(k+1)%4],row[(k+1)%4],row[k],59)
  last=row
 box(x,144.934,13.215,7.38,.363,.012,ink)
 for u in np.arange(left+.29,right-.24,.086):box(u,144.933,13.226,.039,.36,.006,10)
 for u in (left-.31,right+.34):
  bollard(u,145.84,13.214)
  bollard(u,150.372,13.21)
 done('七栋 · 车库坡道、雨棚与后路接驳')['依据']='规划公示图的地下车库出入口，纵坡、顶棚和卷闸门为示意。'
 new_plants.clear()
 for px in (234.472,245.728,256.94,268.361,279.548):
  rect(px-4.14,129.736,px+4.14,132.293,13.205,.242,57)
  border(px,131.01,8.317,2.581,13.211,.285,.201,47)
  for s in (-1,1):plant(px+2.544*s,131.013,13.438,2,4.19+.524*cos(px+s))
  hedge_line((px-3.86,131.84,13.451),(px+3.86,131.84,13.451),.673,.49)
 for u in (211.813,212.3):hedge_line((u,132.87,13.227),(u,146.278,13.227),.784,.611)
 done('七栋 · 后场种植池边座')
 plant_mesh();col.objects[-1].name='七栋 · 后场树列'
garage7()
# 反射材质保留原图，在独立材质节点上按米制窗格模拟帘影与夜间灯色。
def key(o,name,frame,value):
 setattr(o,name,value)
 o.keyframe_insert(data_path=name,frame=frame+1)
def K(socket,f,value):key(socket,'default_value',f,value)
def link(tree,sock,v):
 if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,sock)
 else:sock.default_value=v
def mathnode(T,op,a,b):
 n=T.nodes.new('ShaderNodeMath');n.operation=op;link(T,n.inputs[0],a);link(T,n.inputs[1],b)
 return n.outputs[0]
def mixrgb(T,a,b,f):
 n=T.nodes.new('ShaderNodeMixRGB');link(T,n.inputs[0],f);link(T,n.inputs[1],a);link(T,n.inputs[2],b)
 return n.outputs[0]
def value(T,name):
 v=T.nodes.new('ShaderNodeValue');v.label=name;return v.outputs[0]
def tint(s,d=1.):return (s[0]*d,s[1]*d,s[2]*d,1.)
def timesock(o,fanges):
 for a,b in fanges:K(o,a,b)
for m in (18,55):
 mat=clays[m];T=mat.node_tree;bs=node(m);gest=T.nodes.new('ShaderNodeNewGeometry')
 bs.inputs['Roughness'].default_value=.067 if m==18 else .097
 bs.inputs['Coat Weight'].default_value=.194
 bs.inputs['Coat Roughness'].default_value=.054
 vec=T.nodes.new('ShaderNodeVectorMath');vec.operation='MULTIPLY'
 link(T,vec.inputs[0],gest.outputs['Position']);vec.inputs[1].default_value=(.265,.265,.272)
 fl=T.nodes.new('ShaderNodeVectorMath');fl.operation='FLOOR';link(T,fl.inputs[0],vec.outputs[0])
 rand=T.nodes.new('ShaderNodeTexWhiteNoise');link(T,rand.inputs[0],fl.outputs[0])
 noise=rand.outputs[0]
 old=bs.inputs['Base Color'].links[0].from_socket
 cloudy=mixrgb(T,(.63,.7,.74,1),(1.19,1.18,1.14,1),noise)
 dark=mixrgb(T,old,cloudy,.83);dark.node.blend_type='MULTIPLY'
 link(T,bs.inputs['Base Color'],dark)
 # 不同窗格按随机阈值依次亮起，降低在高层幕墙形成整面光块的概率。
 on=value(T,'入夜比例')
 timesock(on,[(108,.0),(1259,.0),(1281,.061),(1322,.33),(1360,.522),(1439,.553)])
 level=mathnode(T,'MULTIPLY',mathnode(T,'SUBTRACT',on,noise),10.0);level.node.use_clamp=True
 forcolor=T.nodes.new('ShaderNodeSeparateColor')
 link(T,forcolor.inputs[0],rand.outputs['Color'])
 col=mixrgb(T,(1.,.431,.156,1),(1.,.802,.565,1),forcolor.outputs[1])
 col=mixrgb(T,col,(.423,.675,1.,1),mathnode(T,'GREATER_THAN',forcolor.outputs[2],.84))
 link(T,bs.inputs['Emission Color'],col)
 strip=T.nodes.new('ShaderNodeSeparateXYZ');link(T,strip.inputs[0],gest.outputs['Position'])
 slat=mathnode(T,'FRACT',mathnode(T,'MULTIPLY',strip.outputs['Z'],.268),0.)
 bands=mathnode(T,'ADD',.88,mathnode(T,'MULTIPLY',mathnode(T,'GREATER_THAN',slat,.83),1.44))
 link(T,bs.inputs['Emission Strength'],mathnode(T,'MULTIPLY',level,bands))
for m in (lit,cold):
 timesock(node(m).inputs['Emission Strength'],[(108,.11),(1190,.11),(1260,1.54),(1332,15 if m==lit else 28),(1439,15 if m==lit else 28)])
for m in (37,):
 T=clays[m].node_tree
 bs=node(m);bs.inputs['Roughness'].default_value=.094
 bs.inputs['Metallic'].default_value=.47
 # 水面有细碎风纹，尺度和风向随时间变化，不移动几何岸线。
 bump=next(n for n in T.nodes if n.type=='BUMP')
 old=bump.inputs['Height'].links[0].from_socket
 wave=T.nodes.new('ShaderNodeTexNoise');wave.noise_dimensions='4D';wave.inputs['Scale'].default_value=2.75;wave.inputs['Detail'].default_value=3.45
 uv=T.nodes.new('ShaderNodeVectorMath');uv.operation='MULTIPLY';uv.inputs[1].default_value=(1.55,.36,1.)
 link(T,uv.inputs[0],T.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
 link(T,wave.inputs['Vector'],uv.outputs[0])
 timesock(wave.inputs['W'],[(108,.0),(1439,13.1)])
 link(T,bump.inputs['Height'],mixrgb(T,old,wave.outputs[0],.49))
 bump.inputs['Strength'].default_value=.34;bump.inputs['Distance'].default_value=.075
# 为图上不同片区做易辨的模型表面。由全场统一的斜面扫过，显露原材质。
def relief():
 G=bpy.data.node_groups.new('地形显影 · 现场坐标','ShaderNodeTree')
 G.interface.new_socket(name='真实材质',in_out='INPUT',socket_type='NodeSocketShader')
 G.interface.new_socket(name='沙盘材质',in_out='INPUT',socket_type='NodeSocketShader')
 G.interface.new_socket(name='输出',in_out='OUTPUT',socket_type='NodeSocketShader')
 enter=G.nodes.new('NodeGroupInput');out=G.nodes.new('NodeGroupOutput')
 pos=G.nodes.new('ShaderNodeNewGeometry').outputs['Position']
 dot=G.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
 link(G,dot.inputs[0],pos);dot.inputs[1].default_value=(.74,.65,.18)
 sweep=value(G,'剖面推进 · 米')
 timesock(sweep,[(108,-20000),(133,-934),(143,-701),(183,498),(194,1046),(203,20000),(1439,20000)])
 coord=mathnode(G,'SUBTRACT',dot.outputs[1],sweep)
 pick=mathnode(G,'MULTIPLY',coord,.048);pick.node.use_clamp=True
 stripe=mathnode(G,'LESS_THAN',mathnode(G,'ABSOLUTE',coord,0.),4.1)
 hot=G.nodes.new('ShaderNodeEmission');hot.inputs[0].default_value=(1.,.624,.171,1);hot.inputs[1].default_value=2.7
 def mx(a,b,z):
  n=G.nodes.new('ShaderNodeMixShader');link(G,n.inputs[0],z);link(G,n.inputs[1],a);link(G,n.inputs[2],b);return n.outputs[0]
 link(G,out.inputs[0],mx(mx(enter.outputs[0],enter.outputs[1],pick),hot.outputs[0],stripe))
 for m in bpy.data.materials:
  if not m.users or not m.use_nodes:continue
  T=m.node_tree
  out=next((n for n in T.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
  if not out or not out.inputs[0].links:continue
  title=m.name
  if title.startswith(('配景','远景','展台','剖面')):c=(.005,.031,.043);v=.015
  elif title.startswith(('绿色','绿地','植被','乔木')):c=(.017,.105,.115);v=.045
  elif title.startswith(('水面',)):c=(.017,.43,.487);v=.63
  elif title.startswith('运动 · 人造草'):c=(.041,.203,.199);v=.34
  elif title.startswith('运动 · 红色塑胶'):c=(.883,.347,.109);v=.39
  elif title.startswith('运动 · 绿'):c=(.064,.246,.245);v=.33
  elif title.startswith(('运动','路面','交通','步道','广场','型材 · 银灰金属')):c=(.982,.566,.198);v=.48
  elif title.startswith(('幕墙','窗 ','凹缝','型材')):c=(.082,.24,.265);v=.15
  else:c=(.718,.819,.802);v=.24
  press=T.nodes.new('ShaderNodeBsdfPrincipled')
  press.location=(520,-450);press.inputs['Base Color'].default_value=(*c,1.)
  press.inputs['Emission Color'].default_value=(*c,1.);press.inputs['Emission Strength'].default_value=v;press.inputs['Roughness'].default_value=.56
  p=T.nodes.new('ShaderNodeGroup');p.node_tree=G;p.location=(832,0);out.location=(1080,0)
  link(T,p.inputs[0],out.inputs[0].links[0].from_socket);link(T,p.inputs[1],press.outputs[0]);link(T,out.inputs[0],p.outputs[0])
relief()

# 校界以外为可隐藏的环境层。只表达北侧斜向车行廊道、田块和远处聚落，非测绘建筑。
group('34 · 校界外 | 远景示意')
ground='环境 · 轮廓外缓坡'
def outer(x,y):return surface(x,y,ground)
def rdy(x):return 273-.129*x
# 沿场地外轮廓放置高程连续的道路与两侧护栏，避免让树冠从行车道中穿出。
trees=sc.objects['环境 · 校外林缘示意']
pts=np.empty((len(trees.data.vertices),3),'f')
trees.data.vertices.foreach_get('co',pts.ravel())
assert trees.location.length<.01
x,y=pts[:,:2].T
skip=(abs(y-rdy(x))<16)&(x>-15)&(x<1140)
pts[skip,2]-=55
trees.data.vertices.foreach_set('co',pts.ravel())
trees.data.update()
prev=None
for j in range(185):
 x=j*6;y=rdy(x)
 h=max(7.9,outer(x,y)+.532,outer(x,y+11)+.32,outer(x,y-11)+.32)
 if surface(x,y) is not None:print('道路接近校界',int(x),flush=True)
 if prev is not None:
  u,v,b=prev
  for s1,s2,m in [(-11,-.6,59),(-.6,.6,58),(.6,11,59)]:
   quad((u,v+s1,b),(x,y+s1,h),(x,y+s2,h),(u,v+s2,b),m)
  for s in (-1,1):
   for k in (1,10.52):
    bar((u,v+k*s,b+.025),(x,y+k*s,h+.025),.068,1,4)
   for k in (4.12,7.21):
    if j%2:bar((u,v+k*s,b+.025),(x,y+k*s,h+.025),.083,1,4)
   quad((u,v+11*s,b),(x,y+11*s,h),(x,y+14*s,h-6),(u,v+14*s,b-6),concrete)
   bar((u,v+10.86*s,b+.694),(x,y+10.86*s,h+.694),.101,steel,5)
   cyl(x,y+10.86*s,h,.055,.691,steel,5)
  if j%7==0:
   add_lamp(x,y,h,8.78,pi/2)
   if j%2:add_lamp(x,y,h,8.78,-pi/2)
  if j%8 in (1,6):
   s=rng.choice((-1,1));car(x-2.,y+s*5.7,h+.023,s*pi/2-.126,rng.choice(paint),rng.randrange(2))
 prev=x,y,h
done('北侧远景 · 双向路面与中央绿带')
# 远景低层屋群，保留林木间隙，全部独立于校内主模型。
moss=material('远景 · 灰瓦',(.142,.147,.15),.13,.78)
blue=material('远景 · 蓝灰压型板',(.065,.172,.265),.15,.65)
for X,Y,n in [(767,8,11),(992,-312,13),(422,-433,11),(601,-364,8),(858,-28,9),(-639,-101,12),(-832,179,17),(920,510,14),(135,688,10),(451,712,10),(-454,575,12),(1160,230,11)]:
 for j in range(n):
  x=X+j%4*40.3+rng.uniform(-4,4);y=Y+j//4*34.5+rng.uniform(-3,3)
  if surface(x,y) is not None or abs(y-rdy(x))<32:continue
  z=outer(x,y)
  w=rng.uniform(13,31);d=rng.uniform(10,18);floors=rng.choice((2,3,3,4,5,6))
  h=floors*3.4+.42
  box(x,y,z-6,w,d,h+6,rng.choice([39,50,51,40,54]))
  box(x,y,z+h,w+.87,d+.88,.38,rng.choice([blue,moss,47,moss,47]))
  for k in range(floors):
   for side in (-1,1):
    box(x,y+side*d/2,z+k*3.4+1.08,w*.87,.182,1.56,55)
    box(x+side*w/2,y,z+k*3.4+1.08,.182,d*.74,1.47,55)
for x0,y0 in [(495,399),(65,426),(655,-230),(-558,-145)]:
 for j in range(4):
  x=x0+j*68.2;y=y0+12*sin(j*.72);z=outer(x,y)
  if surface(x,y) is not None:continue
  box(x,y,z-7,48,26,15.8,39);box(x,y,z+8.74,49,27,.512,blue)
  for side in (-1,1):box(x,y+13.2*side,z+4.74,45,.046,2.54,18)
done('远景 · 起伏林地间的屋群')

# 行人与跑者只作人物比例参照，步态为三维关节运动。相机不穿人，前景不放人脸特写。
group('35 · 课间 | 结伴步行与田径慢跑')
skin=material('人物 · 暖肤',(.584,.286,.157),0,.64)
hair=material('人物 · 黑发',(.018,.011,.009),0,.48)
tones=[material('棉布 · '+n,c,0,.79) for n,c in [('靛蓝',(.019,.033,.055)),('浅棕',(.415,.322,.201)),('松绿',(.017,.222,.158)),('雪白',(.798,.798,.773)),('朱红',(.749,.045,.029)),('雾蓝',(.225,.453,.648)),('暖黄',(.981,.502,.047)),('浅灰',(.356,.386,.41))]]
def actor(k,start,end,x,y,heading,h,top,trouser,period,meters,ponytail=False):
 runner=period<20
 angle=radians(heading)
 scale=h/1.77
 speed=meters*24/period
 coat,pants=tones[top],tones[trouser]
 # 关节间以沿 X 轴稳定的椭圆截面相接，确保每个姿态的顶点数量、顺序完全相同。
 def limb(A,B,r,t,m,flat=.93):
  base=len(vs);start=len(fs)
  axis=(Vector(B)-Vector(A)).normalized()
  v=axis.cross(Vector((1,0,0))).normalized()
  u=v.cross(axis)
  for p,rad in [(A,r),(B,t)]:
   for j in range(10):
    a=pi*j/5
    vs.append(tuple(Vector(p)+rad*(cos(a)*u+flat*sin(a)*v)))
  for j in range(10):
   a=base+j;b=base+(j+1)%10
   face((a,b,b+10,a+10),m)
  rounded.append((start,len(fs)))
  face(tuple(range(base+9,base-1,-1)),m)
  face(tuple(range(base+10,base+20)),m)
 def pose(phase):
  shift=2*pi*phase
  hip=.914+(.039 if runner else .021)*cos(2*shift)
  lean=.103 if runner else .038
  roll=.012*sin(shift)
  ball(0,0,hip,.177,.119,.116,pants,n=10)
  limb((0,0,hip-.009),(roll,lean,hip+.433),.189,.222,coat,.654)
  ball(roll,lean,hip+.433,.219,.132,.094,coat)
  limb((roll,lean,hip+.456),(roll,lean+.035,hip+.609),.073,.066,skin)
  ball(roll,lean+.039,hip+.681,.093,.114,.134,skin)
  ball(roll,lean+.008,hip+.733,.105,.117,.108,hair)
  ball(roll,lean-.024,hip+.676,.091,.078,.115,hair)
  ball(roll,lean+.144,hip+.666,.018,.017,.022,skin,n=8)
  for side in (-1,1):
   ball(roll+side*.088,lean+.034,hip+.662,.014,.024,.029,skin,n=8)
   ball(roll+side*.033,lean+.146,hip+.689,.011,.004,.006,hair,n=8)
   ball(roll+side*.035,lean+.141,hip+.706,.019,.006,.004,hair,n=8)
   ball(roll+side*.075,lean+.086,hip+.73,.025,.038,.049,hair,n=8)
  ball(roll,lean+.143,hip+.629,.019,.004,.003,hair,n=8)
  if ponytail:
   ball(roll,lean-.095,hip+.73,.044,.056,.064,hair,n=8)
   limb((roll,lean-.106,hip+.725),(-roll,lean-.168,hip+.539),.047,.026,hair)
  if not runner:
   pack=tones[[1,0,4,0,2,0,7][k%7]]
   ball(0,-.142,hip+.259,.167,.103,.247,pack)
   ball(0,-.193,hip+.169,.144,.068,.117,pack,n=10)
   for side in (-1,1):
    tube([(side*.135,-.071,hip+.407,.021),(side*.138,.004,hip+.513,.025),(roll+side*.133,.126,hip+.47,.023),(roll+side*.129,.156,hip+.36,.024),(side*.17,.105,hip+.227,.022),(side*.175,-.052,hip+.129,.02)],pack,7)
    box(roll+side*.129,.171,hip+.341,.037,.013,.042,steel)
  for side in (-1,1):
   # 支撑期足底速度抵消身体前移，摆动期抬脚。膝点由髋踝间距反求。
   u=(phase+(.5 if side<0 else 0))%1
   duty=.323 if runner else .526
   swing=max(0,(u-duty)/(1-duty))
   stride=duty*.5*meters/scale
   foot=stride-u*meters/scale if not swing else -stride*cos(pi*swing)-.114*sin(2*pi*swing)
   lift=(.32 if runner else .114)*sin(pi*swing)**1.43*(1.12+.29*cos(pi*swing))
   ankle=.089+lift
   xo=side*.096
   length=hypot(hip-ankle,foot);mid=sqrt(max(.0009,.454**2-length**2/4))
   knee=(xo,foot*.5+mid*(hip-ankle)/length,(hip+ankle)*.5+mid*foot/length)
   pelvis=(xo,0,hip);heel=(xo,foot,ankle)
   if runner:
    limb(pelvis,knee,.079,.056,skin)
    limb(pelvis,Vector(pelvis).lerp(Vector(knee),.63),.107,.099,pants)
   else:limb(pelvis,knee,.099,.078,pants)
   mat=skin if runner else pants
   ball(*knee,.056 if runner else .078,.059 if runner else .078,.063,mat,n=8)
   limb(knee,heel,.063 if runner else .076,.037 if runner else .06,mat)
   limb(heel,(xo,foot,ankle+.099),.043,.048,tones[3])
   pitch=-(.94 if runner else .42)*sin(pi*swing)
   ball(xo,foot+.04,ankle-.022,.058,.137,.057,tones[3 if runner or k%2 else 0],(pitch,0,0),10)
   ball(xo,foot+.047,ankle-.062,.062,.141,.024,tones[3],(pitch,0,0),10)
   q=2*pi*(u-duty*.5)
   arm=(.78 if runner else .421)*sin(q)-(.34 if runner else .13)
   sh=(roll+side*.184,lean,hip+.447)
   elbow=(roll+side*.244,lean+.303*sin(arm),hip+.447-.303*cos(arm))
   bend=arm+(1.436 if runner else .34)
   wrist=(roll+side*.232,elbow[1]+.28*sin(bend),elbow[2]-.28*cos(bend))
   ball(*sh,.077,.079,.066,coat,n=8)
   limb(sh,elbow,.069,.052,skin)
   limb(sh,Vector(sh).lerp(Vector(elbow),.636),.085,.078,coat)
   limb(elbow,wrist,.054,.032,skin)
   ball(*elbow,.051,.049,.052,skin,n=8)
   ball(*wrist,.038,.058,.057,skin,n=8)
 # 绝对形态键按匀速循环，首尾同姿态。每人错开步频、步宽和起步相位。
 for j in range(13):
  pose(j/12)
  if not j:
   ob=done(('操场跑者 ' if runner else '课间行人 ')+str(k),(0,0,.001),angle)
   ob.scale=(scale,)*3
   ob.shape_key_add(name='落地',from_mix=False);sk=ob.data.shape_keys
  else:
   m=ob.shape_key_add(name='步态 %02d'%j,from_mix=False)
   assert len(m.data)==len(vs)
   m.data.foreach_set('co',np.asarray(vs,dtype='f').ravel())
   vs.clear();fs.clear();ids.clear();rounded.clear()
 sk.use_relative=False
 for b in sk.key_blocks:b.interpolation='KEY_CATMULL_ROM'
 assert np.allclose([b.frame for b in sk.key_blocks],np.arange(13)*10),[b.frame for b in sk.key_blocks]
 for i in range(start-period-(3*k)%period,end+period+1,period):
  key(sk,'eval_time',i,0.);key(sk,'eval_time',i+period-.02,120.)
 for i in range(start-1,end+2):
  d=(i-start)*speed/24;X=x-sin(angle)*d;Y=y+cos(angle)*d
  z=11.8 if runner else surface(X,Y,'路网 · 环路与登山步道','停车位与教学广场','教学广场 · 两段中轴台阶与花台')
  assert z is not None and z<6 if start==528 else z is not None,(k,i,z)
  key(ob,'location',i,(X,Y,z-.003))
 for i,hide in [(108,True),(start-1,True),(start,False),(end,False),(end+1,True),(1439,True)]:
  key(ob,'hide_render',i,hide);key(ob,'hide_viewport',i,hide)
 for data in (ob,sk):
  for fc in data.animation_data.action.fcurves:
   for kp in fc.keyframe_points:kp.interpolation='CONSTANT' if 'hide' in fc.data_path else 'LINEAR'
for j,params in enumerate([
 (204,299,-310,-342.8,-84,1.74,3,0,25,1.36),(204,299,-310.26,-341.92,-84,1.64,5,1,24,1.294,True),
 (204,299,-302,-335.1,98,1.75,0,7,24,1.36),
 (528,623,-181.8,-203.7,0,1.76,3,1,25,1.433),(528,623,-180.84,-203.2,0,1.676,6,0,24,1.38,True),
 (528,623,-168,-201.68,90,1.805,0,7,22,1.395),(528,623,-199,-203,-90,1.62,4,0,23,1.317,True),
 (528,695,-188,-189.4,-90,1.76,5,0,26,1.343),(528,695,-187.75,-190.41,-90,1.677,3,0,26,1.368,True),
 (528,695,-171.91,-192.7,90,1.753,3,1,23,1.371),
 (948,1115,198.2,87.96,-90,1.74,0,1,23,1.356),(948,1115,198.48,88.82,-90,1.66,3,0,24,1.392,True),
 (948,1115,209.1,84.22,90,1.813,2,0,24,1.48),(948,1115,215,84.98,90,1.68,6,0,24,1.38),
 (1116,1259,37.1,-28.3,0,1.76,3,0,16,1.997),(1116,1259,38.33,-26.69,0,1.816,4,0,17,2.187),
 (1116,1259,39.55,-9.7,0,1.679,6,0,17,1.934,True),(1116,1259,37.1,8.1,0,1.797,5,0,16,2.13),
 (1116,1259,41.99,17.3,0,1.65,3,2,17,1.883,True),(1116,1259,-38.34,36.3,180,1.815,4,0,16,2.176),
 (1116,1259,-39.57,33.1,180,1.79,3,0,17,2.21),(1116,1259,-37.11,-4.9,180,1.722,6,0,17,1.885)
],1):actor(j,*params)
sc['人物数']=j

# 旧工程的 1–55 帧是固定角度样张。固定原来第 50 帧的显隐状态，再建立新时间线。
for m in list(sc.timeline_markers):sc.timeline_markers.remove(m)
for ob in list(sc.objects):
 if ob.animation_data and ob.animation_data.action and ob.name.startswith(('环境 ·','南门外')):
  ob.animation_data_clear()
sc.frame_start=109;sc.frame_end=1440
group('36 · 电影摄影 | 24 fps')
frames=json.loads((here/'qa/横屏轨迹.json').read_text('utf8'))
cams={};lastq=None
for sh in frames:
 i,name=sh['i'],sh['name']
 if name not in cams:
  c=cam(f'旅程 {len(cams)+1:02} · {name}',sh['eye'],sh['focus'],sh['lens'])
  c.rotation_mode='QUATERNION';c.data.clip_start=.057;c.data.clip_end=12500;c.data.sensor_width=36.
  c.data.dof.use_dof=name in ('motto','lake','bull','books','lane','gate','lecture','dome')
  c.data.dof.aperture_fstop={'bull':2.77,'motto':3.04,'lake':3.2,'lane':4.,'dome':3.42,'books':3.4}.get(name,5.3)
  c.data.dof.aperture_blades=9
  sc.timeline_markers.new(c.name,frame=i+1).camera=c
  cams[name]=c;lastq=None
 eye=Vector(sh['eye']);focus=Vector(sh['focus'])
 q=(focus-eye).to_track_quat('-Z','Y')@__import__('mathutils').Quaternion((0,0,1),radians(sh['roll']))
 if lastq is not None:q.make_compatible(lastq)
 lastq=q.copy()
 key(c,'location',i,eye);key(c,'rotation_quaternion',i,q);key(c.data,'lens',i,sh['lens'])
 if c.data.dof.use_dof:key(c.data.dof,'focus_distance',i,(focus-eye).length)
assert len(cams)==16
sun=next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN')
back=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
sun.rotation_mode='QUATERNION'
fog=next(n for n in sc.node_tree.nodes if n.type=='MIX_RGB')
fac=next(n for n in sc.node_tree.nodes if n.type=='MATH')
sc.node_tree.animation_data_clear()
sc.world.mist_settings.start=60;sc.world.mist_settings.depth=950
sky=sc.world.node_tree
skycolor=sky.nodes.new('ShaderNodeMixRGB');skycolor.location=(64,-160)
skycolor.blend_type='MULTIPLY';skycolor.inputs[0].default_value=1.
link(sky,skycolor.inputs[1],back.inputs[0].links[0].from_socket)
link(sky,back.inputs[0],skycolor.outputs[0])
# 各时段内部保持稳定的色温和太阳方向，成对的时间点隔开硬切，傍晚至夜间连续变化。
def light(f,ray,e,c,r,fill,skyTint,cam_ev,fog_amt,fog_col=(.522,.667,.807)):
 key(sun,'rotation_quaternion',f,Vector(ray).to_track_quat('-Z','Y'))
 key(sun.data,'energy',f,e);key(sun.data,'color',f,c);key(sun.data,'angle',f,r)
 K(back.inputs['Strength'],f,fill);K(skycolor.inputs[2],f,(*skyTint,1.))
 key(sc.view_settings,'exposure',f,cam_ev)
 K(fac.inputs[1],f,fog_amt);K(fog.inputs[2],f,(*fog_col,1))
for f in (108,141):light(f,(.55,.55,-1.),2.01,(.81,.902,1.),.072,.46,(.48,.74,.954),.01,.065,(.033,.134,.146))
for f in (193,203):light(f,(.47,.74,-.63),4.52,(1.,.738,.471),.042,1.18,(1.,.966,.972),.112,.143,(.63,.648,.61))
adj={'gate':.05,'motto':-.13,'lake':.09,'bull':-.14,'axis':.04,'lecture':.105,'library':.085,'books':.21,'dining':.03,'dome':.032,'lane':.11}
for name,ev in adj.items():
 arr=[sh['i'] for sh in frames if sh['name']==name]
 for i in (arr[0],arr[-1]):
  ray=(.83,.52,-1.04)
  if name=='dome':ray=(-.54,.47,-.69)
  elif name=='lake':ray=(.91,.16,-.56)
  elif name=='lecture':ray=(.338,.913,-.92)
  elif name=='bull':ray=(.59,.77,-.59)
  elif name=='gate':ray=(.83,.45,-.77)
  elif name=='lane':ray=(1.07,-.415,-1.06)
  light(i,ray,4.63,(1.,.877,.727),.056,1.63,(.979,.992,1.),ev,.247)
for f in (1044,1115):light(f,(.59,.83,-.784),4.95,(1.,.788,.557),.053,1.32,(1.,.958,.938),-.035,.255,(.767,.682,.58))
for f in (1116,1187):light(f,(.82,.61,-.525),5.53,(1.,.703,.399),.039,1.15,(1.,.9,.825),.105,.246,(.773,.622,.48))
for f in (1188,1259):light(f,(.9,.43,-.342),6.21,(1.,.548,.224),.035,.791,(1.,.784,.675),.19,.232,(.936,.61,.352))
light(1260,(.87,.41,-.313),5.96,(1.,.522,.192),.048,.74,(1.,.776,.697),.155,.248,(.886,.467,.265))
light(1290,(.896,.42,-.234),3.87,(1.,.397,.145),.05,.681,(1.,.698,.673),.11,.26,(.863,.386,.231))
light(1326,(.92,.39,-.088),.84,(1.,.374,.243),.089,.494,(.678,.672,1.),.076,.328,(.44,.401,.576))
for f in (1362,1439):light(f,(.45,-.41,-.84),.23,(.36,.54,1.),.129,.271,(.297,.467,1.),.018,.262,(.076,.143,.27))
# 投光由真实灯源照亮路面、球场和入口，单靠发光贴片不会产生灯下光斑。
group('37 · 暮色亮灯 | 场灯、庭院与檐下')
def pool(x,y,z,w,p,c,target=None):
 lamp=bpy.data.lights.new('校园 · 分时照明','AREA')
 lamp.shape='DISK';lamp.size=w;lamp.color=c
 ob=bpy.data.objects.new('暮色 · 地面光池',lamp);col.objects.link(ob);ob.location=(x,y,z)
 if target:ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
 ob.visible_glossy=False
 t=rng.randint(1268,1312)
 for f,e in [(108,0.),(t,0.),(t+18,p),(1439,p)]:key(lamp,'energy',f,e)
for x,y in [(-180,-194),(-180,-154),(-180,-232),(-180,-276),(-180,-316),(-180,-352),(-178,-406),(-290,-341),(-316,-340),(-320,-215),(-128,-204),(-229,-204),(-16,-348),(62,-118),(87,-65),(154,86),(259,86),(366,86),(124,48),(91,-35),(-14,-234),(59,0)]:
 z=surface(x,y)
 if z is not None:pool(x,y,z+8.02,3.58,1670,(1.,.614,.266))
for x in (-52,62):
 for y in (-47,47):pool(x,y,28.6,6.4,19200,(.691,.823,1.),(x*.28,y*.52,11.86))
pool(-182,-163,23.2,12.1,6400,(1,.528,.231),(-180,-144,17))
pool(-333,-340,16.85,8.4,3800,(1,.613,.286),(-316,-338,8))
pool(-232,-401,4.13,2.61,266,(1,.602,.289))
# 天鹅湖三只白鹅各自沿头部方向漂行。细窄的涟漪随水面反射变化。
group('38 · 天鹅湖 | 游动与尾波')
water=material('水面 · 白鹅尾波',(.256,.35,.313),.35,.182)
node(water).inputs['Alpha'].default_value=.38
for k in range(3):
 goose=sc.objects['天鹅湖 · 白鹅 '+str(k+1)]
 loc=goose.location.copy();a=goose.rotation_euler.z
 for j in range(3):
  pts=[]
  for u in range(30):
   b=(.055+u/29*.89)*pi
   pts.append(((.34+.115*j)*cos(b),.178+.251*j+(.513+j*.097)*sin(b),.004,.006-j*.00125))
  tube(pts,water,6)
 wake=done(f'顺流波痕 {k+1}',(0,0,.25),a)
 for i in [108]+list(range(360,465,4))+[1439]:
  t=max(-.15,min(1.13,(i-366)/90))
  step=(t-.5)*(1.68+k*.27)
  pos=loc+Vector((sin(a)*step,-cos(a)*step,.011*sin(12*t+k*1.21)))
  for ob in [goose,wake]:
   key(ob,'location',i,pos if ob==goose else (pos.x,pos.y,.25))
   key(ob,'rotation_euler',i,(.018*sin(9*t+k) if ob==goose else 0,0,a+.103*sin(4*t+k)))
# 静帧机位与动画摄影机分开。正射相机和卫星核对页共用投影中心、图幅宽度和方位。
group('39 · 宿舍区 | 对照机位')
bpy.context.view_layer.update()
for j,(name,eye,focus,lens) in enumerate([
 ('宿舍群全景',(35.,-141.,252.),(251.1,59.12,17.5),29),
 ('一栋与七栋路口',(149.,44.,107.),(201.,94.,17.9),28),
 ('五栋下坡',(126.83,83.934,16.807),(174.9,88.47,16.661),25),
 ('五栋内院',(151.,118.6,18.45),(116,119.25,18.3),24),
 ('电动自行车充电棚',(141.164,169.218,18.186),(152.66,161.18,17.945),25),
 ('五栋汽车充电区',(186.89,168.218,19.221),(166.51,168.12,17.26),28),
 ('从五栋看一七路口',(153.7,86.43,16.34),(204.,88.19,17.14),22.5),
 ('一栋早餐街',(196.3,89.1,15.12),(198.08,77.24,15.419),16.8),
 ('临街炸鸡腿铺',(191.25,84.4,14.94),(191.25,77.39,14.94),23),
 ('可多便利店',(205.3,85.3,15.15),(204.3,77.7,14.91),28),
 ('热干面与炸串',(214.61,86.723,15.167),(218.7,77.911,15.263),21),
 ('一栋取件点',(238.5,86.9,15.37),(235,77.38,15.19),22),
 ('七栋对街早点铺',(186.06,86.937,15.138),(193.823,97.871,15.935),24),
 ('七栋入口',(210.438,87.548,15.138),(207.191,101.409,17.548),23),
 ('七栋与后塘',(201.346,245.479,96.7),(240.56,115.961,15.5),30),
 ('后场车库入口',(219.935,150.386,15.206),(220.061,133.1,13.028),28),
 ('八栋外廊',(305.239,76.825,24.622),(341.83,109.632,27.88),23),
 ('二栋东院',(387.45,44.19,16.294),(370.,44.76,17.33),22),
 ('美宜佳',(357.06,38.72,16.375),(360.31,32.39,16.24),21),
 ('校内超市',(365.52,47.88,16.284),(365.634,54.72,16.21),22),
 ('三栋入口',(408.468,37.633,16.36),(416.474,48.58,18.612),22),
 ('四栋咖啡和茶饮',(394.71,6.746,16.705),(399.074,-7.47,17.014),24),
 ('四栋驿站和快递柜',(435.12,12.09,16.7),(435.96,-1.23,16.91),18)],1):
 cam(f'宿舍区 {j:02} · {name}',eye,focus,lens).data.clip_start=.08
top=cam('宿舍区 24 · 正射俯视',(256.691609314312,39.8615235067712,105),(256.691609314312,39.8615235067712,0),ortho=854.937707502145)
top.rotation_euler=(0,0,0.3914698518721931)
sc['宿舍区机位']='集合 39 含 24 个静帧机位，楼群、早餐街、充电位和内院。24 号采用卫星核对图的正北方向。'
sc.camera=cams['lane']
sc.frame_set(1010)
sc.render.use_motion_blur=True
sc.render.motion_blur_shutter=.38
sc.cycles.use_animated_seed=False
sc.cycles.sample_clamp_direct=5.1
sc.cycles.sample_clamp_indirect=3.2
sc['时间线']='第109—1440帧为实拍式三维运镜。前108帧沿用已确认的 Codex 片头，题字和音轨在交付合成时叠入。'

for mat in bpy.data.materials:mat.cycles.emission_sampling='NONE'
sc['位置依据']='2024-04-23 World Imagery / Vantor，与学校航拍、规划总图对照。米制相对坐标，影像目估，非实测。'
sc['影片版本']='只用于校区横版摄影。机位采样源为 UTSZ-3D flight.js，画面资产均由咸宁工程生成。'
sc['金牛圆场中心']=(-181.,-406.,9.615)
sc['校正']='在教学中轴线上将红砖圆场沿负 Y 移动 66 m，保持台地高度，沿途道路、植被和地形缓接。'
sc['车辆数']=parked
sc.render.resolution_x=3840;sc.render.resolution_y=2160;sc.render.resolution_percentage=100
sc.render.fps=24;sc.render.fps_base=1
sc.render.use_file_extension=True
sc.render.image_settings.file_format='PNG'
sc.render.engine='CYCLES'
sc.cycles.samples=40;sc.cycles.use_denoising=True
sc.render.filepath='//校园光影预览/'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
target=here/'qa'/('set-'+sys.argv[-1]+'.blend')
assert not target.exists(),target
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
print('SAVED',target,len(sc.objects),len(bpy.data.materials),parked,flush=True)
