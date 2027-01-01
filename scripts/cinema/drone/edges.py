"""航拍远景。根据 ref/sat-campus.jpg 与 qa/地标校对.json 配准后描取，采用校园米制坐标。"""
group('41 · 校界外 | 航拍远景')
col['说明']='沿卫星影像补道路走向、塘岸及相邻体量。高度、灯位与立面仅作示意。'
vs,fs,ids,rounded=[],[],[],[]
clays=[bpy.data.materials[n] for n in json.loads((here.parent/'walk/layout.json').read_text('utf8'))['mats']]
grey,blue,dark=range(len(clays),len(clays)+3)
clays.extend(bpy.data.materials[n] for n in ('远景 · 灰瓦','远景 · 蓝灰压型板','片场 · 深蓝灰玻璃'))
def hill(x,y):return surface(x,y,'环境 · 轮廓外缓坡')
pts=np.empty((len(outer.vertices),3),'f')
outer.vertices.foreach_get('co',pts.ravel())
X,Y,Z=pts.T
clear=np.zeros(len(pts),bool)
shore=clear.copy()
new_plants.clear()
# 弯岸内削出水盆。环岸与林缘分别降坡，水面保持水平。
def basin(path,level):
 line=smooth(path,2,True)
 q=grid.reshape(-1,3)
 x,y,z=q.T
 lo=np.min(path,axis=0)-26;hi=np.max(path,axis=0)+26
 near=(x>lo[0])&(x<hi[0])&(y>lo[1])&(y<hi[1])
 u=np.r_[x[near],X];v=np.r_[y[near],Y]
 inside=np.zeros(len(u),bool);dist=np.full_like(u,1.e8)
 for (a,b),(c,d) in zip(line,line[1:]+line[:1]):
  dx,dy=c-a,d-b
  if dy:inside^=((v>b)!=(v>d))&(u<a+dx*(v-b)/dy)
  t=np.clip(((u-a)*dx+(v-b)*dy)/(dx*dx+dy*dy),0,1)
  dist=np.minimum(dist,(u-a-t*dx)**2+(v-b-t*dy)**2)
 r=np.where(inside,0,np.sqrt(dist))
 clear[:]|=r[-len(pts):]<3
 shore[:]|=(r[-len(pts):]>=3)&(r[-len(pts):]<25)
 r=r[:-len(pts)]
 h=level-.44+.94*smoothstep(r/6)
 z[near]=h+(z[near]-h)*smoothstep((r-6)/17)
 prism(line,level-.36,.36,37)
basin([(-547,-380),(-475,-389),(-427,-367),(-421,-424),(-387,-463),(-428,-540),(-470,-534),(-521,-557),(-570,-521),(-525,-471)],-.8)
basin([(74,320),(166,441),(291,406),(239,320),(154,325)],5.3)
basin([(256,346),(289,391),(410,357),(392,311),(317,314)],5.8)
basin([(398,391),(456,475),(501,434),(480,368)],6.4)
done('贺胜路西侧与北侧 · 沿岸塘面')
terrain.vertices.foreach_set('co',grid.ravel());terrain.update()
bpy.context.view_layer.update()
for j in np.flatnonzero(shore & (Z>-15)):Z[j]=hill(X[j],Y[j])-.25
outer.vertices.foreach_set('co',pts.ravel())
for x,y,z in pts[shore & (Z>-15)]:
 if y>300 or y<-382:
  plant(x,y,z,rng.choice((0,1,2,3)),rng.uniform(6.,10.7))
# 沿原模型的贺胜路两端、北侧干道与南门支路落地续接。
def road(path,w,lamp=0,join=False):
 line=smooth(path,2)
 prev=None;j=0
 for (a,b),(c,d) in zip(line,line[1:]):
  dx,dy=c-a,d-b
  length=math.hypot(dx,dy);i,k=-dy/length,dx/length
  t=np.clip(((X-a)*dx+(Y-b)*dy)/length**2,0,1)
  clear[:]|=(X-a-t*dx)**2+(Y-b-t*dy)**2<(w+3.7)**2
  n=math.ceil(length/5.8)
  for m in range(int(prev is not None),n+1):
   x,y=a+dx*m/n,b+dy*m/n
   h=max(hill(x,y),hill(x+i*w,y+k*w),hill(x-i*w,y-k*w))+.21
   if join:h=max(7.9,h)
   elif w==10.4:h=max(.176,h)
   if prev:
    u,v,g,p,q=prev
    def point(a):return (x+i*a,y+k*a,h)
    def last(a):return (u+p*a,v+q*a,g)
    quad(last(-w),point(-w),point(w),last(w),59)
    for s in (-1,1):
     bdr=w+min(w*.22,1.8)
     f=(x+i*s*bdr,y+k*s*bdr,h-.03)
     e=(u+p*s*bdr,v+q*s*bdr,g-.03)
     quad(last(s*w),point(s*w),f,e,47 if w>6 else grey)
     quad(e,f,(*f[:2],h-9),(*e[:2],g-9),grey)
     if w>=7:
      for l in ((.16,w-.4,w*.46) if j%2 else (.16,w-.4)):
       bar(last(s*l),point(s*l),.111,2 if l==.16 else 1,4)
    if lamp and j%lamp==2:
     s=1 if j%(2*lamp)==2 else -1
     pool(x+i*s*w*.52,y+k*s*w*.52,h+8.5,4.53,886,(1.,.631,.319))
    if j%2 and w>3 and -928<x<745 and -725<y<338:
     for s in (-1,1):
      tx=x+i*s*(w+4.7);ty=y+k*s*(w+4.7)
      if surface(tx,ty) is not None or hill(tx,ty)<-2:continue
      if w<10 and abs(tx+410+.138*(ty+116))<17:continue
      if not join and abs(ty-273+.129*tx)<15:continue
      if w>9 and min(abs(ty+139),abs(ty+726))<16:continue
      if rng.random()<.83:plant(tx,ty,hill(tx,ty)-.33,rng.choice((0,1,2,3)),rng.uniform(6.3,9.5))
   prev=x,y,h,i,k
   j+=1
road([(-410.42,-116.068),(-469.7,312),(-526,748),(-705,1237)],10.4,7)
road([(-367.42,-427.068),(-331,-725),(-307,-1140),(-242,-1690)],10.4,7)
road([(0,273),(-1040,407.16),(-1650,498)],11,0,True)
road([(-419,-139),(-583,-119),(-860,-96),(-1480,-68)],8,9)
road([(-1255,-633),(-604,-702),(-330,-726),(-83,-650),(194,-643),(550,-642),(759,-605)],10,8)
road([(752,847),(745,107),(756,-414),(768,-823),(795,-1300)],6)
road([(-84,-648),(-183,-583),(-303,-466)],3.3)
ring=[(155,-225),(257,-118),(356,-114),(397,-125),(431,-487),(416,-584),(332,-586),(102,-552)]
spine=[(262,-131),(251,-228),(260,-574)]
road(ring,4.6,9)
road(spine,3.3)
road([(255,-345),(433,-351),(752,-361)],3.8)
l=np.array(smooth(spine,2))[::-1]
r=np.array(smooth(ring,2))[10:23][::-1]
for y in (-193,-260,-325,-407,-475,-537):
 road([(float(np.interp(y,l[:,1],l[:,0])),y),(float(np.interp(y,r[:,1],r[:,0])),y)],2.43)
for x in (570,662,745):road([(x,-170),(x,-361)],2.4)
road([(575,-165),(753,-164)],2.4)
road([(573,-361),(584,-640)],3)
done('校外 · 贺胜路延伸与周边路网')
for j in range(10):
 y=-129-j*31
 pool(-410-.138*(y+116)+4*(-1)**j,y,8.9,5.1,912,(1.,.615,.268))
plant_mesh()
col.objects[-1].name='周界 · 塘岸和道路两侧树列'
# 清除原远景里同一区域的占位房，保留山脊后的旧屋群。
import bmesh
old=sc.objects['远景 · 起伏林地间的屋群']
bm=bmesh.new();bm.from_mesh(old.data)
remove=[]
for vert in bm.verts:
 x,y,z=old.matrix_world@vert.co
 if (x<0 and -200<y<50) or (370<x<920 and -530<y<-162) or (0<x<727 and 300<y<525):remove.append(vert)
bmesh.ops.delete(bm,geom=remove,context='VERTS')
bm.to_mesh(old.data);bm.free();old.data.update()
def block(x,y,w,d,floors,roof=grey):
 assert surface(x,y) is None,(x,y,'校外体量进入校界')
 clear[:]|=(abs(X-x)<w/2+4)&(abs(Y-y)<d/2+4)
 base=max(hill(x+i*w/2,y+k*d/2) for i in (-1,1)for k in (-1,1))+.07
 h=floors*3.47
 box(x,y,base-10,w+5,d+5,10,47)
 box(x,y,base,w,d,h,rng.choice((39,39,54,50)))
 box(x,y,base+h,w+1,d+1,.31,roof)
 if roof!=blue:
  border(x,y,w,d,base+h+.31,.55,.29,39)
  box(x+w*.21,y+.22*d,base+h+.31,5.6,4.8,2.75,39)
 for side in (-1,1):
  for n in range(floors):
   z=base+1.09+n*3.47
   for j in range(int(w/4.2)):
    box(x-w*.5+2.5+4.2*j,y+side*d*.5,z,2.55,.22,1.66,55 if rng.random()<.24 else dark)
   box(x+side*w*.5,y,z,.22,d*.57,1.5,dark)
for args in [(-513,-286,75,18,4),(-457,-284,26,21,3),(-443,-329,13,39,3),(-547,-59,80,14,3),(-542,-87,69,14,3),(-747,-14,89,18,5),(-749,22,82,21,5),(-749,58,90,17,5),(-294,-489,41,28,2,blue),(-253,-532,39,31,3,blue),(-219,-624,52,34,4),(315,-162,54,21,4),(362,-168,24,18,5),(320,-226,82,38,3),(326,-296,82,47,3),(320,-370,74,18,4),(332,-448,69,22,4),(335,-503,76,24,5),(518,-403,54,37,2,blue)]:
 block(*args)
for x in (615,705):
 for y in (-197,-235,-280,-318):block(x,y,66,17,6)
for x,y in [(-202,401),(-164,376),(-132,353),(-111,401),(-80,378),(553,438),(621,428),(586,404),(645,388)]:
 for j in (-1,1):block(x+j*9,y,14,16,rng.choice((2,3,4)))
done('卫星参照 · 校外街坊轮廓及屋顶')
# 校区东南侧另一片运动场只取可辨的轮廓。
cx,cy=671,-467
clear|=(abs(X-cx)<66)&(abs(Y-cy)<103)
h=max(hill(cx+i,cy+j) for i in (-45,0,45)for j in (-81,0,81))+.25
for r,z,m in [(57,h,47),(50,h+.06,53),(39,h+.12,61)]:
 p=[(cx+r*cos(i*pi/32),cy+j*47+r*sin(i*pi/32))for j in (-1,1)for i in range(0,j*33,j)]
 prism(p[:33][::-1]+p[33:],z-12,12,m)
for j in (-1,1):box(cx+j*53,cy,h,8,89,3,39)
for j in range(3):
 for i in range(4):
  x,y=456+i*30,-471-j*19
  z=hill(x,y)
  clear|=(abs(X-x)<16)&(abs(Y-y)<10)
  box(x,y,z-5,29,18,5.7,64)
  border(x,y,26,14,z+.72,.05,.15,1)
done('卫星参照 · 东南侧运动场远景')
enabled=np.empty(len(pts),bool)
outer.attributes['植点'].data.foreach_get('value',enabled)
outer.attributes['植点'].data.foreach_set('value',enabled & ~clear)
outer.update()
print('Exterior road and water clearance',int(clear.sum()),flush=True)
