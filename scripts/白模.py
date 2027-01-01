"""湖北商贸学院 · 咸宁校区 | Blender 4.5
运行 blender -b --factory-startup -P 白模.py
附加 -- 100 1 2 可按百分比输出指定机位。局部坐标以田径场中心为原点，单位米。
"""
import bpy, math, random, sys, time
from math import pi, sin, cos, atan2, sqrt, hypot, exp, radians
from mathutils import Vector, Matrix
from pathlib import Path
T=time.time()
if not bpy.app.background:
    raise RuntimeError('请从命令行用 -b 运行，避免清空当前未保存的文件。')
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='咸宁校区｜白模核对'
sc.unit_settings.system='METRIC'
sc.unit_settings.length_unit='METERS'
sc.unit_settings.scale_length=1
bpy.context.preferences.filepaths.save_version=0
rng=random.Random(508)
clays=[]
W,TR,GL,FR,SH,PA,GR,RD,LN,LA,FL,TRK,TREE,BARK,MT,BASE,BG=range(17)
for n,t in zip(['墙','檐口','窗洞','窗框','阴影缝','步道','地形','道路','场线','水面','草坪','跑道','树冠','枝干','栏杆','剖面','背景'],[.76,.91,.144,.45,.055,.601,.41,.248,.96,.19,.33,.182,.61,.266,.325,.56,.93]):
    m=bpy.data.materials.new('白模 · '+n)
    m.diffuse_color=(t*.988,t,t*1.014,1)
    m.roughness=.96
    m.use_nodes=True
    nodes=m.node_tree.nodes
    bs=nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=.97
    bs.inputs["Specular IOR Level"].default_value=.08
    ao=nodes.new("ShaderNodeAmbientOcclusion")
    ao.location=(-620,120)
    ao.samples=3
    ao.inputs["Color"].default_value=m.diffuse_color
    ao.inputs["Distance"].default_value=4.5
    m.node_tree.links.new(ao.outputs["Color"],bs.inputs["Base Color"])
    clays.append(m)
def group(name,hidden=False):
    global col
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
    col.hide_viewport=col.hide_render=hidden
    return col
vs=[]; fs=[]; ids=[]; rounded=[]
def finish(name,at=(0,0,0),angle=0,bevel=0):
    assert len(fs)==len(ids) and vs,name
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],fs)
    for m in clays: me.materials.append(m)
    me.polygons.foreach_set('material_index',ids)
    if rounded:
        mask=bytearray(len(ids))
        for u,v in rounded:mask[u:v]=bytes([1])*(v-u)
        me.polygons.foreach_set('use_smooth',mask)
        rounded.clear()
    me.update()
    ob=bpy.data.objects.new(name,me)
    col.objects.link(ob)
    if not angle and at==(0,0,0):
        p,q=ob.bound_box[0],ob.bound_box[6]
        at=((p[0]+q[0])/2,(p[1]+q[1])/2,p[2])
        me.transform(Matrix.Translation(-Vector(at)))
    ob.location=at; ob.rotation_euler.z=angle
    if bevel:
        mod=ob.modifiers.new('边角','BEVEL');mod.width=bevel;mod.segments=2;mod.harden_normals=True
    vs.clear();fs.clear();ids.clear()
    return ob
def face(f,m):
    fs.append(f);ids.append(m)
def quad(a,b,c,d,m):
    k=len(vs)
    if a==d or c==d:
        vs.extend((a,b,c));face((k,k+1,k+2),m)
    else:
        vs.extend((a,b,c,d));face((k,k+1,k+2,k+3),m)
def box(x,y,z,w,d,h,m=W,a=0):
    assert w>0 and d>0 and h>0,(x,y,z,w,d,h)
    k=len(vs);u=w*.5;v=d*.5
    if a:
        C,S=cos(a),sin(a)
        pts=[(x+i*C-j*S,y+i*S+j*C) for i,j in ((-u,-v),(u,-v),(u,v),(-u,v))]
    else: pts=((x-u,y-v),(x+u,y-v),(x+u,y+v),(x-u,y+v))
    vs.extend((i,j,t) for t in (z,z+h) for i,j in pts)
    fs.extend(((k+3,k+2,k+1,k),(k+4,k+5,k+6,k+7),(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)))
    ids.extend([m]*6)
def rect(x1,y1,x2,y2,z,h,m=W):box((x1+x2)/2,(y1+y2)/2,z,x2-x1,y2-y1,h,m)
def loop(x,y,r,seg=48,ry=None):
    return [(x+r*cos(i*2*pi/seg),y+(ry or r)*sin(i*2*pi/seg)) for i in range(seg)]
def prism(p,z,h,m=W):
    if sum(x*v-y*u for (x,y),(u,v) in zip(p,p[1:]+p[:1]))<0:p=p[::-1]
    k=len(vs);n=len(p)
    vs.extend((x,y,q) for q in (z,z+h) for x,y in p)
    face(tuple(range(k+n-1,k-1,-1)),m);face(tuple(range(k+n,k+n*2)),m)
    for i in range(n):
        j=(i+1)%n;face((k+i,k+j,k+n+j,k+n+i),m)
def cyl(x,y,z,r,h,m=W,n=16):prism(loop(x,y,r,n),z,h,m)
def bar(a,b,r,m=FR,seg=8,r2=None):
    v=Vector(b)-Vector(a)
    if v.length<1e-5:return
    u=v.orthogonal().normalized();w=v.normalized().cross(u)
    n=len(vs)
    ring=[u*cos(i*2*pi/seg)+w*sin(i*2*pi/seg) for i in range(seg)]
    vs.extend(tuple(Vector(p)+q*t) for p,t in ((a,r),(b,r if r2 is None else r2)) for q in ring)
    for i in range(seg):
        j=(i+1)%seg;face((n+i,n+j,n+j+seg,n+i+seg),m)
    face(tuple(range(n+seg-1,n-1,-1)),m);face(tuple(range(n+seg,n+2*seg)),m)
def rail(p,z,h=1.08,m=MT):
    for a,b in zip(p,p[1:]):
        l=hypot(a[0]-b[0],a[1]-b[1]);n=max(1,round(l/1.36))
        for t in (.25,.62,h):bar((*a,z+t),(*b,z+t),.034 if t<h else .055,m,6)
        for i in range(n+1):
            x=a[0]+(b[0]-a[0])*i/n;y=a[1]+(b[1]-a[1])*i/n
            box(x,y,z,.07,.07,h,m)
def border(x,y,w,d,z,h,t=.19,m=TR):
    for s in (-1,1):
        box(x,y+s*(d-t)/2,z,w,t,h,m);box(x+s*(w-t)/2,y,z,t,d-2*t,h,m)
def roof(x,y,z,w,d,r=.68):
    box(x,y,z-.16,w+.24,d+.24,.19,TR)
    box(x,y,z+.03,w-.25,d-.25,.055,PA)
    border(x,y,w,d,z+.03,r)
def stairs(x,y,z,w,d,h,n,ang=0):
    for i in range(n):
        t=(i+.5)*d/n
        box(x-sin(ang)*t,y+cos(ang)*t,z-.09,w,d/n+.018,h*(i+1)/n+.09,TR,ang)
def sign(txt,x,y,z,size,rot=0,font='simhei.ttf',mat=SH):
    f=bpy.data.curves.new(txt,'FONT');f.body=txt
    f.font=bpy.data.fonts.get(font) or bpy.data.fonts.load('C:/Windows/Fonts/'+font,check_existing=True)
    f.align_x='CENTER';f.align_y='CENTER';f.size=size;f.extrude=.042;f.bevel_depth=.009;f.bevel_resolution=1;f.resolution_u=5
    ob=bpy.data.objects.new(txt,f);col.objects.link(ob)
    ob.rotation_euler=(pi/2,0,rot);ob.location=(x,y,z);f.materials.append(clays[mat])
    bpy.context.view_layer.update()
    obj=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=bpy.data.meshes.new_from_object(obj)
    bpy.data.objects.remove(ob,do_unlink=True)
    ob=bpy.data.objects.new(txt.replace(chr(10),''),me);col.objects.link(ob)
    ob.rotation_euler=(pi/2,0,rot);ob.location=(x,y,z)
    bpy.data.curves.remove(f)
    return ob

# 每个立面以朝外一侧为基准，局部横向为 u，向室内为 v。
def facade(x,y,z,length,h,n,axis=0,style='窗',gap=None,door=False):
    C,S=cos(axis),sin(axis)
    def put(u,v,b,w,d,t,mat=W):
        box(x+u*C-v*S,y+u*S+v*C,z+b,w,d,t,mat,axis)
    step=length/n
    if style=='架空':
        for j in range(n+1):put(-length/2+j*step,.40,0,.68,.79,h)
        put(0,.31,h-.57,length,.62,.57)
        return
    curtain=style in ('幕','门','带')
    dorm=style in ('寝','新寝','廊')
    lo,top,part=(.76,.53,.25)
    if dorm:lo,top,part=(.45,.43,.18)
    if style=='窄':lo,top,part=(.57,.54,.39)
    if style=='宽':lo,top,part=(.62,.48,.15)
    if curtain:lo,top,part=(.12,.18,.027)
    if style=='带':lo,top,part=(.48,.29,.07)
    pier=step*part if gap is None else gap
    assert step>pier and h>lo+top
    put(0,.18,h-top,length,.36,top,TR if style in ('新寝','幕','门') else W)
    put(0,.275,0,length,.06,h-top,GL)
    if not door and style!='门':put(0,.17,0,length,.34,lo,W)
    if not curtain:
        put(0,.138,lo-.065,length,.40,.077,TR)
    for j in range(n+1):
        u=-length/2+j*step
        w=pier if 0<j<n else pier/2
        put(u+(pier/4 if j==0 else -pier/4 if j==n else 0),.12,0,w,.34,h-top,FR if curtain else W)
    for j in range(n):
        u=-length/2+(j+.5)*step
        entry=style=='门' or (door and j==(n-1)//2)
        b=.04 if entry else lo
        if door and not entry:put(u,.17,0,step-pier,.34,lo)
        dx=step-pier
        if dorm:
            put(u+dx*.32,.098,b,dx*.13,.29,h-b-top,TR if style=='新寝' else W)
            if style=='新寝':
                put(u-dx*.29,.185,b,.047,.112,h-top-b,FR)
                put(u+dx*.091,.185,b,.047,.112,h-top-b,FR)
                put(u+dx*.42,.068,b,.16,.25,h-top-b,FR)
                for t in range(5):put(u-dx*(.42-.14*t),-.042,b+.5,.026,.048,.34,MT)
            put(u-dx*.096,.202,b,.063,.089,h-top-b,FR)
            put(u-dx*.12,.06,b,dx*.75,.12,.50,MT)
            for t in (.66,.82):put(u-dx*.12,-.03,b+t,dx*.77,.054,.044,FR)
            if style=='廊':
                put(u,-.41,-.02,step,.94,.18,TR)
                put(u,-.83,.12,step,.14,.55,W)
                put(u,-.83,.72,step,.08,.09,FR)
                put(u,-.83,1.03,step,.08,.07,FR)
        else:
            parts=max(2,round(dx/1.16)) if not curtain else (2 if entry else max(1,round(dx/1.55)))
            for t in range(1,parts):put(u+dx*(t/parts-.5),.185,b,.069,.135,h-b-top,FR)
            if entry:
                for t in (-1,1):put(u+t*.12,.086,.90,.042,.15,.65,TR)
        put(u,.177,h-top-min(.57,h*.24),dx,.125,.074,FR)
        if curtain and h>3.05:put(u,.17,1.10,dx,.13,.062,FR)
def block(x,y,z,w,d,h,f,n,style='窗',short=0,entry=True,pilot=0,flat=True):
    dh=h/f
    if pilot:box(x,y,z,w*.58,d*.47,dh,GL)
    box(x,y,z+dh*pilot,w-.62,d-.62,h-dh*pilot-.07,W)
    for i in range(f):
        b=z+dh*i;st=style if isinstance(style,str) else style[i]
        if i<pilot:st='架空'
        for j in range(4):
            num=n if j%2==0 else short
            dep=d if j%2==0 else w
            leng=w if j%2==0 else d
            a=j*pi/2
            xx=x+sin(a)*dep/2;yy=y-cos(a)*dep/2
            if num:facade(xx,yy,b,leng,dh,num if st!='架空' else max(2,num//2),a,st if j%2==0 or st=='架空' else '窗',door=i==0 and j==0 and entry)
            elif st!='架空':box(xx-sin(a)*.16,yy+cos(a)*.16,b,.33,leng,dh,W)
        if st in ('寝','新寝','廊','带','幕','宽'):border(x,y,w+.23,d+.23,b+dh-.14,.14,.26,TR)
    if flat:roof(x,y,z+h,w,d)
def headhouse(x,y,z,w=6,d=5,h=2.8):
    box(x,y,z,w,d,h,W);box(x,y,z+h,w+.4,d+.4,.18,TR)
    box(x,y-d/2-.025,z+.04,1.25,.08,min(2.12,h-.1),GL)
    for j in range(5):box(x+w*.24,y-d/2-.06,z+h*.5+j*min(.135,h*.096),w*.21,.13,.069,MT)


# 校园基底。相对高程由两段台阶、台地和山坡估算，球场、楼群及湖面保持水平。
group('01 · 地形与水系')
left=[(-618,-87),(-423,-338),(-112,-381),(-105,-328),(-57,-335),(-47,-252),(7,-260),(14,-197),(104,-214),(120,-212),(140,-203),(150,-202),(170,-207),(200,-216),(235,-228),(263,-241),(276,-249),(283,-272),(291,-282)]
right=[(-618,56),(-501,56),(-500,111),(-206,110),(-78,318),(-76,515),(94,511),(95,775),(141,773),(149,710),(160,633),(173,540),(180,480),(190,400),(202,381),(208,340),(210,274),(218,235),(224,200),(229,160),(231,100),(242,62),(245,0),(252,-21),(256,-60),(257,-113),(263,-152),(273,-180),(280,-220),(286,-260),(291,-282)]
def at_y(poly,y):
    for (a,x),(b,w) in zip(poly,poly[1:]):
        if a<=y<=b:return x+(w-x)*(y-a)/(b-a)
    raise ValueError(y)
def sm(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)
pads=[(-91,20,37,35,10.55,17),(-155,4,10.5,12.71,16.53,7),(-172,39,10.1,8.1,15.8,6),(-218,-288,18,18,4.15,10),(275,177,43,29,14.4,11),
      (-282,-341,23,22,0,8),(-181,-340,17,17,5.2,9),(-332,-216,13,66,0,6),
      (-257,-422,47,43,0,14),(-292,-151,13.2,28,4.91,7),
      (-182,-187,24,4,5.2,3),(-66,-131,17,35,8.4,5),(114,-119,38,45,8.4,9),
      (-113,-463,5,5,17.3,15),(-45,-538,27,40,8.4,7)]
def garden(y):
    return 5.54+.225*sum(max(0,min(12,y-t)) for t in (-186,-168))
def el(x,y):
    east=sm((x+107)/34)
    north=sm((y+93)/(24+9*sm((x-55)/27)))
    west=sm((x+323)/(49+11*sm((y+200)/70)))
    z=(5.2+5.4*sm((y+186)/39))*west
    z*=1-(1-sm((x+260)/70))*sm((-y-245)/74)
    z=z*(1-east)+(8.4+3*north)*east
    z+=1.6*sm((x-168)/18)+1.4*sm((x-270)/17)
    z+=2.0*sm((y-98)/24)*sm((75-x)/65)
    if y>78 or x<-53 and y>-103:
        z+=sm((y+100)/65)*sm((x+280)/60)*max(sm((y-78)/67),sm((-x-53)/56))*(16*exp(-((x+105)/91)**2-((y-146)/82)**2)+10*exp(-((x+115)/62)**2-((y-6)/64)**2)+10*exp(-((x-38)/76)**2-((y-196)/45)**2))
    if -618<=y<-395 and x<-24:
        z+=sm((-y-395)/60)*sm((-x-24)/68)*sm((y+579)/63)*sm((x-at_y(left,y)-15)/66)*13*exp(-((x+122)/85)**2-((y+476)/68)**2)
    if -310<x<-225 and -318<y<-237:z+=1.8*sin((x+310)*pi/85)*sin((y+318)*pi/81)
    if x<-205 and y<-370:z*=1-sm((-y-370)/32)*sm((-x-205)/41)
    for a,b,w,d,h,f in pads:
        dx=abs(x-a)-w
        if dx<f:
            dy=abs(y-b)-d
            if dy<f:z+=(h-z)*(1-sm(max(dx,dy)/f))
    # 反打镜头及总图中，行车道与食堂前坪齐平，高差留在文体中心前的草坡。
    if 74<x<169 and -84<y<-44:
        weight=sm((x-74)/17)*sm((169-x)/15)*sm((y+84)/9)*sm((-44-y)/2)
        z+=(8.4+3*sm((y+57.4)/10.6)-z)*weight
    if x<-239 and -155<y<-83:
        # 依环路拐弯铺开落差，限制道路穿过挡墙时的起伏
        slope=max(0,min(10.6,.123*(x+328)+.075*(y+134)))
        z+=(slope-z)*sm((y+155)/27)*sm((-83-y)/16)*sm((-239-x)/13)
    if x<-221 and -100<y<-13:
        grade=max(2.76,min(10.6,3.16+.105*(x+320)))
        z+=(grade-z)*sm((y+100)/16)*sm((-13-y)/31)*sm((-221-x)/18)
    if y<-464 and -127<x<-21:
        z+=(8.4-z)*sm((-464-y)/32)*sm((x+127)/37)*sm((-21-x)/13)
    if -192<y<-144 and abs(x+180)<28:
        z+=(garden(y)-.28-z)*sm((28-abs(x+180))/4)*sm((y+192)/4)*sm((-144-y)/5)
    return z
def smooth(p,cycles=2,closed=False):
    for _ in range(cycles):
        line=[] if closed else [p[0]]
        for (x,y),(u,v) in zip(p,p[1:]+(p[:1] if closed else [])):
            line.extend(((.75*x+.25*u,.75*y+.25*v),(.25*x+.75*u,.25*y+.75*v)))
        p=line if closed else line+[p[-1]]
    return p
def route(p,width,m=PA,dz=.18,curve=2,level=None):
    path=smooth(p,curve)
    line=[]
    for a,b in zip(path,path[1:]):
        n=1+int(math.dist(a,b)/1.7)
        line.extend(((a[0]+(b[0]-a[0])*i/n),(a[1]+(b[1]-a[1])*i/n)) for i in range(n))
    line.append(path[-1])
    prev=None
    for i,(x,y) in enumerate(line):
        ax,ay=line[max(i-1,0)];bx,by=line[min(i+1,len(line)-1)]
        t=atan2(by-ay,bx-ax)
        row=[]
        for j in range(1+math.ceil(width/2)):
            v=width*(j/math.ceil(width/2)-.5)
            xx,yy=x-sin(t)*v,y+cos(t)*v
            row.append((xx,yy,(el(xx,yy) if level==None else level)+dz))
        if (not prev or i==len(line)-1) and width>.63:
            for a,b in zip(row,row[1:]):
                quad(a,b,(b[0],b[1],b[2]-.45),(a[0],a[1],a[2]-.45),m)
        if prev:
            for a,b,c,d in zip(prev,prev[1:],row,row[1:]):quad(a,c,d,b,m)
            for a,b in ([(row[0],prev[0]),(prev[-1],row[-1])] if width>.63 else []):
                quad(a,b,(b[0],b[1],b[2]-.45),(a[0],a[1],a[2]-.45),m)
        prev=row
def lake(name,outline,z):
    pts=smooth(outline,3,True)
    prism(pts,z-.12,.18,LA)
    route(pts+[pts[0]],.8,PA,.14,0,z)
    finish(name)
# 沿红线分行构网，使场地保留不规则边界
ymin,ymax=left[0][0],left[-1][0]
ys=sorted(set(range(ymin,ymax,2))|{i for i,_ in left+right}|{ymax-1})
for a,b in zip(ys[:-1],ys[1:]):
    # 校界转角附近平缓过渡，避免长三角形跨过坡脚
    n=math.ceil(max(abs(at_y(p,a)-at_y(p,b)) for p in (left,right))/(8 if b-a<=1 else 3))
    ys.extend(a+(b-a)*t/n for t in range(1,n))
ys.sort()
plan_area=sum(at_y(right,y+.5)-at_y(left,y+.5) for y in range(ymin,ymax))
assert abs(plan_area/484368.09-1)<.02
sc['用地轮廓估算 ㎡']=plan_area
prev=None
for y in ys[:-1]:
    x0=at_y(left,y);x1=at_y(right,y)
    row=[]
    # 固定列距，只裁掉边界外的格点。两端点数不同时用三角面补齐。
    xs=range(math.ceil((x0+.19)/1.65),math.floor((x1-.19)/1.65)+1)
    for x in [x0]+[k*1.65 for k in xs]+[x1]:
        row.append(len(vs));vs.append((x,y,el(x,y)))
    if prev:
        i=j=0
        while i+1<len(prev) or j+1<len(row):
            u=vs[prev[i+1]][0] if i+1<len(prev) else math.inf
            v=vs[row[j+1]][0] if j+1<len(row) else math.inf
            if abs(u-v)<.001:
                face((prev[i],prev[i+1],row[j+1],row[j]),GR);i+=1;j+=1
            elif u<v:
                face((prev[i],prev[i+1],row[j]),GR);i+=1
            else:
                face((prev[i],row[j+1],row[j]),GR);j+=1
        for i in (0,-1):
            a,b=vs[prev[i]],vs[row[i]]
            if i==0:a,b=b,a
            quad(a,(*a[:2],-7),(*b[:2],-7),b,BASE)
    else:quad(vs[row[0]],(x0,y,-7),(x1,y,-7),vs[row[-1]],BASE)
    prev=row
tip=(left[-1][1],left[-1][0],el(left[-1][1],left[-1][0]))
for p,q in zip(row,row[1:]):
    k=len(vs);vs.append(tip);face((p,q,k),GR)
for a,b in [(vs[row[-1]],tip),(tip,vs[row[0]])]:
    quad(a,(*a[:2],-7),(*b[:2],-7),b,BASE)
finish('卧龙山 · 校园台地')
box(0,0,-7.6,18000,18000,.6,BG)
finish('展台背景')
lake('天鹅湖',[(-299,-399),(-284,-380),(-245,-381),(-220,-400),(-216,-425),(-238,-449),(-266,-468),(-286,-458),(-305,-437)],.19)
prism(loop(-258,-419,8,26,13),.22,.42,GR);finish('天鹅湖心岛')
moon=[(-125,31),(-115,48),(-84,53),(-59,51),(-58,26),(-59,-15),(-70,8),(-85,22),(-117,20)]
lake('月牙湖',moon,10.8)
lake('瀑布水池',[(-234,-296),(-233,-285),(-225,-280),(-218,-281),(-215,-273),(-207,-276),(-205,-298),(-214,-305)],4.4)
prism([(-205,-296),(-205,-280)]+[(-205-11*sin(j*pi/22),-288+8*cos(j*pi/22)) for j in range(1,22)],4.2,1.48,LA)
box(-205,-288,4.2,1.69,16,5.8,FR)
box(-205.94,-288,5.62,.28,15.9,4.19,LA)
box(-205,-288,9.98,2.03,16.28,.19,TR)
for j in range(38):
    box(-206.1,-295.66+.414*j,5.65,.05,.032,4.1,FR)
for j in range(22):
    a=j*pi/22;b=(j+1)*pi/22
    bar((-205-11*sin(a),-288+8*cos(a),5.67),(-205-11*sin(b),-288+8*cos(b),5.67),.16,FR)
finish('跌水景墙')
lake('宿舍后塘',[(232,167),(239,198),(279,207),(314,180),(301,149),(255,146)],14.62)
# 园路和主要干道
group('02 · 车行与步行')
roads=[]
def road(p,w=7,curve=2):
    roads.append((smooth(p,curve),w))
    route(p,w+3.6,PA,.17,curve)
    route(p,w,RD,.223+len(roads)*.002,curve)
road([(-347.2,-342.98),(-317,-339.1),(-306,-338),(-294,-339),(-282,-341)],12,1)
road([(-280,-338),(-288,-306),(-300,-293),(-310,-282),(-313,-245),(-316,-206),(-330,-150),(-312,-115),(-283,-102),(-236,-108),(-180,-100),(-130,-109),(-80,-100),(-58,-96),(57,-94),(74,-85),(69,-38),(66,40),(66,90),(66,152)],7)
road([(-282,-208.6),(-262,-206),(-242,-204),(-178,-204),(-86,-202),(-78,-190),(-78,-111),(-70,-97)],7)
road([(-285,-348),(-296,-372),(-314,-391),(-309,-429),(-273,-461),(-206,-507),(-123,-575),(-81,-590),(-80,-532),(-78,-491),(-53,-475),(-16,-459),(98,-420),(104,-405),(104,-294)],7)
road([(-284,-340),(-268,-287),(-249,-254),(-213,-229),(-184,-226),(-125,-244),(-70,-235),(-20,-214),(24,-179),(44,-169),(148,-169),(159,-157),(159,-108),(160,-68),(180,-6),(180,45),(163,87),(69,87)],8)
road([(-181,-341),(-184,-370),(-203,-398),(-158,-420),(-90,-398),(-15,-402)],5)
road([(-14,-213),(-14,-294),(-14,-457),(-14,-591)],8)
road([(-15,-294),(104.3,-294),(104.3,-215),(104.3,-202),(112,-195),(130,-183),(133,-168)],6,1)
road([(-84,-590),(45,-590),(49,-578),(49,-480),(37,-452)],6)
road([(-84,-583),(-84,-615)],8)
for y in (-549,-509):road([(-14,y),(49,y)],5.6,0)
road([(69,-91),(82,-76),(103,-64),(127,-62.56),(146,-60.9),(160,-56),(166,-42)],6)
road([(66,56),(78,82),(96,87),(163,86),(178,87),(218,86),(277,85),(325,85),(496,85),(505,73),(506,5),(505,-70),(404,-70),(378,-49),(376,-14),(394,8),(498,7)],6)
road([(174,7),(398,7),(403,51),(401,83)],6)
road([(275,7),(282,43),(277,86)],6)
road([(175,84),(178,122),(179,174),(224,174),(232,136),(287,136),(304,136),(306,158),(378,158),(380,87)],6)
road([(300,85),(300,136)],6)
road([(65,164),(78,170),(173,170)],6)
road([(378,87),(503,87)],6)
road([(-300,-291),(-267,-298),(-244,-311),(-240,-342)],4)
road([(-278,-340),(-250,-342),(-221,-342),(-184,-341)],5)
road([(-266,-206.46),(-298,-210.6),(-324,-214)],8.2,0)
# 连接食堂西侧与篮球场的弯道。依校方 VR 航拍及总图的 8 米标注。
foodroad=[(70,-80),(65,-94),(63.5,-112),(59.8,-133),(52,-152),(39,-171)]
road(foodroad,8,3)
for i in range(7):
    x=-314+i*5.7
    route([(v,-214+.129*(v+324)) for v in (x,x+2.84)],.134,LN,.332,0)
for i in (-1,1):
    route([(-317,-213.1+i*3.98),(-273,-207.39+i*3.98)],.126,LN,.318,0)
for y in (-228,-292):
    for i in range(12):route([(-184+i*.9,y-1.7),(-184+i*.9,y+1.7)],.41,LN,.32,0)
for x,y,r,z in [(-282,-341,20,0),(-181,-340,16,5.2)]:
    cyl(x,y,z+.08,r,.20,PA,64)
    if x==-282:
        cyl(x,y,z+.27,15,.05,RD,64);cyl(x,y,z+.32,9,.20,TR,64);cyl(x,y,z+.52,8.7,.11,GR,64)
    else:box(x,y,z+.28,5,3,.7,FR);box(x,y,z+.98,4,2,1.1,TR)
for r in (22,24,26,28,30):
    p=[(-282+r*cos(t*.065),-341+r*sin(t*.065)) for t in range(-14,15)]
    route(p,2.02,TR,.23+(.084*(r-22)),0)
for p,w in [
    ([(-181,-339),(-182,-222),(-181,-185)],6.6),
    ([(-178,-341),(-26,-341),(-1,-341)],5.6),
    ([(-177,-348),(-210,-391),(-233,-375),(-272,-372),(-301,-392),(-298,-447),(-259,-475),(-225,-450),(-201,-432),(-210,-390)],3),
    ([(-203,-280),(-214,-270),(-239,-275),(-256,-306),(-260,-339)],2),
    ([(-179,-298),(-215,-305),(-236,-302),(-246,-284),(-234,-264),(-200,-260),(-179,-275)],2),
    ([(-79,-99),(-66,-60),(-54,63),(-63,84),(-117,76),(-126.8,46),(-127,32),(-126.4,24),(-116,9),(-79,4),(-55,-49)],3.7),
    ([(-213,-103),(-216,-43),(-193,-2),(-190,43),(-188,60),(-165,69),(-128,55),(-112,86),(-113,124),(-79,154),(-45,126),(-14,157),(67,170)],4.4),
    ([(-53,91),(-67,134),(-119,171),(-139,205),(-126,227),(-61,222),(-36,195),(-6,188),(23,167),(20,116),(48,91),(70,93)],3),
    ([(-184.59,59.81),(-177,84),(-189,139),(-205,163),(-183,218),(-151,232),(-122,224)],3.6),
    ([(-141,-411),(-136,-450),(-91,-459),(-79,-489),(-101,-521),(-122,-504),(-157,-499),(-166,-463),(-119,-471),(-110,-432),(-64,-414)],2.8),
    ([(161,-160),(220,-131),(282,-89),(379,-38)],3.7),
    ([(58,-67),(58,79)],4.3),
    ([(-74,-586),(-25,-586),(-21,-480)],3.2),
    ([(-300,-200),(-299,-133),(-332,-144)],3.4)]:
    route(p,w,PA,.29,3)
finish('路网 · 环路与登山步道')
def lot(x,y,n,rot=0,z=None):
    for i in range(n+1):
        a=x+2.6*i*cos(rot);b=y+2.6*i*sin(rot)
        box(a,b,(el(a,b) if z==None else z)+.36,.085,5.25,.023,LN,rot)
for x in (-263,-156):
    rect(x-2,-216,x+56,-194,5.19,.32,PA)
    for y in (-211,-198):lot(x,y,20,z=5.2)
for x,y,n,z in [(2,-302,23,8.4),(-65,-607,40,8.4),(201,12,20,13.0),(327,12,22,14.4),(418,12,24,14.4)]:
    rect(x-1,y-3,x+n*2.6+1,y+3,z+.17,.14,RD);lot(x,y,n,z=z)
for y in (-74,-66,-58):
    route([(-319,y),(-253,y)],6.0,PA,.18,0)
    for j in range(25):
        x=-317+j*2.6
        box(x,y,el(x,y)+.19,.089,5.13,.032,LN)
route([(-322,-132),(-321,-105),(-321,-86),(-318,-80),(-258,-80)],4.5,PA,.31,2)
finish('停车位与教学广场')



group('03 · 教学楼｜双内院')
# 中央入口南北轴。台阶前沿至后排台地约高 5.4 米。
AX=-180
for side in (-1,1):
    name='西' if side<0 else '东'
    x=AX+side*52.6
    y=-179
    z=5.54
    # 首层柱廊，上部通窗与三层窄窗带
    box(x,y,z,42.6,7.8,3.24,GL)
    for v in (-188.5,-180,-170):
        for j in range(11):box(x+(j-5)*5.1,v,z,.72,.79,3.47)
    facade(x,-183.24,z,42.6,3.22,12,style='幕',door=True)
    box(x,y,z+3.19,51.7,20.2,.32,TR)
    box(x,y,z+3.37,50.68,19.29,18.60)
    facade(x,-189,z+3.41,51.2,3.45,10,style='宽',gap=.87)
    fx=x+2.45*side
    for j in range(3):
        facade(fx,-189,z+6.86+j*3.69,46.3,3.69,18,style='窄',gap=1.07)
        facade(x,-169,z+6.86+j*3.69,51.2,3.69,10,pi,'宽')
    facade(x,-189,z+17.93,51.2,4.05,10,style='带')
    for j in range(11):
        a=x+(j-5)*5.08
        box(a,-189.24,z+17.95,.24,.53,4.41,TR)
        bar((a,-189.13,z+21.21),(a,-189.9,z+21.97),.069,MT)
    for j in range(9):
        for k in range(4):
            box(fx+(j-4)*46.3/9,-189.08,z+6.76+3.69*k,.98,.24,.14,TR)
    box(x,-189.2,z+17.78,51.8,.52,.19,TR)
    box(x,-189.25,z+22.02,52.4,1.3,.24,TR)
    for j in range(3):facade(x-23.17*side,-189.36,z+6.82+3.7*j,4.93,3.70,4,style='幕')
    for j in (1,-1):
        a=pi/2*j
        for k in range(5):
            facade(x+j*25.68,y,z+3.37+k*3.72,20,3.72,4,a,'带' if k==4 else '宽')
        box(x+j*25.68,-178,z,1.1,6.1,22.4)
    roof(x,y,z+22.0,51.6,20,.48)
    headhouse(x+17.4*side,y+3,z+22.45,5.8,4.8,2.35)
    finish('教学楼 · '+name+'前翼｜架空层与窗带')
    x=AX+side*54.8
    block(x,-136.4,10.61,58.5,11.9,23.24,6,11,'宽',3)
    for j in (-1,1):
        a=x+j*24.9
        box(a,-136.4,10.4,5.3,13,25.33)
        for k in range(6):
            facade(a,-143.32,11.03+3.83*k,2.54,3.83,1,style='宽')
        box(a,-136.4,35.73,5.8,13.6,.26,TR)
        box(a,-143,34.7,2.7,.16,.54,GL)
    for j in range(12):box(x+(j-5.5)*4.81,-142.52,14.38,.49,.41,18.89)
    box(AX+side*26.7,-120.8,9.9,33.3,19.2,4.5)
    facade(AX+side*26.7,-110.86,10.61,33.3,3.79,8,pi,'宽')
    roof(AX+side*26.7,-120.8,14.4,33.3,19.2,.4)
    finish('教学楼 · '+name+'后翼｜六层')
    # 两端楼梯及开放连廊
    for u in (31.8,80.5):
        a=AX+side*u
        for k in range(5):
            b=9.09+k*3.66
            box(a,-155.8,b,5.1,28.4,.33,TR)
            if k<4:
                box(a,-155.8,b+.29,4.95,28,.84)
                for j in (-1,1):
                    box(a+j*2.42,-155.8,b+1.21,.14,28,.13,FR)
        for t in range(6):
            for j in (-1,1):box(a+j*2.28,-168+t*5.04,5.24,.47,.62,18.8)
        box(a,-167.6,5.16,5.85,6.6,23.3)
        box(a,-167.6,28.46,6.15,7,.24,TR)
        for i in range(5):
            facade(a,-171.24,8.87+3.77*i,4.2,3.76,3,style='幕')
            if u<40:
                bx=a-side*3.55
                box(bx,-165.8,9.0+i*3.69,2.3,4.1,.17,TR)
                rail([(bx-side*1.09,-163.8),(bx-side*1.09,-167.8),(bx+side*1.08,-167.8)],9.17+i*3.69,.94)
    block(AX+side*87,-155.5,5.14,10.8,32.4,10.5,2,3,'宽',7)
    for j in range(6):
        box(AX+side*53,-165+3.52*j,5.25,37.2,3.55,3.18+.55*j,PA)
    finish('教学楼 · '+name+'内院｜连廊与楼梯塔')
# 主楼弧形雨棚和通高玻璃格栅
x=AX
box(x,-135.6,10.52,52.0,11.65,19.64)
for i in range(5):
    b=10.65+i*3.91
    for s in (-1,1):
        facade(x+s*15.6,-141.8,b,20.9,3.91,7 if i<4 else 5,style='窄' if i<4 else '幕')
        for j in range(3):
            box(x+s*(5.3+j*4.92),-143.5,b,.64,3.8,3.95)
        box(x+s*10.1,-143.45,b,10.6,3.7,.38,TR)
        if i<4:box(x+s*10.1,-145.32,b,10.6,.24,.94)
    facade(x,-129.7,b,52.1,3.91,14,pi,'宽')
    facade(x,-146.1,b,8.45,3.92,9 if i else 4,style='幕' if i else '门')
    for j in range(1,5):box(x,-146.06,b+j*.78,8.5,.16,.055,FR)
    if i==0:
        for v in (-2.45,0,2.45):
            for s in (-1,1):box(x+v+s*.09,-146.3,b+1.05,.042,.25,.71,TR)
        box(x,-146.32,b+3.05,9.1,.9,.41,FR)
    box(x,-143.75,b,8.4,4.0,.37,MT)
roof(x,-135.6,30.16,52.5,12.4)
for s in (-1,1):
    for u in (4.55,9.65):
        box(x+u*s,-144.25,10.53,.98,4.59,21.68 if u<6 else 19.52)
    for j in (0,1,2):
        box(x+s*(16+j*4.6),-141.8,10.7,.44,.87,15.30)
for y in (-150,-146,-142,-138,-134):
    for i in range(20):
        a=-12+i*1.2;b=a+1.2
        bar((x+a,y,33.9-.016*a*a),(x+b,y,33.9-.016*b*b),.284,FR,10)
for a in (-12,-9.4,-4.55,0,4.55,9.4,12):
    box(x+a,-142,33.8-.016*a*a,.23,16.4,.245,FR)
    if abs(a) in (9.4,4.55):
        for y in (-146,-138):box(x+a,y,30.12,.36,.46,3.73-.016*a*a,MT)
finish('教学楼 · 主入口｜五榀弧形钢架与幕墙')
# 主轴挡台及两列台阶
for j in range(2):
    y=-186+j*18;b=5.54+j*2.7
    for s in (-1,1):
        stairs(AX+s*4.41,y,b,6.76,12,2.7,18)
        box(AX+s*4.41,y+15,b-.22,6.76,6,2.92,PA)
        for y1,y2 in ((y,y+12),(y+12,y+18)):
            lx,rx=sorted([AX+s*7.94,AX+s*24.5])
            h1=garden(y1)+.045;h2=garden(y2)+.045
            quad((lx,y1,h1),(rx,y1,h1),(rx,y2,h2),(lx,y2,h2),FL)
            for t in (lx,rx):
                quad((t,y1,h1),(t,y2,h2),(t,y2,h2-.84),(t,y1,h1-.84),PA)
            if y1==y:
                quad((lx,y1,h1),(lx,y1,h1-.55),(rx,y1,h1-.55),(rx,y1,h1),PA)
        for u in (.94,7.92):
            xx=AX+u*s
            quad((xx,y,b-.48),(xx,y+12,b+2.25),(xx,y+12,b+2.91),(xx,y,b+.21),TR)
            bar((xx,y,b+.18),(xx,y+12,b+2.88),.117,TR,8)
            bar((xx,y+12,b+2.88),(xx,y+18,b+2.88),.117,TR,8)
    for m,u in ((W,.87),(GR,.85)):
        h=.31 if m==W else .36
        quad((AX-u,y,b+h),(AX+u,y,b+h),(AX+u,y+12,b+2.7+h),(AX-u,y+12,b+2.7+h),m)
        for xx in (AX-u,AX+u):
            quad((xx,y,b-.34),(xx,y+12,b+2.36),(xx,y+12,b+2.7+h),(xx,y,b+h),m)
    box(AX,y,b-.22,1.88,.22,.58,TR)
    box(AX,y+15,b-.24,2.08,6,2.94,PA)
box(AX,-148,10.37,28,5,.57,PA)
box(AX,-190,4.88,17,8,.66,PA)
box(AX,-194.5,4.98,17,1.1,.55,PA)
finish('教学广场 · 两段中轴台阶与花台')



group('04 · 正门与校训广场')
G=(-316,-337,.26)
A=-pi/2+.124
def local(p,a,x,y,z):return p[0]+x*cos(a)-y*sin(a),p[1]+y*cos(a)+x*sin(a),p[2]+z
# 两向交叠的门架与竖向玻璃塔
box(0,0,-.20,36,8,.24,PA)
box(-15.6,.68,0,2.95,3.28,8.5)
box(13.41,.4,0,7.86,3.52,9.15)
box(-.74,.15,6.63,29.6,2.4,1.58)
box(.94,.15,6.45,21.1,3.20,.20,TR)
box(-6.6,.1,.02,2.37,9.2,11.86)
box(-6.6,.37,10.42,2.37,15.34,1.49)
box(-6.6,7.1,0,2.37,1.72,10.5)
for i in range(9):
    box(-6.6,-4.68,i*1.49,1.73,.22,1.49,GL)
    box(-6.6,-4.81,i*1.49,1.75,.12,.048,MT)
box(-6.6,-4.82,0,.048,.085,13.42,MT)
for i in range(12):box(-6.6,-6.38+1.22*i,11.92,1.7,1.17,1.57,GL)
for s in (-1,1):
    box(-6.6+s*.81,.36,13.46,.12,14.9,.1,FR)
    for j in range(13):box(-6.6+s*.82,-6.98+1.22*j,11.87,.09,.085,1.69,FR)
box(-11.55,-.49,0,3.64,5.9,4,TR)
facade(-11.55,-3.86,.16,3,3.72,2,style='门')
facade(-9.4,-.42,.11,4.91,3.8,3,pi/2,'宽')
for i in range(7):box(-14.45+(i+.5)*1.29,1.9,0,.09,.1,3,MT)
for u in (-3.92,8.33):
    box(u,1.0,0,.35,.36,1.34,MT)
    box(u+(2.48 if u<0 else -2.48),1,1.13,4.96,.13,.13,FR)
    box(u,2,0,1.68,3.62,.14,TR)
    box(u,2.5,.07,.14,.14,3.1,FR)
    box(u,2,3.14,2.6,4.1,.17,TR)
for j in range(13):box(-4.1+j,-6.47,.01,.45,4.85,.023,LN)
for u in (-7.92,11.03):
    box(u,-5,.02,1.25,1.31,.67,TR)
    box(u,-5,.69,.96,1.06,.17,FR)
    box(u,-5,.86,1.14,1.2,.14,TR)
for i in range(8):cyl(-14.4+i*3.62,.24,6.36,.154,.19,MT,12)
for i in range(2):box(-6.6+(i-.5)*1.86,-4.68,.02,.26,.43,13.53,TR)
for i in range(2):box(-6.6,-4.87,4.3+i*4.6,1.72,.12,.072,FR)
box(8.22,-1.35,.08,1.77,2.81,2.72,TR)
facade(8.22,-3.04,.61,1.6,2.15,2,style='幕')
for j in range(2):
    facade(7.22+j*2.0,-1.36,.74,2.61,2.05,3,-pi/2+j*pi,style='幕')
box(8.22,-1.35,2.8,2.21,3.27,.2,FR)
for u in (-3.92,7):
    box(u,-1.86,0,.41,.39,1.38,FR)
    for j in range(11):box(u,-1.86,1.38+.34*j,.125,.111,.34,TR if j%2 else MT)
finish('贺胜路正门 · 门架门房',G,A,.043)
sign('湖  北  商  贸  学  院',*local(G,A,1.95,-1.163,7.46),1.23,A,'simkai.ttf')
M=(-282,-341,.63)
# 正面留平整题字面，后侧随石顶逐层收分
base=[(-4.84,.02),(-4.91,.59),(-4.72,1.07),(-4.29,1.53),(-3.67,1.68),(-3.19,1.71),(-2.93,1.65),(-2.28,1.78),(-1.71,1.84),(-1.03,1.78),(-.44,1.84),(.38,1.95),(1.01,1.88),(1.63,1.96),(2.52,2.03),(3.02,2.07),(3.54,1.9),(4.15,1.67),(4.57,1.37),(4.86,.91),(4.93,.13),(4.79,-.06)]
n=len(base)
for i,(u,v,h) in enumerate(((.947,-1.07,.902),(1,-.85,1),(.98,.44,.995),(.82,1.03,.76))):
    vs.extend((x*u,v+(.05*sin(j*3) if i else 0),z*h) for j,(x,z) in enumerate(base))
    if i:
        for j in range(n):
            k=i*n+j;l=i*n+(j+1)%n
            face((k-n,l-n,l,k),W)
face(tuple(reversed(range(n))),W)
face(tuple(range(n*3,n*4)),W)
finish('校训石 · 自然轮廓',M,A,.046)
for j,(cn,en) in enumerate(zip(('梦想','行动','智慧','快乐'),('Dream','Action','Wisdom','Happiness'))):
    xx=-3.12+j*2.001+(j==3)*.31
    sign(cn,*local(M,A,xx,-1.079,1.082),.80,A,'simkai.ttf')
    sign(en,*local(M,A,xx,-1.081,.506),.34,A,'arialbd.ttf',MT)
for s in (-1,1):
    for k in range(11):
        x=-345.65+2.54*k
        box(x,-339+.128*(x+316)+s*6.03,.19,2.86,.22,.12,TR,.124)
    for i in range(10):
        v=16.5+3.45*i
        x=-317.8-.128*s*v;y=-337+s*v
        box(x,y,el(x,y)-.3,.64,.61,2.84,W,.128)
        box(x,y,el(x,y)+2.49,.76,.77,.16,TR,.128)
        if i<9:
            box(x-.215*s,y+1.71*s,.04,.55,3.5,.43,W,.128)
            for t in (.64,1.91):box(x-.215*s,y+1.71*s,t,.108,3.5,.095,MT,.128)
            for j in range(1,16):box(x-.0275*j*s,y+.214*j*s,.41,.066,.066,1.68,MT,.128)
for i in range(9):
    x,y=-331.5+4.45*cos(.2+i*.17),-317.5+5.75*sin(.2+i*.17)
    cyl(x,y,-.18,.087,.39,MT)
box(-331,-315,.12,.52,9.8,1.14,W,-.345)
for s in (-1,1):box(-331+s*1.62,-315+s*4.53,.04,.77,.77,1.73,TR,-.345)
finish('入口路沿与围墙')
sign('湖北商贸学院',-331.32,-315,.85,.68,-pi/2-.345,'simkai.ttf')
group('05 · 圆顶楼与附属场地')
C=(-332,-215,.22);R=pi/2+.128
def arch(x,y,z,r,h):
    box(x,y,z,2*r,.12,h,GL)
    for i in range(20):
        a=i*pi/20;b=(i+1)*pi/20
        u=r*cos(a);v=r*cos(b)
        quad((x,y-.06,z+h),(x+u,y-.06,z+h+r*sin(a)),(x+v,y-.06,z+h+r*sin(b)),(x,y-.06,z+h),GL)
        bar((x+u,y-.17,z+h+r*sin(a)),(x+v,y-.17,z+h+r*sin(b)),.105,TR,6)
    for t in (-1,1):box(x+t*r,y-.12,z,.19,.21,h+.04,TR)
    for t in (-.5,0,.5):box(x+r*t,y-.11,z,.066,.106,h+r*sqrt(1-t*t),MT)
    for t in (.48,.96):box(x,y-.11,z+h*t,2*r,.12,.081,FR)
for s in (-1,1):
    block(51*s,0,.0,84,14.6,8.49,2,18,'宽',3)
    block(85*s,-.74,.0,12.8,20.1,8.86,2,3,'幕',4)
    box(51*s,0,8.63,84.1,15.4,.30,TR)
    for j in range(6):box((11.2+j*4.32)*s,-7.51,0,.58,.66,8.63,TR)
    facade(20.7*s,-7.78,4.24,21.9,4.22,6,style='幕')
    box(21*s,-7.77,4.11,22.4,.55,.3,TR)
    box(21*s,-7.68,8.33,22.7,1.21,.39,TR)
box(0,0,0,19.3,21.7,12.31)
for i in (-1,1):
    box(0,i*11.28,0,20.2,2.43,.23,TR)
    box(0,i*11.01,10.96,19.7,.87,.66,TR)
for j in (-1,1):
    box(j*.83,-11.17,.25,1.56,.15,2.73,MT)
    for v in (-1,1):box(j*.83+v*.4,-11.26,.35,.73,.1,2.51,GL)
    box(.17*j,-11.42,.94,.038,.21,.71,TR)
box(0,-11.13,2.99,3.73,1.13,.17,TR)
for s in (-1,1):
    if s==-1:
        for i in range(6):box(0,0,11.84+i*.24,19.6+i*.23,22+i*.24,.19,TR if i%2==0 else FR)
    for u in (-8.6,-2.77,2.77,8.6):
        cyl(u,s*11.33,0,.46,11.78,TR,18)
        for z in (0,.31,11.21,11.57):box(u,s*11.33,z,1.13,1.16,.27,TR)
    for u in (-5.7,0,5.7):arch(u,s*10.99,.24,2.05 if not u else 2.35,6.04 if u else 6.96)
for z,r,h in ((13,8.2,.32),(13.32,7.8,.27),(16.25,8.21,.33),(16.59,7.95,.29),(19.11,5.68,.22)):
    cyl(0,0,z,r,h,TR,56)
for z,r,h,n in ((13.52,7.6,2.85,32),(16.85,5.31,2.43,24)):
    cyl(0,0,z,r-.56,h,GL,48)
    for x,y in loop(0,0,r,n):cyl(x,y,z,.22,h,TR,10)
for i in range(15):
    a=i*pi/30;b=a+pi/30
    p=loop(0,0,5.53*cos(a),48);q=loop(0,0,max(.02,5.53*cos(b)),48)
    for j in range(48):
        z=19.25+4.22*sin(a);t=19.25+4.22*sin(b)
        quad((*p[j-1],z),(*p[j],z),(*q[j],t),(*q[j-1],t),W)
        if j%3==0:bar((*p[j],z),(*q[j],t),.067,TR,5)
cyl(0,0,23.45,.49,.37);cyl(0,0,23.8,.103,1.4,MT)
finish('圆顶楼 · 柱廊拱窗与双层鼓座',C,R)

rect(-305,-179,-280,-126,4.18,.91,FL)
for i in range(3):box(-304.5+i*.63,-153,5.1,.35,49,.07,LN)
for y in (-177,-162,-147,-132):
    box(-303.78,y,5.14,1.74,.11,.064,TR)
for j in range(8):
    box(-283.7,-169+j*4.55,5.09,3.41,.098,.062,TR)
finish('附属活动场')


group('06 · 图书馆及实训楼')
# U 形北院、两处架空连桥、南侧斜翼
def podium(x1,y1,x2,y2,z,deep=1.15):
    rect(x1,y1,x2,y2,z-deep,deep,PA)
    border((x2+x1)/2,(y2+y1)/2,x2-x1,y2-y1,z,.11,.36,TR)
def wing(x1,y1,x2,y2,z,h,f,n,st='宽',short=3,**kw):
    block((x1+x2)/2,(y1+y2)/2,z,x2-x1,y2-y1,h,f,n,st,short,**kw)
z=8.78
plinth=[(-6,-454.2),(97,-419),(97,-305),(-6,-305)]
prism(plinth,z-1.23,1.23,PA)
for p,q in zip(plinth,plinth[1:]+plinth[:1]):
    bar((*p,z),(*q,z),.128,TR,6)
finish('图书馆与实训楼 · 室外地台')
styles=['幕','窗','宽','宽','宽','带']
wing(2,-332,92,-307,z,23.7,6,18,styles,6)
wing(2,-380,35,-332,z,23.7,6,7,styles,10)
wing(60,-379,92,-332,z,23.7,6,6,styles,10)
for x,y,w,d in [(47.5,-375,25.1,10.1),(78,-387,14.1,16.3)]:
    block(x,y,z+7.9,w,d,15.8,4,6,'幕',3)
    for s in (-1,1):box(x+s*(w/2-1.2),y,z,.93,d,8)
for k in range(3):
    for y,l,n in ((-325.16,28.66,9),(-362.58,30.42,10)):
        facade(.58,y,z+7.9+k*3.95,l,3.95,n,-pi/2,'窄',gap=1.83)
    facade(1.07,-343.6,z+7.9+k*3.95,8.27,3.95,5,-pi/2,'幕')
    for y in (-308.88,-340.18,-347.42,-378.83):
        box(1.31,y,z+7.9+k*3.95,1.54,2.99,3.95,W)
    for y in (-321,-365):
        box(.458,y,z+7.9+k*3.95,.43,1.77,3.95,TR)
    for u in (24,70):
        facade(u,-305.49,z+7.9+k*3.95,27,3.95,4,pi,'宽',gap=1.47)
        for j in range(4):
            box(u+(j-1.5)*6.75,-305.71,z+9.83+k*3.95,5.34,.27,.11,FR)
        for v in range(4):box(u+10.125-v*6.75,-306.51,z+7.9+k*3.95,.22,.26,3.81,TR)
    facade(47,-306.64,z+7.9+k*3.95,19,3.95,9,pi,'窄')
for t in (6.25,87.75):
    box(t,-306.29,z+7.88,8.59,1.78,11.92,W)
for t in (24,70):
    for u in (-13.5,13.5):box(t+u,-306.04,z+7.92,.96,1.41,11.82,W)
    for m in (7.85,19.73):box(t,-306.05,z+m,28.27,1.77,.147,TR)
    for k in (0,1):facade(t,-306.55,z+3.94*k,29.3,3.94,9,pi,'窄',gap=1.73)
for y in (-325.16,-362.58):
    for m in (7.85,19.73):box(1.21,y,z+m,1.81,30.72,.15,TR)
box(46.9,-306.7,z+22.33,91.4,1.16,2.09,W)
box(1.43,-343.7,z+22.33,1.34,73.84,2.09,W)
for x,y,w,d in [(18.4,-356,33,48),(47,-319.5,90,25),(76,-355.5,32,47)]:
    border(x,y,w+1,d+1,z+22.12,2.16,.65,W)
    border(x,y,w+1.6,d+1.6,z+24.20,.22,.9,TR)
for a in (12,78):headhouse(a,-323,z+23.88,9,6)
for a in (4,90):box(a,-306.45,z+2,3.6,1.2,21.66)
for j in range(10):box(47+(j-4.5)*2.11,-306.53,z+.03,.71,1.22,19.43,FR)
facade(47,-306.7,z+19.78,23.8,2.51,14,pi,'幕')
for i in range(2):
    u=-348.52+(i-.5)*7.6
    box(-.17,u,z,1.18,.87,7.34,TR)
    box(.2,-348.52+(i-.5)*15.5,z,1.12,.92,7.81,TR)
for s in (-1,1):
    for j in range(2):facade(.78,-348.52+s*18.8,z+j*3.92,21.6,3.92,8,-pi/2,'窄')
    for i in range(4):box(1.35,-348.52+s*(10.5+i*5.42),z,.84,.92,7.81,TR)
facade(.26,-348.52,z,15,7.7,10,-pi/2,'幕')
for t in (-3.28,3.28):box(-.33,-348.52+t,z,.88,.31,3.22,TR)
facade(-.52,-348.52,z,6.3,3,4,-pi/2,'门')
box(-.66,-348.52,z+3.02,1.81,7.08,.44,MT)
for i in range(3):box(.34,-348.52,z+7.23+i*.27,2.2,19,.2,MT)
for t in (.62,-.62):box(-.76,-348.52+t,z+.95,.24,.057,.78,TR)
for y in (-354.7,-342.3):
    box(-3.88,y,8.67,2.48,2.14,.41,TR)
    box(-3.88,y,9.08,2.1,1.85,.08,GR)
stairs(-5.1,-348.52,8.52,14,3,.28,2,-pi/2)
finish('图书馆 · 北院六层｜底部两层架空连桥')
sign('图 书 馆',-1.63,-346.02,z+3.24,.36,-pi/2,'simkai.ttf',TR)
sign('实\n训\n楼',5.61,-305.31,z+16.18,1.22,pi,'simhei.ttf',MT)
# 依据总图把西翼和斜翼连成一个轮廓，避免相交墙面穿过同一扇窗。
outline=[(2,-449),(92,-415),(92,-395),(70,-395),(15,-415),(15,-380),(2,-380)]
prism(outline,z,23.56,W)
prism(outline,z+23.56,.15,PA)
for i,(p,q) in enumerate(zip(outline,outline[1:]+outline[:1])):
    axis=atan2(q[1]-p[1],q[0]-p[0])
    length=math.dist(p,q)
    x0=(p[0]+q[0])/2+.37*sin(axis);y0=(p[1]+q[1])/2-.37*cos(axis)
    if i!=5:
        n=[27,5,6,13,8,0,16][i]
        for f in range(6):
            st=('幕','窗','窄','窄','窄','带')[f] if i in (0,6) else styles[f]
            facade(x0,y0,z+3.95*f,length,3.95,n,axis,st,door=f==0 and i in (0,3,6))
        for h in (7.9,19.75):
            box(x0,y0,z+h-.13,length+.23,.48,.21,TR,axis)
        box(x0,y0,z+22.18,length+.42,.63,2.15,W,axis)
        box(x0,y0,z+24.27,length+.78,.89,.19,TR,axis)
    box(*p,z,.87,.87,24.35,W)
    if i in (0,6):
        box(x0+.87*sin(axis),y0-.87*cos(axis),z+3.54,7.74,2.72,.32,TR,axis)
        for t in (-1,1):
            box(x0+3.25*t*cos(axis)+1.86*sin(axis),y0+3.25*t*sin(axis)-1.86*cos(axis),z,.34,.34,3.56,FR,axis)
headhouse(70,-410,z+23.8,7.6,5.1,2.42)
wing(15,-393,24,-380,z,11.85,3,2,'幕',3)
finish('实训楼 · 连续斜翼与南院')
group('07 · 文体中心')
z=11.68
podium(84,-46,161,56,z,1.3)
finish('文体中心 · 室外地台')
box(123,5.3,z,49,77.9,9.51,TR)
for j in (-1,1):
    facade(123,5.3+39.31*j,z,48.9,8.95,13,pi if j==1 else 0,'幕')
    facade(123+j*24.91,5.3,z,77.65,9.15,18,pi*j/2,'幕')
    box(123,5.3+j*38.34,z+8.84,50,3.41,.49,TR)
    rail([(98.4,5.3+j*40),(147.6,5.3+j*40)],z+9.31)
box(123,5.3,z+9.48,52,79,11.32)
roof(123,5.3,z+20.8,52.2,79.2,.79)
for i in range(17):
    box(123,5.3+(i-8)*4.41,z+20.99,49,.14,.12,TR)
for i in range(5):
    for x in (114,132):
        box(x,5.3+(i-2)*5.84,z+21.17,9,2.66,.38,FR)
        border(x,5.3+(i-2)*5.84,9,2.66,z+21.55,.15,.18,TR)
for s in (-1,1):
    x=123+s*26.25
    box(x,5.3,z+11.61,1.0,51.1,9.38,FR)
    for i in range(7):
        y=5.3+(i-3)*6.77
        for j in range(7): box(x+.58*s,y+(j-3)*.64,z+15.4,.39,.36,2.19,GL)
    for i in (-1,1):
        box(x+s*.62,5.3+i*25.8,z+13,1.2,4.66,8.17,GL)
        for j in range(7):box(x+s*1.28,5.3+i*25.8+(j-3)*.67,z+13,.18,.075,8.06,FR)
        for j in range(3):box(x+.38*s,5.3+i*33.2,z+11.62+3.04*j,.13,1.55,1.58,GL)
    y=5.3+s*39.86
    if s>0:
        facade(123,y,z+10.43,32,8.32,14,pi,'幕')
        for k in range(36):box(123+(k-17.5)*.97,y+.37,z+9.88,.21,.54,9.66,TR)
# 由食堂回望的文体中心上部。实拍可辨凹口、玻璃竖梃和两侧短窗。
box(123,-34.38,z+9.54,36.6,.213,7.84,GL)
box(123,-34.53,z+13.898,36.6,.127,.888,FR)
for k in range(25):
    box(104.7+1.525*k,-34.619,z+9.54,.089,.2,7.82,MT)
box(123,-34.81,z+17.34,52,1.362,3.401,W)
for k in range(4):box(123,-34.615-.234*k,z+17.13,36.7,.109,.245,FR)
for s in (-1,1):
    x=123+s*22.15
    box(x,-34.81,z+9.48,7.702,1.362,7.87,W)
    for u in (-.412,.412):
        box(x+u,-35.521,z+11.54,.545,.095,5.115,GL)
        for i in range(5):box(x+u,-35.578,z+11.537+i*1.267,.59,.087,.064,FR)
    for h in (11.65,14.04):box(x-2.56*s,-35.538,z+h,.771,.114,1.35,GL)
    box(123+s*4.277,-34.861,z+9.51,.237,.735,3.782,MT)
box(123,-34.862,z+13.117,8.79,.756,.346,MT)
box(123,-35.169,z+9.482,52.16,1.036,.263,TR)
for s in (-1,1):
    box(123+26.55*s,5.3,z+2.9,2.47,45,7.52,TR)
    for j in range(5):
        y=5.3+(j-2)*7.66
        facade(123+28.19*s,y,z+3.24,6.68,6.52,4,s*pi/2,'幕')
        if j in (1,2,3):facade(123+28.52*s,y,z+3.24,5.78,3.26,4,s*pi/2,'门')
    for j in range(6):box(123+28.3*s,5.3+(j-2.5)*7.66,z+3.2,1.83,1.04,6.97,TR)
    box(123+28.22*s,5.3,z+9.65,1.6,45.33,.82,TR)
    for i in range(4):
        box(123+29.05*s,5.3,z+9.76+i*.19,.18,45.33,.065,FR)
    for u in (-1,1):
        for i in range(4):
            box(123+29.21*s,5.3+u*20.9,z+3.33+i*1.51,.17,3.93,.057,FR)
    stairs(123+s*42,5.3,z-.08,45,13.8,3.37,21,pi/2*s)
    for i in (-1,1):stairs(123+16*i,5.3+s*49,z-.1,13,8.2,1.8,12,pi if s==1 else 0)
finish('文体中心 · 体育馆与礼堂｜五开间门廊')
sign('文\n体\n中\n心',96.91,35.5,z+16.89,1.72,-pi/2,'simhei.ttf',SH)
# 食堂。在总图 13.8 m 标注内收口，屋顶设备单独计。局部 +y 指向文体中心。
group('07A · 食堂｜三层弧厅、天井与退台')
z=9.08
H=13.8
levels=(0,4.55,8.9,13.05)
# 球场侧，实拍可见的六、八、六格，两道实柱和左右封边。
offsets=[13.4]+[11-5.96*i/6 for i in range(7)]+[4.42-8.84*i/8 for i in range(9)]+[-5.04-5.96*i/6 for i in range(7)]+[-13.4]
arcpts=[(81.48+1.92*(t/13.4)**2,-120.9+t) for t in offsets]
# 分段楼板在天井留空，西侧弧厅和入口转角连续。
front=[(98.1,-94.4),(90.7,-94.4),(90.7,-104.2),(85.9,-104.2),(85.9,-107.5)]+arcpts+[(86,-134.3),(86,-137.4),(90.8,-137.4),(90.8,-147.3),(98.1,-147.3)]
for i,h in enumerate(levels[1:]):
    b=z+levels[i];dh=h-levels[i]
    gap=[(98.1,-116.29),(89.26,-116.29),(89.26,-112.36),(98.1,-112.36)] if i==0 else []
    floorline=front if i==0 else front[:4]+[(86,-137.4)]+front[-3:]
    prism(floorline+gap,z+h-.31,.31,PA if i==2 else W)
    for bounds in [(98.1,-147.3,106.28,-124.99),(98.1,-116.81,106.28,-94.4),(106.28,-147.3,120.9,-94.4),(120.9,-154.6,128.45,-94.4),
                   (128.45,-113.1,135.8,-94.4),(128.45,-154.6,135.8,-121.8),
                   (135.8,-124.4,146.5,-94.4)]:
        rect(*bounds,z+h-.31,.31,PA if i==2 else W)
    for x,y,w,n,a in [(118.6,-94.4,55.8,12,pi),(146.5,-109.4,30,7,pi/2),
                     (141.15,-124.4,10.7,2,0),(135.8,-139.5,30.2,6,pi/2),
                     (128.35,-154.6,14.9,3,0),(105.85,-147.3,30.1,6,0),(120.9,-150.95,7.3,2,-pi/2)]:
        if i==0 and y==-94.4:
            # 门厅通向主体，两侧门店各有独立后墙。
            facade(124.65,y,b,4.42,dh,2,pi,'门')
            facade(114.68,y,b,15.48,dh,5,pi,'宽')
            facade(103.7,y,b,6.48,dh,3,pi,'幕',door=True)
        else:facade(x,y,b,w,dh,n,a,'带' if i==1 else '宽',door=i==0 and a==0)
    for x,y,w,a in [(128.45,-117.45,8.7,pi/2),(135.8,-117.45,8.7,-pi/2),
                    (132.125,-113.1,7.35,0),(132.125,-121.8,7.35,pi)]:
        facade(x,y,b,w,dh,3,a,'幕')
    if i<2:
        for k,(p,q) in enumerate(zip(arcpts,arcpts[1:])):
            a=atan2(q[1]-p[1],q[0]-p[0])
            x=(p[0]+q[0])/2;y=(p[1]+q[1])/2;w=math.dist(p,q)+.009
            def strip(dz,t,d,ofs,m):
                box(x-sin(a)*ofs,y+cos(a)*ofs,b+dz,w,d,t,m,a)
            if k in (0,7,16,23):
                strip(0,4.95 if i else dh,.76,.34,W)
                if not i:strip(0,.32,.83,.32,FR)
            elif i or not 8<=k<16:
                top=4.94 if i else 4.14
                strip(.15,top-.15,.077,.24,GL)
                strip(0,.21,.62,.26,W if i else FR)
                for h in ((.19,1.74,3.32,4.89) if i else (.16,2.74,3.48,4.07)):
                    strip(h,.074,.19,.125,MT)
                for px,py in [p,q]:
                    box(px+.117,py,b+.16,.064,.216,top-.1,MT,a)
            if i:
                strip(4.92,1.45,.76,.29,FR)
                strip(6.37,.05,.83,.32,FR)
                strip(4.884,.05,.79,.31,FR)
                strip(-.39,.59,.83,.29,FR)
                strip(.14,.055,.866,.29,PA)
    else:
        # 退入顶梁后的玻璃与横向空隙，保持侧面封边。
        facade(89.08,-120.8,b,33.2,dh,5,-pi/2,'带',gap=.18)
        for y in (-137.23,-104.37):box(87.6,y,b,3.42,.34,dh,W)
        for y in (-110.84,-117.48,-124.12,-130.76):
            box(86.25,y,b,.51,.26,3.74,W)
            box(87.67,y,b+2.35,3.1,.237,.31,FR)
# 明确正面的两块实墙、通高竖窗、顶梁及内侧窗洞。
for x1,x2,y1,y2,side in [(85.9,90.7,-104.2,-94.4,1),(86,90.8,-147.3,-137.4,-1)]:
    mid=(y1+y2)/2
    y0=y2 if side>0 else y1
    yslot=mid-3.9*side
    for i,h in enumerate(levels[1:]):
        b=z+levels[i];dh=h-levels[i]
        rect(x1+.08,y1+.025,x2,y2-.025,z+h-.31,.31,PA if i==2 else W)
        facade(x2-.69,y0,b,1.38,dh,1,pi if side>0 else 0,'幕')
        box(x1+1.71,y0-.22*side,b,3.43,.44,dh,W)
        box(x2-1.47,y0+.02*side,b,.18,.29,dh,TR)
        if i==0 and side<0:box(x1-.01,mid+.94*side,b,.19,7.98,.48,PA)
        facade(x1+.05,yslot,b,1.87,dh,1,-pi/2,'幕')
        box(x1+.365,mid+.94*side,b,.79,7.98,dh,W)
        box(x1+.06,yslot+side*.93,b,.5,.27,dh,W)
        box(x1+.34,yslot-side*.94,b,.75,.23,dh,W)
    box(x1+.37,mid,z+13.05,.74,y2-y1,.68,W)
    box(x1+.33,mid,z+13.73,.86,y2-y1,.07,TR)
    box(x1+.39,yslot,z+11.09,.8,2.04,2.01,W)
    box(x1+2.41,y0-.11*side,z+13.05,4.85,.22,.68,W)
    box(x1+2.41,y0-.11*side,z+13.73,4.97,.34,.07,TR)
    box(x1+.26,mid-2.96*side,z+4.55,.37,.13,6.55,TR)
    # 两道伸出窗带的竖向薄片
    box(85.69,-120.8+side*9.96,z+8.72,.79,.17,3.96,TR)
    box(85.26,-120.8+side*9.96,z+8.72,.16,.19,4.02,TR)
box(86.24,-120.8,z+11.63,.79,33.44,2.1,W)
box(86.17,-120.8,z+13.73,.96,33.44,.07,TR)
box(86.28,-120.8,z+11.58,.86,33.37,.068,TR)
# 门框与两侧楼梯间之间的侧窗
for j in range(2):
    b=z+levels[j];dh=levels[j+1]-levels[j]
    for y,n in [(-105.85,3.3),(-135.85,3.1)]:
        facade(86,y,b,n,dh,1,-pi/2,'幕',door=not j and y<-120)
    for y,a in [(-107.5,pi),(-134.3,0)]:facade(84.7,y,b,2.6,dh,1,a,'幕')
for x,y,w,d in [(108.6,-94.4,35.8,.24),(136.4,-94.4,20.2,.24),(146.45,-109.4,.24,30),
              (141.15,-124.4,10.9,.24),(135.8,-139.5,.24,30.3),(128.35,-154.6,15,.24),
              (120.9,-150.95,.24,7.3),(105.85,-147.3,30.2,.24)]:
    box(x,y,z+13.05,w,d,.67,W);box(x,y,z+13.72,w+.11,d+.11,.08,TR)
border(132.125,-117.45,7.58,8.93,z+13.05,.75,.18)
ob=finish('食堂 · 三层餐厅与两层弧厅')
ob['公示高度 m']=H;ob['地上层数']=3
for t,s in zip('食堂',(1,-1)):
    sign(t,81.395,-120.9+s*1.015,z+10.19,1.176,-pi/2-.024*s,'msyhbd.ttc',TR)
# 北侧两层及一层附翼，南侧后勤出入口和卸货平台
wing(135.8,-154.6,146.5,-124.4,z,4.47,1,3,'宽',6)
wing(90.8,-154.6,120.9,-147.3,z,8.85,2,6,'带',2)
# 靠文体中心的附翼。上部窗扇参照 2023 年实拍，退台高度按总图保留。
rect(90.7,-94.4,120.9,-87,z+8.62,.28,PA)
border(105.8,-90.7,30.2,7.4,z+8.9,.44,.23,W)
rect(120.9,-94.4,141.4,-87,z+4.24,.31,PA)
border(131.15,-90.7,20.5,7.4,z+4.55,.48,.23,W)
for x,b,h,a in [(90.7,0,4.55,-pi/2),(90.7,4.55,4.35,-pi/2),(120.9,4.55,4.35,pi/2),(141.4,0,4.55,pi/2)]:
    facade(x,-90.7,z+b,7.4,h,2,a,'宽')
for h,t in [(4.52,.17),(5.21,.217),(7.325,.229),(8.09,.86)]:
    box(105.8,-86.95,z+h,30.24,.45,t,W)
box(105.8,-86.9,z+8.91,30.53,.76,.14,TR)
box(105.8,-87.11,z+4.69,30.14,.1,3.92,GL)
dx=30.2/12
for j in range(13):
    x=90.7+dx*j
    box(x,-86.93,z+4.54,.293,.52,4.38,W)
    if j==12:break
    for h in (4.69,5.18,5.43,6.756,7.29,7.543,8.054):
        box(x+dx/2,-86.91,z+h,dx,.17,.055,MT)
    for h in (4.69,7.552):box(x+dx/2,-86.91,z+h,.054,.16,.53,MT)
    for t in (1,2):box(x+.13+t*(dx-.26)/3,-86.9,z+5.44,.056,.14,1.887,MT)
    for k in (0,2):
        if (3*j+k)%7 in (1,2,4,5):continue
        # 侧铰外开，轴在窗框边缘，上亮与下部短窗固定。
        u=x+.15 if not k else x+dx-.15
        a=radians(39+10*((j+k)%4))
        d=.735*cos(a)*(1-k);v=.735*sin(a)
        q=[(u,-86.83,z+5.46),(u+d,-86.83+v,z+5.46),(u+d,-86.83+v,z+6.78),(u,-86.83,z+6.78)]
        quad(*q,GL)
        for p,r in zip(q,q[1:]+q[:1]):bar(p,r,.033,MT,6)
        bar((u+d*.87,-86.83+v*.87,z+5.56),(u+d*1.25,-86.887,z+5.56),.014,FR)
box(105.8,-90.7,z+4.32,30.2,7.4,.23,TR)
for x,w in ((105.8,30.2),(131.15,20.5)):
    box(x,-86.92,z+4.03,w,.49,.42,W)
    box(x,-86.854,z+4.45,w,.65,.074,W)
for x in (90.86,100.6,112.8,115.5,118.2,120.9,128,132.4,137.8,141.26):
    box(x,-86.98,z,.32,.5,4.19,W)
    box(x,-86.97,z,.37,.55,.29,FR)
for x in (114.15,116.85,119.55):
    facade(x,-87,z,2.54,4.08,1,pi,'幕',gap=.107)
    box(x,-86.94,z+2.88,2.55,.18,.076,MT)
    box(x,-86.94,z+.14,.067,.18,3.76,MT)
x=90.7+dx
cyl(x,-86.651,z+4.028,.057,5.24,TR)
for j in range(4):box(x,-86.656,z+4.736+1.37*j,.148,.213,.049,FR)
bar((x,-86.651,z+9.261),(x,-87.12,z+9.306),.058,TR)
# 侧窗外的竖向排风管与抱箍
cyl(120.95,-86.46,z+.36,.23,9.73,FR,24)
for j in range(8):
    cyl(120.95,-86.46,z+.67+1.29*j,.251,.06,TR,24)
    box(120.95,-86.82,z+.64+1.29*j,.16,.47,.09,MT)
bar((120.95,-86.46,z+.38),(120.95,-87.3,z+.38),.23,FR,24)
cyl(120.95,-86.46,z+10.17,.36,.095,FR,24)
for x in (120.77,121.13):cyl(x,-86.46,z+10.08,.02,.11,MT)
for x,w in [(110,9.4),(127,3.9)]:
    box(x,-155.8,z+3.47,w+1.7,3,.24,TR)
    for s in (-1,1):box(x+s*w/2,-156.9,z,.24,.24,3.48,FR)
    stairs(x,-158,z-.42,w,1.65,.42,3)
finish('食堂 · 北侧退台及南侧后勤门厅')
# 门窗只做灰度透光，保留门后走道和门店内部的进深。
WIN=len(clays)
pane=bpy.data.materials.new('白模 · 门窗透光')
pane.diffuse_color=(.29,.29,.29,.24)
pane.use_nodes=True
ns=pane.node_tree.nodes
bs=ns['Principled BSDF']
bs.inputs['Base Color'].default_value=(.105,.112,.124,1)
bs.inputs['Roughness'].default_value=.28
tr=ns.new('ShaderNodeBsdfTransparent')
tr.inputs[0].default_value=(.82,.84,.86,1)
mix=ns.new('ShaderNodeMixShader')
mix.inputs[0].default_value=.88
tr.location=(-250,-390);mix.location=(110,260);ns['Material Output'].location=(325,260)
for src,dest in [(bs.outputs[0],mix.inputs[1]),(tr.outputs[0],mix.inputs[2]),(mix.outputs[0],ns['Material Output'].inputs[0])]:
    pane.node_tree.links.new(src,dest)
clays.append(pane)
def double_door(x,y,w,h=2.54,angle=0,sticker=False):
    # 双扇向外开启，铰链处为轴，门把和贴条随扇转动。
    d=w/2-.038
    for s in (-1,1):
        a=s*angle
        def leaf(u,v,t):
            return (x+s*(d-u*cos(a))-v*sin(a),y-u*sin(angle)+v*cos(a),t)
        box(*leaf(d/2,0,.077),d-.043,.025,h-.13,WIN,a)
        for u in (.022,d-.022):box(*leaf(u,0,.016),.048,.089,h-.012,MT,a)
        for t in (.024,h-.07):box(*leaf(d/2,0,t),d,.09,.075,MT,a)
        if sticker:
            bar(leaf(d/2,-.038,1.36),leaf(d/2,-.023,1.36),.171,TR,8)
            for t in (1.32,1.38):box(*leaf(d/2,-.041,t),.174,.01,.021,MT,a)
            for t in (.22,2.229):box(*leaf(d/2,0,t),d-.048,.081,.068,GL,a)
            for u in (.042,d-.042):box(*leaf(u,0,.019),.086,.104,h-.021,GL,a)
        else:box(*leaf(d/2,0,1.06),d-.061,.034,.079,TR,a)
        for v in (-.128,.128):
            bar(leaf(d-.139,v,.71),leaf(d-.139,v,1.69),.024,TR,12)
            for t in (.78,1.62):bar(leaf(d-.139,0,t),leaf(d-.139,v,t),.021,FR,10)
    for u in (-w/2,w/2):box(x+u,y,0,.084,.146,h,MT)
    box(x,y,h,w,.13,.079,FR)
# 面向文体中心的侧门。面对门时，左接三组窗，右接塔斯汀。
for j in range(5):
    u=(j-2)*2.35
    double_door(u,.105,2.35,2.56,1.19 if j==2 else 0)
    box(u,.13,2.6,2.34,.062,1.43,GL)
    for t in (u-1.175,u,u+1.175):box(t,.061,2.59,.067,.14,1.43,FR)
    box(u,.06,3.46,2.35,.118,.068,FR)
box(0,3.698,.007,11.8,7.395,.022,PA)
for v in (1.34,3.85,5.71):
    box(0,v,3.988,11.88,.24,.14,TR)
    for u in (-3.64,0,3.64):cyl(u,v,3.96,.135,.033,LN)
# 弧形钢雨棚，上缘接墙，圆角前缘向外下弯。
profile=[(.035,4.014),(-1.88,3.968)]+[(-1.88-.963*sin(t*pi/20),3.644+.324*cos(t*pi/20)) for t in range(1,11)]
for (v,h),(v1,h1) in zip(profile,profile[1:]):
    quad((-6.05,v,h),(-6.05,v1,h1),(6.05,v1,h1),(6.05,v,h),GL)
    for j in range(31):
        u=-6.05+12.1*j/30
        bar((u,v,h),(u,v1,h1),.04 if j%3==0 else .014,MT,8)
for j in range(11):
    u=-6.05+12.1*j/10
    bar((u,-2.843,3.644),(u,-.05,3.644),.045,GL)
    bar((u,-2.843,3.644),(u,-.06,3.973),.039,MT)
    box(u,-.073,3.564,.143,.226,.505,GL)
    if not j%2:
        bar((u,-2.25,3.966),(u,-.244,5.347),.029,GL)
        bar((u,-.247,5.347),(u,.018,5.347),.084,MT,12)
    else:bar((u,-.786,3.649),(u,-.051,3.063),.044,GL)
for v,h in [(-2.843,3.644),(-2.32,3.644),(-1.704,3.644),(-1.13,3.644),(-.498,3.644)]:
    bar((-6.08,v,h),(6.08,v,h),.044,GL,12)
finish('食堂 · 文体侧玻璃门与弧形钢棚',(106.7,-87,z),pi)
for x,y,h,power,size in [(106.7,-89.7,3.82,819,9.7),(106.7,-85.66,3.5,195,10.8),
                         (115.9,-76.0,9.3,2460,46.5),(130.1,-79.5,5.7,822,18.3),(98.1,-80,5.88,903,18.14)]:
    lamp=bpy.data.lights.new('白模核对 · 侧门补光','AREA')
    lamp.energy=power;lamp.size=size;lamp.size_y=2.45 if h<5 else 5;lamp.shape='RECTANGLE'
    light=bpy.data.objects.new(lamp.name,lamp);col.objects.link(light)
    light.location=(x,y,z+h);light.rotation_euler.x=-1.08 if h>5 else -.3
    light.hide_set(True)
# 球场侧主门内退，四组双开门。沿局部横向排布，统一转到负 X。
for j in range(4):
    u=(j-1.5)*2.18
    double_door(u,0,2.18,2.62,1.38 if j in (1,2) else 0)
    box(u,.065,2.69,2.18,.066,1.48,GL)
    for v in (u-1.09,u,u+1.09):box(v,-.02,2.68,.073,.184,1.55,FR)
    box(u,-.01,3.56,2.18,.143,.099,FR)
for s in (-1,1):
    box(s*4.59,-.68,0,.45,1.76,4.23,W)
finish('食堂 · 正门四组双开玻璃门',(83.49,-120.9,z),-pi/2)
# 薄挑檐、两根前柱与成对斜拉索
box(80.73,-120.9,z+3.51,5.51,16.84,.136,FR)
box(80.73,-120.9,z+3.645,5.49,16.81,.055,PA)
box(77.98,-120.9,z+3.407,.153,16.98,.317,TR)
for j in range(17):
    yy=-129.3+1.05*j
    box(80.73,yy,z+3.37,5.49,.074,.14,MT)
    box(80.73,yy,z+3.68,5.48,.066,.065,TR)
    if j%2:cyl(79.38,yy,z+3.491,.099,.041,LN)
for s in (-1,1):
    y=-120.9+s*7.93
    box(80.72,-120.9+s*8.42,z+3.39,5.54,.103,.317,TR)
    cyl(78.42,y,z,.092,3.51,FR,16)
    for t in (0,3.29):cyl(78.42,y,z+t,.145,.193,TR)
    u=-120.9+s*4.73
    box(81.691,u,z+3.55,.193,.225,2.976,FR)
    for v in (1.576,4.73,7.627):
        a=(78.23,-120.9+s*v,z+3.735);b=(81.614,u,z+6.49)
        bar(a,b,.026,MT,12)
        for p,q in [(a,b),(b,a)]:
            bar(p,Vector(p).lerp(Vector(q),.079),.061,FR,12)
rect(77.94,-131.53,83.92,-110.27,z-.43,.43,TR)
stairs(76.14,-120.9,z-.42,21.26,1.8,.42,4,-pi/2)
for j in range(4):
    box(76.189+j*.45,-120.9,z-.42+.105*(j+1),.061,21.2,.008,FR)
    box(76.118+j*.45,-120.9,z-.42+.105*j,.023,21.257,.097,FR)
for j in range(-10,11):box(79.96,-120.9+j*1.02,z,3.95,.014,.006,PA)
finish('食堂 · 球场侧拉索平棚和四级宽阶')
# 玻璃顶和天井分开，前一处为方形采光顶，后一处敞开。
top=z+13.05
border(102.2,-120.9,8.5,8.6,top,.35,.28)
for s in (-1,1):
    x=102.2
    quad((x-4.08,-120.9,top+1.21),(x+4.08,-120.9,top+1.21),
         (x+4.08,-120.9+s*4.1,top+.32),(x-4.08,-120.9+s*4.1,top+.32),GL)
    for i in range(9):
        x=98.12+1.02*i
        bar((x,-120.9,top+1.25),(x,-120.9+s*4.11,top+.36),.062,TR)
    for j in range(4):box(102.2,-120.9+s*j*1.023,top+1.21-j*.222,8.19,.077,.052,FR)
for x in (98.12,106.28):
    k=len(vs)
    vs.extend([(x,-124.99,top+.32),(x,-116.81,top+.32),(x,-120.9,top+1.21)])
    face((k,k+1,k+2),GL)
    for j in range(-3,4):box(x,-120.9+j,top+.31,.09,.08,.92-.215*abs(j),TR)
headhouse(130.55,-128.13,top,9.86,7.75,2.82)
for j in range(6):
    x=99.8+4.3*j
    box(x,-141.15,top,3.67,2.18,.22,FR)
    box(x,-141.15,top+.22,3.24,1.81,1.02,W)
    for t in (-.74,.74):
        cyl(x+t,-141.15,top+1.239,.64,.082,MT,24)
        cyl(x+t,-141.15,top+1.32,.16,.045,TR)
        for a in range(5):box(x+t,-141.15,top+1.32,1.21,.032,.028,FR,pi*a/5)
    box(x,-138.31,top+.27,.62,4.2,.51,FR)
box(111,-136.48,top+.25,26,.84,.71,FR)
for i in range(7):box(98+4.3*i,-136.48,top+.2,.12,1.03,.85,W)
finish('食堂 · 双坡采光顶、出屋面楼梯与排风机组')
# 据校方检查实拍补门厅视线内的柱网、扶梯与桌椅，纵深和数量待核。
group('07E · 食堂入口以内｜可见局部估算')
rect(83.45,-134.3,120.91,-107.5,z-.08,.10,PA)
for j in range(21):box(96.15,-133.32+j*1.24,z+.02,24.76,.013,.005,MT)
for j in range(21):box(83.99+j*1.24,-120.9,z+.02,.013,26.42,.005,MT)
for x in (87.18,98.15,106.28,114.43):
    for y in (-133.1,-125.17,-116.53,-108.8):
        if x==98.15 and y==-116.53:y=-111.74
        box(x,y,z,.68,.68,4.29,W)
        box(x,y,z,.74,.74,.115,MT)
        box(x,y,z+4.02,.81,.81,.22,TR)
# 扶梯梯级、裙板及连续扶手
for y in (-115.35,-113.47):
    box(88.55,y,z+.031,1.49,1.74,.06,FR)
    for j in range(24):
        x=89.33+(j+.5)*.36
        h=.03+(j+1)*4.52/24
        box(x,y,z,.364,1.15,h,FR)
        box(x-.153,y,z+h,.046,1.11,.016,TR)
    for t in (-.67,.67):
        box(93.65,y+t,z,8.68,.195,.21,MT)
        for dz,h,m in ((-.37,.47,W),(.055,.807,FR)):
            p=[(89.33,dz),(97.97,4.52+dz),(97.97,4.52+dz+h),(89.33,dz+h)]
            n=len(vs)
            for side in (-.081,.081):vs.extend((x,y+t+side,z+v) for x,v in p)
            face((n,n+1,n+2,n+3),m);face((n+7,n+6,n+5,n+4),m)
            for j in range(4):face((n+j,n+j+4,n+(j+1)%4+4,n+(j+1)%4),m)
        pts=[(89.08,.09),(88.61,.17),(88.41,.5),(88.59,.819),(88.91,.931),(89.33,.931),(97.97,5.451),(98.76,5.451),(99.03,5.31),(99.12,5.03),(98.94,4.81),(98.67,4.68)]
        for (x,h),(u,b) in zip(pts,pts[1:]):bar((x,y+t,z+h),(u,y+t,z+b),.072,SH,10)
        for x in (88.8,89.17,98.1,98.57):box(x,y+t,z+.06+4.52*(x>90),.055,.076,.84,FR)
for x in (85.12,91.42,96.32,109.31):
    for y in (-120.92,-128.92,-110.25):
        box(x,y,z+4.09,3.1,3.1,.171,FR)
        box(x,y,z+4.076,2.97,2.97,.021,LN)
for y in (-123.51,-118.47,-126.65):
    for j in range(12):box(90.65,y+.08*j,z+4.154,14.9,.045,.119,FR)
for x in (89.46,92.67,95.88,100.85,104.13,108.77):
    for y in (-127.83,-131.19,-114.15,-110.95):
        if y>-125 and x<99:continue
        box(x,y,z+.772,1.58,.798,.057,TR)
        for dx in (-.55,.55):
            box(x+dx,y,z,.073,.53,.78,FR)
            for s in (-1,1):
                for v in (-.18,.18):box(x+dx+v,y+.76*s,z,.045,.426,.476,FR)
                box(x+dx,y+.76*s,z+.474,.458,.473,.05,PA)
                box(x+dx,y+.985*s,z+.515,.462,.04,.382,W)
for h in (4.55,8.9):
    rail([(98.08,-116.82),(106.28,-116.82),(106.28,-124.99),(98.08,-124.99),(98.08,-117.25)],z+h)
# 门厅远端的分隔与栏杆，聚焦首层可见范围。
facade(115.53,-120.9,z,26.6,4.35,8,-pi/2,'带')
for y,a in [(-135.55,pi),(-106.25,0)]:
    facade(101.11,y,z,28.84,4.35,8,a,'宽')
    box(101.11,y,z+4.08,28.87,.61,.4,TR)
    for x in (89.51,96.29,103.07,109.85):
        box(x,y,z-.02,.58,.61,4.2,W)
for y in (-110.39,-131.15):
    box(106.52,y,z+4.05,9.81,.19,.12,TR)
for x,y,d in [(89.29,-115.99,8.69),(89.29,-112.28,8.69)]:
    rail([(x,y),(x+d,y)],z+4.55)
rail([(89.29,-112.28),(89.29,-116.26)],z+4.55)
finish('食堂入口 · 柱网、扶梯与就餐区局部')
for x,y in [(85.12,-120.92),(91.42,-120.92),(96.32,-120.92),(91.42,-128.92),(96.32,-128.92),
            (86.41,-114.52),(86.5,-128.35),(110,-122),(109,-112),(111,-131),
            (103,-110.61),(103,-128.92),(102,-120.89),(94,-114.54),
            (89,-133.6),(97.2,-133.61),(106,-133.6),(114,-133.6),(113.41,-120.86)]:
    lamp=bpy.data.lights.new('门厅漫射照明','AREA')
    upper=(x,y) in [(102,-120.89),(94,-114.54)]
    lamp.energy=1285 if upper else (410 if x>95 else 207)
    lamp.shape='SQUARE';lamp.size=3.54 if upper else 2.85
    light=bpy.data.objects.new(lamp.name,lamp);col.objects.link(light)
    light.location=(x,y,z+(8.32 if upper else 3.995));light.hide_set(True)
# 食堂朝文体中心一面。以面对门面时的左右建模，局部正 Y 向室内。
group('07B · 食堂朝文体中心｜C 蜜雪冰城、D 港仔烧腊')
def shop_shell(w,m,top=2.93):
    for s in (-1,1):
        box(s*(w/2-.084),3.64,0,.146,7.28,4.13,W)
        box(s*(w/2-.153),3.64,0,.047,7.28,.132,MT)
    box(0,7.22,0,w,.17,4.17,W)
    box(0,3.63,0,w,7.26,.036,PA)
    box(0,3.63,3.091,w,7.26,.21,TR)
    for j in range(9):box(0,.8*j+.32,.036,w-.28,.009,.003,FR)
    for j in range(-int(w/.8/2),int(w/.8/2)+1):box(j*.8,3.63,.036,.009,7.26,.003,FR)
    box(0,-.112,top,w-.24,.41,4.04-top,m)
    box(0,-.15,4.023,w-.19,.45,.045,TR)
    box(0,-.16,top-.025,w-.24,.417,.036,MT)
    for h in (1.47,3.99,6.32):
        box(0,h,3.04,w-.79,.15,.06,FR)
        for s in (-1,1):box(s*(w/2-1.02),h,3.031,.86,.117,.02,TR)
def shop_finish(title,x,w,note):
    ob=finish(title,(x,-87,z),pi)
    ob['估算开间 m']=w;ob['定位依据']=note;ob['店序已实测']=False
    for j,y in enumerate((1.26,4.92)):
        lamp=bpy.data.lights.new('室内漫射 · '+title,'AREA')
        lamp.energy=w*(59 if j else 64)
        lamp.shape='RECTANGLE';lamp.size=w-.64;lamp.size_y=1.41
        light=bpy.data.objects.new(lamp.name,lamp);col.objects.link(light)
        light.parent=ob;light.location=(0,y,2.85);light.hide_set(True)
    return ob
def shop_window(a,b,sill=0,n=1,h=2.91):
    w=b-a;x=(a+b)/2
    if sill:
        box(x,.122,0,w,.344,sill,W)
        box(x,.077,sill-.046,w+.056,.465,.075,FR)
        box(x,-.061,0,w,.057,.133,MT)
    box(x,.099,sill+.026,w,.029,h-sill-.031,WIN)
    for j in range(n+1):box(a+w*j/n,.065,sill,.065,.133,h-sill,MT)
    for t in (sill+.025,h-.076):box(x,.067,t,w,.13,.069,MT)
def shop_text(parent,title,x,t,size,font='msyhbd.ttc',mat=TR):
    tag=sign(title,x,-.354,t,size,font=font,mat=mat)
    tag.parent=parent
    return tag
# 00:34–00:38 右邻。半高窗、临窗高桌、偏右双扇门、右窗和立式菜单架。
shop_shell(9.9,GL)
box(0,-.361,3.959,9.69,.141,.081,MT)
shop_window(-4.598,-2.763,1.045)
shop_window(-2.414,-.149,0)
shop_window(2.632,4.765,1.045)
for x,w in [(-4.676,.29),(-2.585,.34),(.021,.33),(2.304,.61)]:
    box(x,.081,0,w,.316,2.939,W)
double_door(1.094,.072,1.78,2.55,sticker=True)
box(1.094,.066,2.61,1.78,.048,.292,WIN)
box(1.094,-.59,.013,2.073,1.044,.017,GL)
# 右窗告示和门楣下的筒灯
box(3.99,.05,1.368,.681,.039,.93,TR)
box(3.99,.024,1.797,.632,.025,.472,MT)
for j in range(3):box(3.99,-.002,1.886+j*.094,.416,.031,.029,TR)
for j in (-1,0,1):box(3.99+.18*j,.021,1.494,.134,.023,.132,FR)
for x in (-3.657,-2.03,-.666,1.077,3.625):cyl(x,.212,2.903,.083,.048,TR)
# 窗边长桌与圆凳
box(-1.29,.47,1.01,2.218,.621,.089,TR)
for x in (-2.26,-.315):box(x,.47,0,.076,.57,1.02,FR)
for j in range(4):
    x=-2.129+j*.563
    cyl(x,1.132,.039,.227,.044,MT,24)
    cyl(x,1.132,.083,.034,.626,FR)
    cyl(x,1.132,.694,.197,.085,TR,24)
    bar((x-.162,1.018,.24),(x+.162,1.018,.24),.023,MT)
    bar((x,1.018,.24),(x,1.132,.24),.021,MT)
for s in (-1,1):
    box(3.8*s,2.55,.04,.86,4.28,.41,FR)
    box(4.2*s,2.55,.435,.163,4.28,.56,TR)
    for t in (1.21,2.57,3.94):
        box(2.96*s,t,.733,.778,1.046,.076,TR)
        cyl(2.96*s,t,.04,.07,.706,FR)
        box(2.25*s,t,.04,.437,.46,.43,FR)
        box(2.06*s,t,.47,.064,.46,.388,W)
box(0,4.74,.04,3.46,.85,1.01,FR)
box(0,4.74,1.015,3.55,.952,.098,TR)
for x in (-1.38,-.46,.46,1.38):
    box(x,5.24,1.99,.875,.099,.584,GL)
    box(x,5.181,2.04,.791,.027,.48,FR)
    for j in range(3):box(x,5.156,2.12+.142*j,.581,.031,.039,TR)
for s in (-1,1):
    for v in (-1.056,-.466):bar((2.391+s*.34,v,.015),(2.391+s*.34,-.766,1.21),.024,MT)
for t,h,d,m,w in [(.084,1.1,.052,FR,.694),(.135,1.003,.041,TR,.605)]:
    v=-1.055+.236*t-(.041 if m==TR else 0)
    for s in (-1,1):
        quad((2.391-w/2,v+s*d/2,t),(2.391+w/2,v+s*d/2,t),(2.391+w/2,v+.236*h+s*d/2,t+h),(2.391-w/2,v+.236*h+s*d/2,t+h),m)
for j in range(3):
    v=-1.081+.067*j
    box(2.391,v,.262+.284*j,.487,.02,.026,MT)
    for x in (2.26,2.52):box(x,v+.016,.315+.284*j,.225,.038,.184,FR)
# 头部圆形浮雕与汉堡小图标，按白模可读尺寸简化。
def medallion(x,h,r,m,v=-.36):
    bar((x,v-.019,h),(x,v+.024,h),r,m,40)
for s in (-1,1):
    def relief(path,r):
        p=[(-.231+s*u,-.381,h) for u,h in path]
        for a,b in zip(p,p[1:]):bar(a,b,r,TR,12)
        for x,v,h in p:medallion(x,h,r,TR,v)
    relief([(0,3.864),(.113,3.864),(.247,3.922),(.344,3.898),(.361,3.824),(.338,3.72),(.397,3.601),(.38,3.497),(.433,3.371),(.381,3.225),(.277,3.108),(.146,3.073),(.066,3.134),(0,3.144)],.027)
    relief([(0,3.451),(.093,3.434),(.194,3.355),(.261,3.37),(.304,3.431)],.063)
    medallion(-.231+s*.161,3.677,.114,TR,-.395)
    medallion(-.231+s*.161,3.677,.064,GL,-.426)
    medallion(-.26+s*.161,3.693,.023,TR,-.453)
medallion(-.231,3.655,.064,TR,-.436)
for t,w,r in [(3.531,.301,.04),(3.608,.232,.087),(3.431,.272,.051)]:
    box(1.573,-.36,t,w,.078,r,TR)
    for s in (-1,1):medallion(1.573+s*w/2,t+r/2,r/2,TR,-.378)
tastien=shop_finish('塔斯汀 · 侧门右邻',95.65,9.9,'2023-11-26 抖音 7305668897544408331 第 34–38 秒，右邻关系可辨，宽度估算。')
for txt,x,t,size in [('塔斯汀',-1.765,3.496,.654),('中国',.941,3.607,.489),('汉堡',2.221,3.607,.489)]:
    shop_text(tastien,txt,x,t,size)
shop_text(tastien,'T  A  S  T  I  E  N',1.602,3.287,.211,'arialbd.ttf')
# 左翼 C、D 的店名及先后由用户确认。沿用外阶、门洞和窗台，柜台与招牌细节按业态估计。
shop_shell(7.1,GL)
shop_window(-3.35,-1.98,.52)
shop_window(.21,3.33,.68,3)
double_door(-.88,.172,2.12,2.46)
box(-.88,.171,2.54,2.12,.067,.391,GL)
box(-.88,-.37,.013,2.04,.87,.018,MT)
for x in (-1.54,-.88,-.22):cyl(x,-.172,2.891,.074,.038,TR)
# 门头细边，右窗后为烧腊展示柜。
for t in (3.017,3.921):box(0,-.329,t,6.644,.039,.026,FR)
for s in (-1,1):
    box(s*3.308,-.329,3.023,.026,.039,.915,FR)
    for t,dt in [(3.112,.072),(3.852,-.072)]:
        box(s*3.192,-.343,t,.298,.05,.031,TR)
        box(s*3.207,-.344,t+min(0,dt*2),.032,.05,.174,TR)
    for t in (3.436,3.527):box(s*2.437,-.342,t,1.073,.047,.026,W)
    medallion(s*1.766,3.491,.048,TR,-.364)
box(1.78,.99,.045,2.941,.94,.923,FR)
box(1.78,.99,.971,3.007,1.026,.081,TR)
for x in (.342,1.77,3.202):
    box(x,.506,1.032,.046,.075,1.122,MT)
    box(x,1.421,1.032,.043,.071,1.122,MT)
quad((.348,.526,1.056),(3.192,.526,1.056),(3.192,.526,2.148),(.348,.526,2.148),WIN)
box(1.77,1.441,1.062,2.828,.036,1.054,TR)
box(1.77,.995,2.151,3.033,1.028,.196,MT)
box(1.77,.464,2.193,2.911,.072,.052,TR)
bar((.364,.891,1.993),(3.197,.891,1.993),.019,TR)
for j in range(8):
    x=.518+j*.356
    box(x,.957,1.056,.326,.764,.061,MT)
    box(x,.957,1.104,.283,.715,.026,GL)
    cyl(x,.824,2.125,.062,.041,TR)
    t=1.871-.035*(j%3)
    bar((x,.891,2.011),(x,.891,t),.009,MT)
    if j in (3,4,7):
        for i in (-1,1):
            bar((x+i*.047,.891,t),(x+i*.062,.864,t-.397-.057*i),.052,GL,10,.037)
    else:
        for h,r,v,q in [(0,.033,.135,.058),(.135,.058,.219,.116),(.219,.116,.403,.126),(.403,.126,.472,.069)]:
            bar((x,.891,t-h),(x,.891,t-v),r,GL,16,q)
        for s in (-1,1):
            bar((x+s*.08,.862,t-.245),(x+s*.121,.83,t-.368),.048,MT,12,.02)
            bar((x+s*.062,.891,t-.421),(x+s*.091,.863,t-.536),.044,GL,12,.018)
        bar((x,.885,t-.441),(x,.873,t-.477),.096,GL,16,.021)
for x in (.981,1.771,2.561):
    box(x,1.606,2.393,.755,.081,.559,GL)
    box(x,1.552,2.423,.696,.035,.497,FR)
    medallion(x-.147,2.677,.133,W,1.512)
    for j in range(3):box(x+.163,1.509,2.547+j*.105,.219,.057,.033,TR)
# 收银台、备餐台与靠墙的双人桌。
box(.723,1.947,.041,.799,1.129,.934,FR)
box(.723,1.947,.975,.917,1.203,.076,TR)
box(.734,1.823,1.044,.091,.197,.247,MT)
box(.746,1.774,1.213,.484,.076,.311,GL)
box(.746,1.73,1.237,.436,.018,.257,FR)
for y in (.993,2.746,4.485):
    box(-2.654,y,.758,1.186,.694,.061,TR)
    cyl(-2.654,y,.052,.067,.706,FR)
    for s in (-1,1):
        box(-2.661,y+s*.576,.045,.765,.42,.408,FR)
        box(-2.661,y+s*.761,.446,.765,.065,.393,W)
for x in (-1.93,-.017,1.895):
    box(x,6.383,.039,1.88,.94,.944,FR)
    box(x,6.383,.98,1.893,1.033,.067,TR)
    for j in range(3):
        box(x,6.844,1.445+.412*j,1.893,.466,.063,W)
        if j!=2:
            for k in (-2,-1,0,1,2):
                for n in range(3+(k+j)%3):
                    bar((x+k*.321,6.806,1.508+.412*j+.034*n),(x+k*.321,6.806,1.583+.412*j+.034*n),.071,TR,16,.117)
    cyl(x,6.296,1.047,.233,.313,MT,24)
    cyl(x,6.296,1.351,.255,.033,TR,24)
    cyl(x,6.296,1.384,.057,.062,GL)
roast=shop_finish('D · 港仔烧腊 · 台阶上方',124.45,7.1,'用户确认 D 为港仔烧腊。保留双扇门与右侧橱窗，烧腊柜、招牌及桌位估算。')
roast['已确认店位']='D'
lamp=bpy.data.lights.new('港仔烧腊 · 展示柜灯带','AREA')
lamp.energy=1730;lamp.shape='RECTANGLE';lamp.size=2.64;lamp.size_y=.165
light=bpy.data.objects.new(lamp.name,lamp);col.objects.link(light)
light.parent=roast;light.location=(1.77,.682,2.083);light.rotation_euler.x=.28;light.hide_set(True)
shop_text(roast,'港仔烧腊',0,3.472,.838,'simkai.ttf')
# 蜜雪冰城。左侧单扇门，右侧横向取餐窗保留原有分格。
shop_shell(4.4,GL)
shop_window(-2,-.97,0)
box(-1.483,.06,2.417,1.066,.136,.072,MT)
bar((-1.137,-.086,.789),(-1.137,-.086,1.582),.022,TR,12)
for t in (.816,1.555):bar((-1.137,-.086,t),(-1.137,.095,t),.021,MT)
box(-1.491,-.409,.013,1.032,.783,.015,MT)
box(.532,.122,.023,2.921,.347,.908,W)
for j in range(37):box(-.873+j*.078,-.083,.113,.033,.079,.774,PA)
box(.532,-.077,.021,2.92,.101,.101,MT)
box(.532,-.189,.918,3.023,.642,.092,TR)
box(.532,-.493,.954,3.041,.047,.038,FR)
for x in (-.931,1.99):box(x,.065,1.01,.069,.163,1.896,MT)
box(.532,.097,2.377,2.911,.22,.491,FR)
for j in range(5):box(.532,-.035,2.408+j*.089,2.863,.049,.051,W)
box(.532,.06,2.336,2.921,.231,.054,MT)
for x in (-1.437,-.58,.515,1.657):cyl(x,-.179,2.888,.063,.041,TR)
# 顶部三联灯箱和后场备茶设备。
for x in (-.461,.514,1.489):
    box(x,.733,1.835,.946,.125,.554,GL)
    box(x,.655,1.87,.886,.038,.484,W)
    for j in (-1,0,1):
        u=x+j*.277
        bar((u,.621,1.995),(u,.621,2.189),.052,MT,16,.072)
        box(u,.57,2.189,.153,.093,.024,TR)
        box(u,.591,1.919,.17,.068,.033,MT)
    box(x,2.367,.039,.946,.829,.918,FR)
    box(x,2.367,.951,.963,.896,.082,TR)
    for i in (-1,1):
        u=x+.208*i
        cyl(u,2.385,1.033,.172,.508,W,24)
        cyl(u,2.385,1.527,.184,.056,MT,24)
        bar((u,2.251,1.19),(u,2.132,1.19),.028,GL)
box(.534,.427,.041,2.885,.688,.903,FR)
box(.534,.427,.944,2.916,.696,.069,TR)
box(.535,.496,1.015,.044,.117,1.339,MT)
for x in (-.48,.972):
    box(x,.207,1.023,.074,.134,.226,MT)
    box(x,.189,1.146,.433,.096,.304,GL)
    box(x,.131,1.168,.385,.025,.256,W)
    box(x,.11,1.382,.353,.024,.03,FR)
    for j in range(3):box(x-.092+j*.092,.111,1.226,.056,.029,.114,MT)
for x in (-.04,.134,.308,1.338,1.515,1.692):
    bar((x,.323,1.014),(x,.323,1.186),.047,W,20,.065)
    for j in range(9):cyl(x,.323,1.181+.013*j,.069,.009,TR,20)
    cyl(x,.323,1.294,.063,.005,FR,20)
box(-1.536,3.199,.045,.846,1.081,1.703,FR)
box(-1.536,2.611,1.233,.764,.143,.421,W)
for j in (-1,0,1):cyl(-1.534+j*.216,2.539,1.108,.038,.146,GL)
for j in range(4):
    box(.115,6.69,.693+j*.508,3.757,.796,.073,FR)
    for k in range(10):cyl(-1.481+.357*k,6.503,.773+j*.508,.129,.317,W,16)
# 冠饰、雪人和甜筒为门头小浮雕，使用白模灰阶。
for t in (2.969,3.981):box(0,-.328,t,4.112,.046,.032,TR)
mx=-1.314
medallion(mx,3.315,.204,TR,-.397)
medallion(mx,3.587,.237,TR,-.422)
for i in (-1,1):
    medallion(mx+i*.096,3.59,.024,SH,-.473)
    medallion(mx+i*.147,3.526,.025,FR,-.467)
    medallion(mx+i*.099,3.13,.066,TR,-.406)
    medallion(mx+i*.21,3.364+i*.043,.073,TR,-.421)
    bar((mx+i*.113,-.418,3.79),(mx+i*.132,-.418,3.9),.033,TR)
    bar((mx+i*.132,-.418,3.9),(mx+i*.06,-.418,3.823),.031,TR)
    bar((mx+i*.06,-.418,3.823),(mx,-.418,3.924),.029,TR)
    medallion(mx+i*.132,3.905,.034,TR,-.42)
medallion(mx,3.919,.034,TR,-.42)
for j in range(8):
    a=j*pi/8;b=(j+1)*pi/8
    bar((mx+.045*cos(a),-.462,3.568-.043*sin(a)),(mx+.045*cos(b),-.462,3.568-.043*sin(b)),.011,SH,10)
for t in (3.248,3.319):medallion(mx,t,.021,GL,-.442)
box(mx,-.46,3.369,.324,.052,.041,GL)
bar((mx+.231,-.452,3.319),(mx+.357,-.452,3.757),.014,TR,12,.024)
bar((mx+.336,-.455,3.682),(mx+.375,-.455,3.805),.024,TR,16,.078)
for j in range(3):medallion(mx+.381+.012*j,3.818+j*.043,.077-j*.019,TR,-.451)
drinkfront=shop_finish('C · 蜜雪冰城 · 取餐窗',130.2,4.4,'用户确认 C 为蜜雪冰城。左门与取餐窗沿用上版，招牌、柜台和设备估算。')
drinkfront['已确认店位']='C'
shop_text(drinkfront,'蜜雪冰城',.456,3.468,.736)
# 张亮开业视频第 5–8 秒。左定扇、右侧开口，黑色平招上方有一条浅色压边。
shop_shell(5.4,SH,2.974)
box(1.873,-.55,4.108,1.678,1.293,.173,TR)
box(0,-.336,3.991,5.136,.047,.031,TR)
shop_window(-2.51,.177,0,1,2.954)
for x in (.21,2.463):box(x,.097,.023,.126,.167,2.951,SH)
box(1.325,.137,2.523,2.186,.058,.374,WIN)
box(1.325,.059,2.473,2.239,.131,.076,GL)
# 右收折玻璃门
for v in (.264,1.361):
    box(2.35,v+.489,.044,.04,1.029,2.4,WIN)
    for t in (.04,2.37):box(2.37,v+.489,t,.117,1.064,.081,SH)
    for t in (v-.022,v+1.01):box(2.37,t,.043,.088,.06,2.38,SH)
bar((2.22,.328,.754),(2.22,.328,1.738),.024,FR)
for t in (.8,1.7):bar((2.22,.328,t),(2.372,.328,t),.021,FR)
box(1.305,-.362,.015,1.927,.684,.028,MT)
box(-2.018,-.361,3.144,.678,.092,.669,MT)
box(-2.018,-.416,3.192,.598,.034,.577,GL)
for s in (-1,1):
    x=s*1.523
    # 两排小桌，座靠沿圆弧包围
    for t in (1.411,3.146,4.873):
        if s==1 and t<2:continue
        box(x,t,.729,1.027,.72,.065,TR)
        box(x,t,.056,.506,.36,.045,MT)
        cyl(x,t,.074,.064,.659,FR)
        for side in (-1,1):
            for u in (x-.242,x+.242):
                y=t+side*.558
                cyl(u,y,.433,.206,.052,FR,20)
                for v in (-.12,.12):
                    for r in (-.12,.12):bar((u+v,y+r,.042),(u+.78*v,y+.78*r,.451),.019,MT)
                for j in range(12):
                    a=j*pi/12;b=(j+1)*pi/12
                    p=(u+.217*cos(a),y+side*.217*sin(a))
                    q=(u+.217*cos(b),y+side*.217*sin(b))
                    quad((*p,.453),(*q,.453),(*q,.763),(*p,.763),W)
                    bar((*p,.763),(*q,.763),.023,TR)
    box(x,3.51,2.962,.061,6.227,.073,SH)
    for j in range(8):
        t=.74+j*.776
        cyl(x,t,2.821,.057,.16,GL)
        cyl(x,t,2.799,.047,.032,TR)
        cyl(s*2.133,t,3.048,.056,.053,TR)
    # 内凹长圆形顶槽
    box(.87*s,3.406,3.014,.094,4.484,.072,TR)
    for j in range(22):
        a=pi*j/22;b=pi*(j+1)/22
        bar((.87*cos(a),3.406+s*(2.24+.87*sin(a)),3.043),(.87*cos(b),3.406+s*(2.24+.87*sin(b)),3.043),.051,TR)
    box(1.43*s,6.382,.052,2.014,.787,.98,FR)
    box(1.43*s,6.94,1.134,2.177,.182,.837,GL)
    for j in range(2):
        u=(.635+1.183*j)*s
        box(u,6.74,2.051,1.129,.342,.779,FR)
        box(u,6.541,2.086,1.027,.067,.692,GL if s<0 and j else W)
        for v in (-.153,.153):box(u+v,6.471,2.167,.071,.079,.065,MT)
    box(1.43*s,6.382,1.011,2.128,.852,.088,TR)
for j in range(4):
    box(-1.48,6.829,1.294+j*.343,1.917,.478,.053,FR)
    for u in range(7):cyl(-2.271+u*.261,6.721,1.349+j*.343,.106,.166,TR)
for x in (-1.539,0,1.539):
    cyl(x,5.967,2.55,.013,.521,SH)
    bar((x,5.967,2.376),(x,5.967,2.586),.163,MT,24,.041)
# 左侧选餐柜及餐桌上方的点光、长圆边框
box(-2.408,3.979,.04,.348,3.693,2.175,MT)
for j in range(4):
    box(-2.194,3.979,1.051+j*.299,.242,3.541,.038,TR)
    for k in range(8):box(-2.179,2.452+.434*k,1.089+j*.299,.206,.383,.098,FR)
box(-2.224,3.979,2.247,.518,3.861,.568,PA)
for j in range(10):
    cyl(0,.47+j*.616,3.044,.059,.053,TR)
    if j in (1,5,9):box(1.143,.39+j*.61,3.057,.372,.372,.053,FR)
box(2.502,3.155,1.276,.131,2.492,1.026,FR)
for h in (1.294,2.283):box(2.399,3.155,h,.078,2.474,.054,TR)
for s in (-1,1):
    for j in range(18):
        a=j*pi/18;b=(j+1)*pi/18
        bar((2.4,3.155+s*(1.232+.497*sin(a)),1.809+.497*cos(a)),(2.4,3.155+s*(1.232+.497*sin(b)),1.809+.497*cos(b)),.031,TR,10)
for j in range(7):box(2.409,2.108+.348*j,1.714,.059,.177,.151,MT)
zhang=shop_finish('B · 张亮麻辣烫 · 门面暂排',135.1,5.4,'2023-08-30 抖音 7272976745567948090 第 5–8 秒，位置与门宽未核。')
shop_text(zhang,'张',-2.018,3.474,.513,'simkai.ttf').location.y=-.462
title=shop_text(zhang,'张亮麻辣烫',-.243,3.481,.529)
title.data.transform(Matrix.Shear('XZ',4,(.123,0)))
shop_text(zhang,'我们不一样！',1.888,3.395,.197,'simkai.ttf')
shop_shell(3.6,FR)
shop_window(-1.609,.36,.165,2)
shop_window(.424,1.562,0)
box(.406,.069,.04,.122,.174,2.889,FR)
box(1,.083,2.461,1.119,.109,.078,MT)
bar((.59,-.068,.805),(.59,-.068,1.642),.026,TR)
for t in (.841,1.592):bar((.59,-.068,t),(.59,.114,t),.022,MT)
box(-.532,1.584,.04,1.842,.798,.991,MT)
box(-.532,1.584,1.021,1.91,.863,.074,TR)
endshop=shop_finish('A · 端部小开间 · 店名待核',139.6,3.6,'端部面宽、分隔待核，保留无字招牌。')
names=group('07F · A 墙面菜单试排｜位置待核')
# 视频切镜后的墙面菜单，无相邻店名。25B 试排仅替换左端一扇玻璃前的墙面。
box(-.617,-.048,.019,2.102,.138,2.91,W)
box(-.617,-.128,.021,2.11,.041,.088,GL)
box(-.642,-.17,.794,1.83,.106,1.32,FR)
for j in range(2):
    for k in range(3):
        x=-1.225+.584*k;t=.843+.47*j
        box(x,-.239,t,.562,.041,.454,MT)
        medallion(x,t+.238,.156,PA,-.284)
        medallion(x,t+.238,.117,FR,-.321)
box(-1.292,-.254,1.844,.242,.115,.145,TR)
box(-1.213,-.254,1.98,.441,.11,.028,TR)
menu=finish('试排 · 墙上六格菜单')
menu.parent=endshop
menu['定位依据']='实拍切换镜头后出现单张菜单。未能确认店名和所在铺位。'
tag=sign('会生气的锅',-.459,-.264,1.914,.247,font='msyhbd.ttc',mat=TR)
tag.parent=endshop
for j,num in enumerate((13,15,15,12,15,13)):
    price=sign(str(num),-1.382+.584*(j%3),-.278,1.431-.47*(j//3),.135,font='arialbd.ttf',mat=TR)
    price.parent=endshop
names.hide_viewport=names.hide_render=True
group('07C · 食堂街面｜台阶、座椅和铺装')
pave=8.66
path=smooth(foodroad,3)
edges=[[],[]]
for j,(x,y) in enumerate(path):
    a,b=path[max(j-1,0)],path[min(j+1,len(path)-1)]
    ang=atan2(b[1]-a[1],b[0]-a[0])
    for edge,s in zip(edges,(1,-1)):
        edge.append((x-s*4.04*sin(ang),y+s*4.04*cos(ang)))
plaza=[(76.1,-84),(84,-74),(148,-74),(152,-81),(152,-151.7),(147,-161),(66,-161),(59.4,-148.53)]
plaza+=[p for p in reversed(edges[0]) if -148<p[1]<-92]
plaza+=[(71.76,-89.2),(73.61,-86.7)]
prism(plaza,8.24,pave-8.24,PA)
# 食堂外的大块混凝土地面接通 6 米路。左、右端树池之间留出完整前坪。
prism([(86,-82.59),(86,-78.11),(94,-71.56),(102,-68.56),(115,-66.66),(141,-64.65),
       (147.15,-67.22),(147.15,-75.64),(141.93,-82.59)],8.296,pave+.009-8.296,GR)
for j in range(8):
    box(94.12+j*6.644,-77.233,pave+.009,.021,10.639,.005,MT)
for y in (-77.11,-71.74):box(116.86,y,pave+.009,45.57,.022,.005,MT)
# 连廊地坪及人行铺装缝
for x1,y1,x2,y2 in [(85.9,-147.3,146.5,-94.4),
                     (90.7,-94.4,141.4,-84.68),(90.8,-154.6,146.5,-147.3)]:
    rect(x1,y1,x2,y2,pave-.1,z-pave+.1,W)
prism([(x,y) for x,y in arcpts]+[(86.1,-134.3),(86.1,-107.5)],pave-.06,.46,W)
stairs(101.75,-83.37,pave,22.1,1.32,z-pave,3,pi)
stairs(90,-90.42,pave,5.8,.92,z-pave,3,-pi/2)
stairs(132.17,-83.37,pave,18.46,1.32,z-pave,3,pi)
for x,w in [(101.75,22.1),(132.17,18.46)]:
    for j in range(3):box(x,-83.419-.44*j,pave+.14*(j+1),w-.046,.062,.009,FR)
for x in (122.98,128.54):
    box(x,-84.12,pave,.2,1.61,.47,TR)
    bar((x,-83.32,pave+.91),(x,-85.03,z+.91),.047,MT)
    for y,h in [(-83.42,pave+.96),(-85,z+.96)]:cyl(x,y,pave,.039,h-pave,MT,8)
# 侧门与店面之间接无障碍坡道，平台栏杆在出入口断开。
rect(112.8,-84.7,114.46,-83.24,pave-.011,.431,TR)
rail([(112.83,-83.255),(114.46,-83.255)],z,.927)
rail([(120.14,-84.78),(122.94,-84.78)],z,.925)
for j in range(56):box(90.8+.91*j,-85.91,z,.021,2.42,.006,FR)
for y in (-85.47,-86.28):box(116.03,y,z,50.57,.017,.007,FR)
for j in range(36):box(76.81,-132.2+j*1.13,pave,11.19,.018,.005,FR)
for j in range(10):box(71.95+j*1.12,-112.73,pave,.023,38.97,.006,FR)
for j in range(54):box(84.33+j*1.16,-82.997,pave,.022,.743,.006,FR)
for j in range(123):
    box(90.97+j*.41,-83.1,pave,.39,.19,.013,MT)
    for a in (-.106,0,.106):box(90.97+j*.41+a,-83.1,pave+.01,.028,.16,.006,SH)
# 入口禁停网格，边界内裁齐双向斜线，白模阶段保留明度差。
border(71.46,-120.9,8.34,19.6,pave+.016,.01,.136,LN)
for s in (-1,1):
    for j in range(-7,8):
        k=1.83*j
        a=max(-4.1,-9.71-k);b=min(4.1,9.71-k)
        if b>a:
            m=(a+b)/2
            box(71.46+m,-120.9+s*(m+k),pave+.016,(b-a)*sqrt(2),.072,.01,LN,s*pi/4)
# 文体中心外阶位于道路对面。坡度按当前场地高差估算。
rise=11.68-pave
rect(115.26,-58.876,134.66,-57.36,pave-.297,.297,PA)
stairs(124.96,-57.4,pave,19.4,5.86,rise,18)
rect(115.26,-51.58,134.66,-45.994,pave-.29,rise+.29,PA)
for x in (115.26,134.66):
    box(x,-48.744,pave,.172,5.663,rise+.127,TR)
    bar((x,-57.39,pave+.176),(x,-51.528,11.82),.099,TR,8)
for x in (115.42,124.96,134.5):
    for j in range(7):
        y=-57.26+.94*j;h=pave+.123+rise*(y+57.4)/5.86
        cyl(x,y,h-.271,.044,1.227,MT,10)
    for t in (.612,1.072):bar((x,-57.35,pave+t),(x,-51.6,11.68+t),.042,FR,10)
finish('食堂 · 人行铺装、阶梯与过街')
# 食堂门前慢行带、细路缘和台阶两端的坡道
def ramp(x1,y1,x2,y2,w):
    l=hypot(x2-x1,y2-y1);a=atan2(y2-y1,x2-x1)
    def pt(t,v,e=0):return (x1+t*(x2-x1)-v*sin(a),y1+t*(y2-y1)+v*cos(a),pave+t*(z-pave)+e)
    quad(pt(0,-w/2),pt(1,-w/2),pt(1,w/2),pt(0,w/2),PA)
    for s in (-w/2,w/2):
        quad(pt(0,s,-.04),pt(1,s,-.48),pt(1,s),pt(0,s),W)
        bar(pt(0,s,.058),pt(1,s,.058),.062,TR)
        for h in (.68,.91):bar(pt(0,s,h),pt(1,s,h),.036,MT)
        for j in range(4):bar(pt(j/3,s),pt(j/3,s,.93),.039,MT)
        if x1>110:
            for j in range(1,40):bar(pt(j/40,s,.08),pt(j/40,s,.89),.015,FR)
ramp(120.13,-83.961,114.46,-83.961,1.41)
ramp(85,-85.39,90.7,-85.39,1.39)
ramp(78.78,-137.28,78.78,-131.53,1.42)

# 路缘沿弯道偏移，入口前保持通行。
for p in edges:
    for a,b in zip(p,p[1:]):
        if -157<a[1]<-92 and not -131<a[1]<-110:
            bar((*a,pave+.01),(*b,pave+.01),.072,TR,6)
for x,y in [(70.7,-104.5),(70.93,-100.76),(71.2,-97.12),(71.83,-93.96),(65.47,-132.8),(64.57,-136.7)]:
    cyl(x,y,pave-.23,.105,.935,MT,12)
    cyl(x,y,pave+.51,.11,.068,TR,12)
    cyl(x,y,pave+.66,.116,.066,FR,12)
finish('食堂 · 临街路缘、路桩与缓坡')
# 街角配套均为白模示意。独立对象，复核后可直接移动或删除。
def bench(x,y,h,ang=0):
    for i in range(5):
        box(0,-.212+i*.106,.414,1.77,.086,.057,FR)
    for t in (-.67,.67):
        for v in (-.18,.18):box(t,v,0,.064,.058,.42,MT)
        box(t,0,.351,.07,.52,.06,MT)
        bar((t,.16,.29),(t,.324,.89),.031,MT)
    for j in range(3):box(0,.229+j*.027,.581+j*.103,1.77,.063,.084,FR)
    finish('休息长椅',(x,y,h),ang)
for x,y,a in [(89.51,-77.91,-pi/2),(142.38,-78.17,pi/2),(71.7,-139.52,-pi/2),(70.03,-144.03,-pi/2),(70.03,-147.4,-pi/2)]:
    bench(x,y,pave,a)
for x,y,a in [(75.61,-108.9,0),(81.3,-132.17,0),(121.81,-83.83,pi/2),(141.78,-81,pi/2)]:
    for i in (-1,1):
        box(.233*i,0,.1,.45,.46,.69,MT)
        box(.233*i,-.24,.24,.37,.035,.46,FR)
        box(.233*i,-.271,.517,.207,.026,.066,TR)
    for i in (-1,1):box(.51*i,0,0,.05,.44,1,FR)
    box(0,0,1,1.12,.58,.074,TR)
    finish('食堂 · 分类桶',(x,y,pave),a)
# 主入口导视，与门牌分开
for x in (-1.45,1.45):box(x,0,0,.13,.14,2.22,MT)
box(0,0,.61,3,.168,1.53,TR)
box(0,-.086,.74,2.79,.047,.97,FR)
for i in range(4):
    x=-.998+i*.663
    box(x,-.11,.804,.596,.027,.842,W)
    for j in range(5):box(x,-.131,.953+.12*j,.414,.017,.035,MT)
box(0,0,2.14,3.35,.49,.119,FR)
notice=finish('食堂入口 · 公示栏',(81.4,-134.59,pave),-pi/2)
sign('食 堂 公 示 栏',0,-.142,1.899,.264,mat=GL).parent=notice
# 靠侧街停放的自行车，轮径约 66 cm。
for cx in (-.55,.55):
    for i in range(32):
        a=i*pi/16;b=a+pi/16
        p=(cx+.32*cos(a),0,.34+.32*sin(a))
        bar(p,(cx+.32*cos(b),0,.34+.32*sin(b)),.022,MT,6)
        if not i%2:bar((cx,0,.34),p,.0045,FR,4)
    bar((cx,-.08,.34),(cx,.08,.34),.025,FR)
rear=(-.55,0,.34);crank=(-.11,0,.31);seat=(-.23,0,.81);fork=(.34,0,.79);frontHub=(.55,0,.34)
for a,b in [(rear,crank),(rear,seat),(crank,seat),(crank,fork),(seat,fork),(fork,frontHub),(seat,(-.26,0,.92)),(fork,(.28,0,1.04)),((.28,-.265,1.04),(.28,.265,1.04))]:
    bar(a,b,.023,FR)
for u in (-1,1):
    bar((.28,u*.265,1.04),(.18,u*.265,1.04),.024,MT)
    bar((-.11,.05*u,.31),(-.11+.13*u,.05*u,.31-.075*u),.011,MT)
    box(-.11+.13*u,.092*u,.3-.075*u,.071,.1,.029,MT)
bar((-.21,0,.31),(-.29,.126,.006),.013,MT)
box(-.25,0,.91,.222,.166,.064,MT)
box(.54,0,.687,.265,.365,.042,FR)
border(.54,0,.265,.365,.736,.152,.015,FR)
border(.54,0,.28,.38,.887,.024,.024,MT)
bike=finish('侧街 · 自行车',(77.2,-89.13,pave),1.23)
ob=bike.copy();col.objects.link(ob);ob.location=(75.31,-110.07,pave);ob.rotation_euler.z=-.36
for j in (1,2,3,4,5):
    if j==3:continue
    ob=bike.copy();col.objects.link(ob)
    ob.location=(77.2+j*.82,-89.1-.13*(j%2),pave);ob.rotation_euler.z=1.38-.067*j
for j in range(7):
    x=76.76+j*.82
    box(x,-89.14,pave,.048,2.05,.012,TR)
    for y in (-89.59,-88.62):cyl(x,y,pave,.033,.68,MT,8)
    bar((x,-89.59,pave+.68),(x,-88.62,pave+.68),.033,MT)
finish('食堂侧街 · 停车架')
group('08 · 宿舍 1—5 栋')
for i,(x,y,h,z) in enumerate([(187,73,22.75,13),(292,72,22.75,14.4),(417,72,22.75,14.4),(392,-6,23.55,14.4)],1):
    z+=.21
    podium(x-2,y-59,x+87,y+5.5,z)
    finish(f'{i} 号公寓 · 室外地台')
    for k in (0,1):
        for j,(a,w) in enumerate([(0,23),(23,32),(55,25)]):
            X=x+3.5*k+a+w/2
            Y=y-8.5-30*k+((0,-5,-10) if k else (0,5,0))[j]
            block(X,Y,z,w,17.1,h-.65,6,round(w/3.87),'廊' if k==0 else '寝',2,entry=False,pilot=int(i in [2,3,4] and j==0))
            if j==1:
                headhouse(X,Y,z+h,16.7,6.23,2.36)
                for t in (-1,1):headhouse(X+t*9.3,Y,z+h,3.22,7.1,2.81)
            if j==2:
                box(X+w/2-.03,Y,z+.01,.62,16.7,h-.05,W)
                for t in range(6):
                    box(X+w/2+.34,Y+3.45,z+1.12+t*(h-.64)/6,.15,1.15,1.67,GL)
            if j==0:
                box(X-w/2+.14,Y,z+.3,1.2,4.5,h-.3)
                for t in range(6):
                    box(X-w/2-.51,Y,z+1.15+t*(h-.6)/6,.12,1.44,1.31,GL)
        for j in range(3):box(x+23+j*15+3.5*k,y-6.3-k*30,z+h,.22,4.3,.47,TR)
    bx=x+18.49
    block(bx,y-23.45,z,8.51,13.1,h-.68,6,2,'幕',3,pilot=1)
    if i!=2:
        block(x+74.74,y-28.5,z,6.6,23.1,h-.68,6,2,'窄',5,pilot=1)
    else:
        block(x+61.1,y-28.25,z,6.9,22.64,h-.68,6,2,'幕',5,pilot=1)
        block(x+80.6,y-8.5,z,7.5,9.4,4.48,1,2,'带',1)
        for dx in (71.2,84.1):
            box(x+dx,y-28,z,.26,14.6,.14,FR)
            for v in range(4):cyl(x+dx,y-34.8+v*4.46,z,.089,4.58,MT,8)
        box(x+77.65,y-28,z+4.51,13.52,14.6,.18,W)
    for t in range(6):
        box(bx-4.35,y-23.5,z+t*(h-.66)/6,1.9,5.81,.24,TR)
        rail([(bx-5.17,y-26.27),(bx-5.17,y-20.73)],z+t*(h-.66)/6+.22)
    for t in (-1,1):box(bx-4.82,y-23.52+2.77*t,z,.48,.45,h-.43,W)
    for a in ((39,) if i==2 else (39,61)):
        box(x+a,y-26.2,z+.07,13,10,.18,GR)
        border(x+a,y-26.2,13,10,z+.23,.27,.31)
    stairs(x-1,y-23,z-.14,5.3,14,.48,4,-pi/2)
    ob=finish(f'{i} 号学生公寓 · 错列双翼')
    ob['图示高度 m']=h;ob['地上层数']=6
# 5 号楼由西侧低连廊连接两排宿舍，四角山墙设竖窗
z=11.61
podium(88,94,172.5,154,z)
for a in range(4):box(120+12.2*a,124,z,10.7,7.8,.26,GR)
finish('5 号公寓 · 室外地台')
for k in range(2):
    for j,(a,b) in enumerate(((91.5,113.5),(113.5,144.8),(144.8,170.25))):
        yy=((106.26,108.23,106.81),(140.19,144.42,140.71))[k][j]
        block((a+b)/2,yy,z,b-a,17.4,21.23,6,round((b-a)/3.97),'寝',0,entry=False)
        if j==1:
            headhouse(129,yy+2.91,z+21.39,18.63,5.37,2.39)
            for x in (119.8,138.2):
                box(x,yy+2.91,z+21.39,1.81,6.32,2.74,TR)
        if j!=1:
            side=-1 if j==0 else 1
            x=a if j==0 else b
            box(x,yy,z,.55,2.71,21.56,W)
            for t in range(6):
                box(x+side*.299,yy,z+t*3.54+1.02,.18,1.23,1.88,GL)
                box(x+side*.396,yy,z+t*3.54+2.37,.08,1.23,.08,FR)
    for j in range(3):box(117+12.1*j,104.6+k*37.6,z+21.43,.37,5.2,.33,TR)
block(106.36,123.21,z,7.54,16.83,7.47,2,2,'幕',4)
facade(102.23,123.2,z,6.1,3.68,3,-pi/2,'门')
box(101.4,123.2,z+3.13,3.1,7.13,.28,TR)
stairs(99.3,123.2,z-.24,7.18,2.8,.31,3,-pi/2)
ob=finish('5 号学生公寓 · 双排与低连廊')
ob['图示高度 m']=21.90;ob['地上层数']=6
group('09B · 可选｜公示 6 号公寓 · 与 09A 绿地互斥',True)
z=8.66
podium(47,-288,103,-177,z)
finish('6 号公寓 · 室外地台')
for j,y in enumerate([-191.1,-231.82,-273.3],1):
    block(75.5,y,z,50.95,19,21.25,6,13,'新寝',2)
    for s in (-1,1):
        box(75.5+s*25.35,y,z,.65,6.3,21.81)
        for k in range(6):box(75.5+s*25.73,y,z+1.1+k*3.51,.16,1.04,1.39,GL)
    headhouse(57,y,z+21.5,8,5.66,2.16)
    finish(f'6 号学生公寓 · {j} 单元')
for i,y in enumerate((-211.4,-252.6)):
    block(56,y,z,12,17,5.75+1.15*i,1+i,4,'幕',4)
    facade(49.61,y,z,14.1,5.36,5,-pi/2,'幕')
    facade(49.27,y,z,4.24,3,2,-pi/2,'门')
    box(49.33,y,z+3.12,2.2,5,.19,FR)
    for j in (-1,1):box(49.74,y+j*7.21,z,.53,.7,5.9)
    box(49.4,y,z+5.33,1.6,15.6,.41,TR)
    for s in (-1,1):
        edge=(-200.6,-241.32)[i] if s<0 else (-222.32,-263.8)[i]
        d=abs(edge-y)-8.48
        yy=(edge+y)/2-4.24*s
        box(54.35,yy,z+3.53,4.48,d,.23,TR)
        box(54.35,yy,z,4.48,d,.07,PA)
        for k in (-1,1):box(54.35+2.02*k,yy,z,.27,.32,3.6,FR)
for j in range(4):box(81.45,-253.2+j*1.26,z,38.7,1.26,.25+.22*j,PA)
finish('6 号公寓 · 入口连廊')
group('09 · 宿舍 7、8 栋')
for i,x,y,w,d,h,z in [(7,189,102,102,53.6,30.65,13.2),(8,310.6,103.95,65.60,39.45,30.75,14.6)]:
    d1=18.6 if i==8 else 20.4
    a=x if i==7 else x+w-d1
    b=x+d1 if i==7 else x+w
    podium(x-2,y-2.5,x+w+2,y+d+1.2,z)
    finish(f'{i} 号公寓 · 室外地台')
    wing(x,y,x+w,y+d1,z,28.95,8,round(w/3.97),'新寝',5)
    wing(a,y+d1,b,y+d,z,28.95,8,5,'新寝',round((d-d1)/3.89))
    for t in (x+7.6,x+w-8.6):
        box(t,y+d1,z,3,.74,30.29,TR)
        for j in range(8):box(t,y+d1+.42,z+j*3.62+1.13,1.22,.11,1.81,GL)
        headhouse(t,y+9,z+29,7.9,5.35,h-29.18)
    if i==7:
        for c in (x+29.2,x+73.64):
            box(c,y-.18,z,6.21,1.1,h,W)
            for l in range(8):
                for q in (-1,0,1):
                    box(c+q*1.48,y-.84,z+1.34+l*3.62,.81,.24,1.15,GL)
                    box(c+q*1.48,y-.992,z+1.91+l*3.62,.82,.067,.051,FR)
        for l in range(8):box(x+91.9,y-.35,z+l*3.62,19.66,1.5,.19,TR)
        for t in (x+83.33,x+95.89):
            box(t,y-1.08,z,1.55,1.47,h-.24,W)
        headhouse(x+10.61,y+37.18,z+29,6.1,18.61,h-29.18)
        for t in range(5):
            box(x-.27,y+21.5+t*6,z,1,1.32,h-.6,TR)
    for u in (-1,1):
        box(x+w/2+u*(w/2-.16),y+.01,z,.68,.64,h,TR)
    box(x+w/2,y,z+28.91,w,.57,h-28.91,TR)
    box(x+w/2,y,z+7.13,w,.49,.31,TR)
    v=x+12.4 if i==8 else x+18.3
    for u in (-1,1):
        box(v+u*6.19,y-1.02,z,.64,2.84,7.48,W)
    for u in range(5):box(v-5.84+u*1.29,y-1.13,z,.21,2.51,7.42,TR)
    facade(v+2.61,y-1.36,z,6.06,3.53,3,style='门')
    facade(v+2.61,y-1.36,z+3.55,6.06,3.83,5,style='幕')
    box(v,y-1.21,z+7.25,13.33,3.28,.53,TR)
    if i==8:
        for j in (0,1,2):
            xx=x+2+j*3.97
            box(xx,y-.11,z+7.34,.39,.68,21.63,TR)
        for j in range(8):
            box(x+w-4.86,y-.22,z+3.62*j,.24,.71,3.62,TR)
            for u in range(5):
                box(x-.23,y+1.86+3.72*u,z+3.62*j+.35, .15,3.41,.63,MT)
                for t in (1.08,1.26):box(x-.29,y+1.86+3.72*u,z+3.62*j+t,.08,3.43,.065,FR)
        box(x+.1,y+8.9,z+28.95,.68,18.6,h-28.95,TR)
    box(v+2.61,y-1.38,z+3.53,6.3,2.88,.19,FR)
    ob=finish(f'{i} 号学生公寓 · L 形')
    ob['图示长边 m']=w;ob['图示总进深 m']=d;ob['图示翼宽 m']=d1;ob['图示总高 m']=h
    ob['地上层数']=8
    assert abs(ob.dimensions.z-h)<.001,(i,ob.dimensions.z,h)
    if i==8:assert abs(w-65.60)<.001 and abs(d-39.45)<.001 and abs(d1-18.60)<.001
group('10 · 可选｜4 号扩建 · 批后方案',True)
z=14.68
for x1,y1,x2,y2 in [(474,-25,500,-6),(478,-65,500,-46),(489,-46,500,-25)]:
    wing(x1,y1,x2,y2,z,27.75,8,round((x2-x1)/3.8),'新寝',5,pilot=1)
for y in (-22,-51):
    box(499,y,z,2.76,3.65,29.45);box(500.48,y,z,.27,1.44,28.2,GL)
finish('4 号扩建｜8F · 竣工状态未核')
group('11 · 南门教职工公寓')
for j,y in enumerate([-569,-529,-489],1):
    z=8.67
    podium(-2,y-10,47,y+11,z)
    finish(f'{j} 号教职工公寓 · 室外地台')
    h=19.8 if j==1 else 23.7
    w=42.2 if j==1 else 43.5
    f=6 if j==1 else 7
    dh=(h-.59)/f
    block(23,y,z,w,15.5,h-.59,f,12,['窗']+['新寝']*(f-1),3)
    for i in range(13):
        x=23+(i-6)*w/12
        box(x,y-7.87,z,.23,.34,h-.59,TR)
        if i%3==0:box(x,y+7.83,z,.34,.26,h-.59,TR)
    box(23,y-7.85,z+dh-.17,w+.44,.64,.26,TR)
    box(21.2,y-8.6,z+dh-.33,4.45,2.1,.23,TR)
    for s in (-1,1):box(21.2+2.02*s,y-9.32,z,.21,.26,dh-.33,FR)
    stairs(21.2,y-10.48,z-.26,4.46,1,.3,2)
    if j>1:
        rect(1,y-17,45,y-11,8.54,.19,RD)
        lot(2,y-14,16,z=8.4)
    headhouse(7,y+3,z+h,6.1,5.5,2.23)
    finish(f'{j} 号教职工公寓')
for x in (-91,-80):
    box(x,-611,7.5,1.45,3.11,7.11)
box(-85.5,-611,14.32,12.52,3,.84)
box(-75,-611,7.6,6.1,4.2,3.94)
facade(-75,-613.17,8.41,5.8,3.13,3,style='带')
box(-75,-611,11.53,6.73,4.88,.24,TR)
facade(-78.32,-611,8.54,4.15,2.91,3,-pi/2,'带')
for u in (-87.65,-80.46):
    box(u,-611,8.55,.33,.33,1.46,MT)
    box((u-84.06)/2,-611,9.58,3.56,.12,.15,FR)
for i in range(10):box(-87.15+.7*i,-604.8,8.755,.27,3.34,.035,LN)
rect(-8,-600,44,-594,8.54,.19,RD)
lot(-7,-597,19,z=8.4)
finish('南门 · 体量推估')


group('12 · 田径场与球场')
def stroke(p,w,z,m=LN,close=False):
    if close:p=p+[p[0]]
    for (x,y),(a,b) in zip(p,p[1:]):
        length=math.hypot(x-a,y-b)
        if length>.001:box((x+a)/2,(y+b)/2,z,length+w*.32,w,.018,m,atan2(b-y,a-x))
def oval(r):
    return [(r*cos(t*pi/72),cy+r*sin(t*pi/72)) for cy,j in [(42.195,0),(-42.195,72)] for t in range(j,j+73)]
z=11.75
prism(oval(48.7),z-3.72,3.72,PA)
for s in (-1,1):
    stairs(s*32,-88.8,8.76,6.3,13.41,2.99,20)
    for t in (-1,1):
        x=s*32+t*3.12
        bar((x,-88.8,9.73),(x,-75.39,12.72),.076,MT)
        for i in range(6):cyl(x,-88.8+i*2.67,8.72+i*.597,.06,1.02,MT,8)
prism(oval(46.26),z,.05,TRK)
prism(oval(36.50),z+.05,.04,FL)
for s in (-1,1):box(41.38*s,0,z-.34,9.76,140,.39,TRK)
for i in range(9):
    r=36.5+1.22*i
    stroke(oval(r),.082,z+.09,LN,True)
    for s in (-1,1):box(s*r,55.2,z+.09,.082,26,.02,LN)
for j in range(8):
    for s in (-1,1):
        t=j*2*pi*1.22/40+.01
        a=36.5+j*1.22
        stroke([(s*r*cos(t),s*(42.195+r*sin(t))) for r in (a,a+1.22)],.13,z+.09)
assert abs(4*42.195+2*pi*36.8-400)<.02
for j in range(13):box(0,(j-6)*8.07,z+.092,66,8.06,.012,FL if j%2 else GR)
border(0,0,66,105,z+.11,.028,.135,LN)
stroke(loop(0,0,9.15,56),.132,z+.11,close=True)
box(0,0,z+.11,66,.154,.03,LN);cyl(0,0,z+.13,.28,.02,LN)
for s in (-1,1):
    for w,h in [(40.32,16.5),(18.32,5.5)]:
        stroke([(-w/2,s*52.5),(-w/2,s*(52.5-h)),(w/2,s*(52.5-h)),(w/2,s*52.5)],.13,z+.12)
    stroke([(9.15*cos(i*pi/90),s*(41.5-9.15*sin(i*pi/90))) for i in range(19,72)],.13,z+.117)
    cyl(0,41.5*s,z+.123,.19,.036,LN)
    for a in (-3.66,3.66):
        bar((a,s*52.5,z+.14),(a,s*52.5,z+2.58),.097,LN)
        bar((a,s*54.7,z+.14),(a,s*52.5,z+2.58),.062,LN)
    bar((-3.66,s*52.5,z+2.58),(3.66,s*52.5,z+2.58),.085,LN)
    for i in range(17):
        a=-3.66+i*.4575
        bar((a,s*54.7,z+.13),(a,s*52.5,z+2.58),.018,LN,4)
    for i in range(6):bar((-3.66,s*(54.7-.37*i),z+.15+.405*i),(3.66,s*(54.7-.37*i),z+.15+.405*i),.015,LN,4)
finish('标准 400 米跑道 · 八道与足球场')
for s in (-1,1):
    for i in range(7):
        x=52.25+i*1.25
        box(x,31*s,11.39,1.26,42,.46+i*.36,PA)
        for j in range(4):
            for k in range(16):
                y=(11+j*10.5+k*.56)*s
                box(x-.16,y,11.85+i*.36,.47,.489,.18,TR)
                box(x+.07,y,11.96+i*.36,.097,.49,.46,FR)
    rail([(60.74,10*s),(60.74,52*s)],14.01)
box(56.4,0,11.39,8.85,18.35,2.22,W)
box(56.4,0,13.61,9.18,18.6,.17,TR)
rail([(52,-9),(52,9)],13.78)
box(59.22,0,13.78,2.42,11,3.24,GL)
for i in range(-2,3):box(57.89,2.74*i,13.78,.21,.16,3.26,TR)
box(58.84,0,17.01,3.61,11.33,.21,TR)
box(-50.65,0,11.34,4.52,6.48,1.17,TR)
rail([(-48.42,-3.16),(-52.8,-3.16),(-52.8,3.16),(-48.42,3.16)],12.51)
stairs(-46.83,0,11.69,3.88,1.64,.82,5,pi/2)
bar((-50.4,0,12.5),(-50.4,0,28.63),.143,FR,16,.071)
for x in (-52,62):
    for y in (-67,-47,47,67):
        cyl(x,y,z-.48,.21,17.5,FR)
        for a in range(4):
            for b in range(2):box(x,y+(a-1.5)*.71,z+16.8+b*.67,.37,.59,.52,TR)
finish('看台与场灯')
sign('梦 想    行 动    智 慧    快 乐',51.89,0,12.62,1.03,-pi/2,'simkai.ttf',MT)
def court(x,y,kind='篮',z=8.69):
    if kind=='篮':
        box(x,y,z-.25,18.6,31.4,.23,RD)
        box(x,y,z-.02,15,28,.03,FL)
        border(x,y,15,28,z+.014,.023,.09,LN)
        box(x,y,z+.017,15,.09,.023,LN)
        stroke(loop(x,y,1.8,24),.08,z+.015,close=True)
        for s in (-1,1):
            box(x,y+11.1*s,z+.02,4.9,5.8,.04,TRK)
            border(x,y+11.1*s,4.9,5.8,z+.06,.022,.1,LN)
            stroke(loop(x,y+8.2*s,1.8,26),.08,z+.065,close=True)
            stroke([(x+6.5*cos(t*pi/40),y+(12.6-6.5*sin(t*pi/40))*s) for t in range(-2,43)],.087,z+.063)
            box(x,y+14.83*s,z,.21,.24,3.17,MT)
            box(x,y+13.84*s,z+3.0,.22,2.18,.21,MT)
            box(x,y+12.86*s,z+2.92,1.87,.13,1.11,TR)
            stroke(loop(x,y+12.54*s,.237,12),.06,z+3.07,MT,True)
    else:
        box(x,y,z-.055,10.97,23.77,.061,FL)
        border(x,y,10.97,23.77,z+.01,.017,.062,LN)
        for s in (-1,1):
            box(x+4.115*s,y,z+.012,.058,23.77,.017,LN)
            box(x,y+6.4*s,z+.012,8.23,.058,.017,LN)
            box(x,y+11.835*s,z+.012,.052,.1,.017,LN)
            cyl(x+s*6.4,y,z,.049,1.074,MT,12)
            for j in range(12):
                b=z+.065+j*.076
                bar((x,y,b),(x+s*6.4,y,b+.151),.009,MT,4)
            bar((x,y,z+.901),(x+s*6.4,y,z+1.053),.028,LN,8)
        box(x,y,z+.014,.055,12.8,.018,LN)
        for j in range(-60,61):box(x+j*.106,y,z+.061,.011,.015,.832+abs(j)*.0025,MT)
        box(x,y,z,.053,.04,.918,LN)
podium(-74,-164,41,-99,8.62,1.1)
for j in range(6):court(-64+19*j,-115.1)
for j in range(3):court(-64+19*j,-147.1)
for j in range(4):
    x=-6.6+13.22*j
    box(x,-142.6,8.62,12.97,21.98,.084,FL)
    border(x,-142.6,9,18,8.708,.022,.092,LN)
    for y in (-145.6,-142.6,-139.6):box(x,y,8.71,9,.094,.026,LN)
    for s in (-1,1):cyl(x+5.23*s,-142.6,8.7,.079,2.59,FR,8)
    for t in range(8):box(x,-142.6,10.14+.14*t,10.5,.05,.019,MT)
    box(x,-142.6,11.13,10.5,.05,.078,LN)
for j in range(16):
    for x in (-74,-13,41):cyl(x,-162.5+j*4.16,8.63,.083,3.75,FR,8)
for x in (-74,-13,41):
    for t in (8.9,10.47,12.38):box(x,-131.3,t,.09,62.4,.074,MT)
finish('室外篮球与排球场 · 9 篮 4 排')
box(22.5,-240,8.33,38.9,37,.34,RD)
border(22.5,-240,39.1,37.2,8.57,.13,.21,PA)
for j in range(2):court(13+19*j,-240,'网')
# 围网北侧两扇门接步道，端线后留出跑动空间。
for y in (-258.3,-221.7):
    for x,x1 in ([(3.3,11.78),(14.22,30.78),(33.22,41.7)] if y>-240 else [(3.3,41.7)]):
        w=x1-x;n=math.ceil(w/3.2)
        for j in range(n+1):cyl(x+j*w/n,y,8.5,.068,4.38,MT,8)
        for t in (8.74,10.52,12.85):bar((x,y,t),(x1,y,t),.054,MT)
        for j in range(20):box(x+w/2,y,8.71+j*.21,w,.018,.022,MT)
        for j in range(round(w/.21)):box(x+.11+j*.21,y,8.71,.018,.019,4.14,MT)
for s in (-1,1):
    x=22.5+19.2*s
    for i in range(13):cyl(x,-258.3+i*3.05,8.38,.079,4.48,MT)
    for t in (8.74,10.52,12.85):bar((x,-258.3,t),(x,-221.7,t),.062,MT)
    for j in range(20):box(x,-240,8.7+j*.21,.02,36.6,.024,MT)
    for j in range(179):box(x,-258.2+j*.204,8.7,.021,.018,4.16,MT)
    for y in (-254,-240,-226):
        cyl(x,y,8.46,.104,7.52,MT)
        bar((x,y,15.57),(x-s*1.39,y,16.27),.064,FR)
        box(x-s*1.42,y,16.18,.79,.5,.19,TR)
for x in (13,32):
    for t in (11.32,12.84):box(x,-221.7,t,2.45,.083,.088,MT)
    for j in range(9):box(x-1.12+j*.28,-221.7,11.4,.034,.034,1.44,MT)
    for j in range(4):box(x,-221.7,11.64+j*.28,2.44,.046,.034,MT)
    box(x,-221.61,11.52,1.53,.143,.94,W)
    sign('0'+str(1 if x==13 else 2),x,-221.485,12,.65,pi,mat=SH)
    box(x,-221.07,8.42,2.6,1.53,.19,PA)
    for a in (-1,1):
        box(x+a*1.22,-221.19,8.64,.075,1,.065,MT)
        box(x+a*1.22,-221.19,10.62,.075,1,.065,MT)
        box(x+a*1.22,-220.69,8.64,.077,.078,2,MT)
        for j in range(6):box(x+a*1.22,-221.61+j*.17,8.64,.025,.025,2,MT)
for x in (4.35,21.74,23.26,40.65):
    for y in (-245,-235):
        for a in (-.7,.7):box(x,y+a,8.67,.46,.095,.4,MT)
        for a in (-.17,0,.17):box(x+a,y,9.07,.15,1.92,.06,TR)
finish('网球场 · 2 片')
# 用户地图所示风雨球场，沿 8 号楼东侧球场放置
for j in range(6):court(392+19.2*j,116,'篮',14.7)
# 四个连续场地的弧形顶棚，两片露天场地保留在棚外。
for j in range(11):
    x=382.6+j*7.64
    for s in (-1,1):
        box(x,116+s*17.7,14.32,.38,.38,6.98,FR)
        box(x,116+s*17.7,14.39,.68,.68,.92,W)
        bar((x,116+s*17.7,19.24),(x,116+s*15.54,21.41),.098,FR)
    for i in range(20):
        a,b=i*1.8-18,i*1.8-16.2
        u,v=24.96-.011*a*a,24.96-.011*b*b
        for z in (0,-.82):bar((x,116+a,u+z),(x,116+b,v+z),.097,FR)
        bar((x,116+a,u-.82*(i%2)),(x,116+b,v-.82*((i+1)%2)),.061,FR)
        if not j:
            quad((382,116+a,u+.1),(459.6,116+a,u+.1),(459.6,116+b,v+.1),(382,116+b,v+.1),TR)
            bar((382,116+a,u),(459.6,116+a,u),.093,FR)
    for s in (-1,1):
        if j%2==0:
            box(x,116+s*8.9,22.97,1.86,.42,.21,FR)
for s in (-1,1):box(420.8,116+s*17.92,20.65,77.73,.29,.9,W)
finish('风雨球场 · 棚跨估算')
group('13 · 亭廊与鹿苑')
def pavilion(x,y,z,w):
    for a in (-1,1):
        for b in (-1,1):box(x+a*w*.39,y+b*w*.39,z-1.38,.53,.53,1.48,FR)
    box(x,y,z,w,w,.39,PA)
    for i in (-1,1):
        for j in (-1,1):box(x+i*w*.38,y+j*w*.38,z+.36,.31,.31,3.72,FR)
    for l in (0,1):
        r=w*(.71-.25*l);t=z+4+1.09*l
        box(x,y,t-.18,2*r,2*r,.26,MT)
        p=[(x-r,y-r),(x+r,y-r),(x+r,y+r),(x-r,y+r)]
        for i in range(4):
            a,b=p[i-1],p[i]
            q=(x,y,t+1.49)
            quad((*a,t),(*b,t),q,q,W)
            bar((*a,t),q,.088,TR)
            for j in range(1,16):
                u=j/16;xx=a[0]+u*(b[0]-a[0]);yy=a[1]+u*(b[1]-a[1])
                bar((xx,yy,t+.05),(x+(xx-x)*.1,y+(yy-y)*.1,t+1.39),.038,TR,5)
        for s in (-1,1):
            box(x,y+s*(r-.07),t-.24,2*r,.15,.15,TR)
            box(x+s*(r-.07),y,t-.24,.15,2*r,.15,TR)
            box(x,y+s*w*(.38-.151*l),t-.48,w*(.88-.26*l),.26,.38,FR)
            box(x+s*w*(.38-.151*l),y,t-.48,.26,w*(.88-.26*l),.38,FR)
            for j in (-1,1):
                box(x+s*w*.23,y+j*w*.23,z+4,.18,.18,1.19,FR)
    for s in (-1,1):
        for i in range(21):
            v=w*(i-10)*.035
            box(x+s*w*.4,y+v,z+.38,.069,.079,.95,TR)
            if s==-1 or abs(v)>1.82:box(x+v,y+s*w*.4,z+.38,.069,.079,.95,TR)
        box(x+s*w*.4,y,z+1.34,.17,w*.82,.14,FR)
        box(x,y+s*w*.4,z+1.34,w*.82,.17,.14,FR)
        box(x+s*w*.331,y,z+.77,.71,w*.74,.11,W)
        for k in (-1,1):
            bar((x+s*w*.38,y+k*w*.38,z+2.94),(x+s*w*.38,y+k*w*.27,z+3.67),.102,FR)
            bar((x+s*w*.38,y+k*w*.38,z+2.94),(x+s*w*.27,y+k*w*.38,z+3.67),.102,FR)
    box(x,y,z+.33,w+.22,w+.22,.074,FR)
    for k in (-1,1):rail([(x+k*w*.4,y-w*.4),(x+k*w*.4,y+w*.4)],z+.39,.85)
pavilion(-232,-401,1.11,7.42)
box(-226.7,-396.6,1.09,3.12,10,.4,PA,-.86)
for j in range(21):box(-230.35+.36*j,-399.8+.31*j,1.49,3.11,.052,.022,FR,-.86)
stairs(-218.45,-389.48,.12,3.12,5.89,1.35,8,pi-.86)
for s in (-1,1):
    rail([(-229.42+s,-398.93-s),(-222.91+s,-393.34-s)],1.45)
    bar((-222.91+s,-393.34-s,2.53),(-218.45+s,-389.48-s,1.19),.055,MT)
    for t in (0.5,1):
        box(-222.91+s+t*4.46,-393.34-s+t*3.86,1.41-t*1.34,.077,.077,1.12,MT)
    rail([(-235.1,-401+2.91*s),(-229.2,-401+2.91*s)],1.5,.94)
finish('天鹅湖 · 重檐方亭与栈桥')
pavilion(-120,161,el(-120,161)-.27,6.1)
pavilion(-121,-472,el(-121,-472)-.12,5.5)
finish('山亭')
for x,y in [(-155,6),(-172,39)]:
    z=el(x,y)-1.77
    box(x,y+.63,z,17,6.74,4.88)
    box(x,y-3.5,z,17,1.01,1.77)
    box(x,y-3.5,z+4.44,17,1.01,.44)
    for side in (-1,1):box(x+8.37*side,y-3.43,z,.26,1.17,4.7)
    for i in range(5):
        u=x-6.56+i*3.28
        b=1.8 if i in (1,3) else 2.51
        for side in (-1,1):box(u+1.45*side,y-3.52,z+1.77,.39,1.1,2.84)
        box(u,y-2.92,z+1.78,2.61,.19,2.7,SH)
        if i not in (1,3):box(u,y-3.64,z+1.77,2.57,.81,.74)
        box(u,y-4.15,z+b-.06,2.69,.36,.09,TR)
        if i not in (1,3):
            for j in range(9):box(u+.27*(j-4),y-3.91,z+b,.077,.1,4.54-b,FR)
        else:
            box(u,y-4.65,z+1.69,2.69,1.33,.11,PA)
    for i in range(6):box(x+(i-2.5)*3.28,y-4.09,z+.32,.32,.38,4.55,TR)
    for s in (-1,1):
        box(x,y+s*4.87,z+4.61,18.08,.21,.19,FR)
        for i in range(13):
            d=.37*i
            bar((x-9,y+s*(4.91-d),z+4.728+d*.571),(x+9,y+s*(4.91-d),z+4.728+d*.571),.035,TR,6)
    for i in (-1,1):
        a=x+i*8.46
        quad((a,y-4.53,z+4.67),(a,y+4.53,z+4.67),(a,y,z+7.5),(a,y,z+7.5),W)
    for j in range(50):
        for i in (-1,1):
            a=x-8.91+j*.36
            bar((a,y-4.91*i,z+4.76),(a,y,z+7.53),.021,TR,5)
    for s in (-1,1):
        quad((x-9,y-4.9*s,z+4.71),(x+9,y-4.9*s,z+4.71),(x+9,y,z+7.52),(x-9,y,z+7.52),TR)
    bar((x-9,y,z+7.52),(x+9,y,z+7.52),.18,FR)
for a,b in zip([(-184,-10),(-137,-10),(-137,53),(-184,53)],[(-137,-10),(-137,53),(-184,53),(-184,-10)]):
    n=round(math.dist(a,b)/2.5)
    for j in range(n):
        x=a[0]+(b[0]-a[0])*j/n;y=a[1]+(b[1]-a[1])*j/n
        u=x+(b[0]-a[0])/n;v=y+(b[1]-a[1])/n
        box(x,y,el(x,y),.17,.17,1.61,FR)
        for h in (.64,1.34):bar((x,y,el(x,y)+h),(u,v,el(u,v)+h),.062,FR)
        for t in range(1,12):
            xx=x+(u-x)*t/12;yy=y+(v-y)*t/12
            box(xx,yy,el(xx,yy)-.1,.079,.079,1.56,FR)
finish('鹿苑 · 棚舍与围栏')


# 招生网鹿苑合照中的鹿作为近景尺度参照，成群位置为示意。
def oval_part(p,q,r,w,m=W):
    org=Vector(p);axis=Vector(q)-org
    side=axis.cross(Vector((0,0,1)))
    if side.length<.001:side=Vector((0,1,0))
    side.normalize()
    up=axis.normalized().cross(side)
    k=len(vs);start=len(fs)
    vs.append(p)
    for j in range(1,9):
        t=j*pi/9;c=org+.5*(1-cos(t))*axis
        for i in range(12):
            a=i*pi/6
            vs.append(tuple(c+sin(t)*(side*r*cos(a)+up*w*sin(a))))
    vs.append(q)
    for i in range(12):
        a=k+1+i;b=k+1+(i+1)%12
        face((k,b,a),m)
        for j in range(7):
            face((a,b,b+12,a+12),m)
            a+=12;b+=12
        face((a,b,k+97),m)
    rounded.append((start,len(fs)))
for idx,(x,y,az,grazing) in enumerate([(-159.15,-2.31,-.63,1),(-157.81,-3.49,-1.18,1),(-156.2,-2.54,-.63,0),(-154.52,-3.27,-2.18,1),(-153.14,-1.62,-.63,1)],1):
    oval_part((-.54,0,.91),(.55,0,.90),.202,.243)
    oval_part((-.45,0,1.063),(-.28,0,.541),.177,.177)
    oval_part((.367,0,1.11),(.334,0,.69),.164,.16)
    oval_part((-.18,0,.947),(.451,0,.872),.189,.231)
    oval_part((-.36,0,.98),(-.65,0,.8),.066,.064,TR)
    for s in (-1,1):
        for a in (-1,1):
            u=.35*a
            h=s*.124
            e=u+.095*a*s+(.065 if grazing and a==1 else 0)
            f=(u+.086*a,h,.91)
            g=(u-.085*a,h,.63)
            k=(u-.103 if a<0 else u+.027*s,h,.40)
            ankle=(e,h,.097)
            oval_part((f[0]-.043*a,f[1]*.78,f[2]+.06),(g[0],h,.529),.082 if a<0 else .074,.092 if a<0 else .083)
            bar(g,k,.053,W,8,.037)
            oval_part((k[0],h,.451),(k[0],h,.345),.039,.040)
            bar(k,ankle,.032,W,8,.023)
            oval_part((e-.022,h,.114),(e+.067,h,.003),.038,.037,FR)
    v=(.77,0,.268) if grazing else (.65,0,1.38)
    n=(.95,0,.086) if grazing else (.935,0,1.257)
    bar((.344,0,.932),v,.154,W,12,.083)
    oval_part((.307,0,1.017),v,.107,.123)
    oval_part((v[0]-.114,0,v[2]+.076),n,.094,.107)
    bar(v,n,.091,W,12,.064)
    oval_part((n[0]-.032,0,n[2]+.015),(n[0]+.047,0,n[2]-.023),.058,.042,MT)
    for s in (-1,1):
        oval_part((v[0],.04*s,v[2]+.036),(v[0]-.10,s*.186,v[2]+.16),.039,.047)
        d=.042 if grazing else 0
        oval_part((v[0]+.074,s*.089,v[2]-d),(v[0]+.104,s*.089,v[2]+.014-d),.011,.018,SH)
    deer=finish('鹿苑 · 比例参照 %02d'%idx,(x,y,el(x,y)),az)
    deer.scale=(1,1,1) if idx!=3 else (.91,)*3
for x,y in [(-158.4,-2.94),(-157.5,-4.41),(-155,-4.0),(-152.3,-2.23)]:
    for j in range(11):
        t=2*pi*j/11
        oval_part((x,y,16.56),(x+.44*cos(t),y+.39*sin(t),16.61+.043*(j%3)),.049,.013,GR)
finish('鹿苑 · 饲草')
group('14 · 绿化示意｜可隐藏')
# 树冠的几何轮廓只表示林带疏密
def crown(x,y,z,r,rz,m=TREE):
    start=len(fs)
    n=9;phase=rng.random()*pi;k=len(vs)
    vs.append((x,y,z-rz))
    for l,(u,v) in enumerate([(.68,-.7),(1,-.26),(.93,.29),(.63,.75)]):
        for i in range(n):
            a=(i+l*.36)*2*pi/n+phase
            b=u*r*rng.uniform(.86,1.14)
            vs.append((x+b*cos(a),y+b*sin(a),z+(v+rng.uniform(-.12,.12))*rz))
    vs.append((x,y,z+rz))
    for i in range(n):
        a=k+1+i;b=k+1+(i+1)%n
        face((k,b,a),m)
        for j in range(3):
            face((a,b,b+n,a+n),m)
            a+=n;b+=n
        face((a,b,k+4*n+1),m)
    rounded.append((start,len(fs)))
for u in (-7.92,11.03):
    crown(u,-4.84,1.33,.49,.43,TR)
    crown(u,-4.91,1.58,.36,.57,TR)
    crown(u,-5.15,1.98,.39,.37,W)
    for j in range(10):
        a=j*pi/5
        crown(u+.32*cos(a),-5.01,2+.28*sin(a),.14,.15,TR)
    for j in (-1,1):
        crown(u+.15*j,-5.43,2.04,.047,.046,MT)
        bar((u+.22*j,-5.06,1.69),(u+.21*j,-5.27,1.08),.112,TR)
        crown(u+.24*j,-5.29,1.09,.16,.106,TR)
        crown(u+.26*j,-5.05,2.26,.105,.13,TR)
    crown(u,-5.46,1.95,.16,.101,TR)
finish('正门石狮 · 轮廓示意',G,A)
for j in range(5):
    r=5.64+j*.54
    for k in range(38):
        a=pi*.06+pi*.88*k/37
        crown(r*cos(a),-r*sin(a)*.68-.23,.21,.53,.29,GR if j%2 else TREE)
for k in range(24):
    a=k*2*pi/24
    crown(4.86*cos(a),1.54*sin(a)+.89,.07,.49,.26,TREE)
finish('校训石 · 弧形花床',M,A)
def palm(x,y,h):
    z=el(x,y)+.16
    bar((x,y,z-.54),(x,y,z+h),.246,BARK,10,.156)
    for j in range(5):cyl(x,y,z+h-.78+j*.154,.25,.073,FR,9)
    for j in range(17):
        a=j*2.4
        r=rng.uniform(1.55,2.24)
        t=1.52-.147*j
        prev=None
        for k in range(6):
            v=k*.2
            cx=x+r*cos(a)*v;cy=y+r*sin(a)*v;cz=z+h+sin(v*pi)*.71+v*t
            w=.013+.26*sin(pi*v)
            p=(cx+w*sin(a),cy-w*cos(a),cz-.26*w)
            q=(cx-w*sin(a),cy+w*cos(a),cz-.26*w)
            mid=(cx,cy,cz+.39*w)
            if prev:
                l,m,b=prev
                quad(l,p,mid,m,TREE);quad(m,mid,q,b,TREE)
            prev=p,mid,q
def tree(x,y,h,z=None,thin=False):
    if z is None:z=el(x,y)
    r=(.176 if thin else .365)*h
    cyl(x,y,z-.75,h*.021,.75+h*.67,BARK,6)
    for j in range(3):
        a=j*2.094+rng.random()*.7
        xx=x+r*.47*cos(a);yy=y+r*.47*sin(a)
        bar((x,y,z+h*.32),(xx,yy,z+h*.61),h*.014,BARK,5,.045)
        crown(xx,yy,z+h*.61,r*rng.uniform(.5,.78),h*(.245 if thin else .236))
    crown(x,y,z+h*.764,r*.79,h*(.34 if thin else .27))
def hedge(p,z,r=.57):
    for a,b in zip(p,p[1:]):
        n=max(1,round(math.dist(a,b)/r))
        for j in range(n):
            x=a[0]+(b[0]-a[0])*j/n;y=a[1]+(b[1]-a[1])*j/n
            crown(x,y,z(x,y) if callable(z) else z,r,r*.84,GR)
def row(a,b,n,h,thin=False):
    for j in range(n):
        tree(a[0]+(b[0]-a[0])*j/(n-1),a[1]+(b[1]-a[1])*j/(n-1),h*rng.uniform(.84,1.15),thin=thin)
for s in (-1,1):
    for i in range(7):
        x=-312.4+5.85*i; y=-214+.129*(x+324)+s*5.53
        palm(x,y,rng.uniform(4.26,5.15))
    row((-344,-337+16*s),(-341,-337+37*s),5,7.58)
    for j in range(4):
        x=-314.6+8.86*j
        y=-214+.129*(x+324)+s*8.21
        crown(x,y,el(x,y)+.62,.84,1.15,TREE)
    row((-327,-337+20*s),(-325,-337+45*s),4,8.6)
    row((-307,-339+13*s),(-301,-339+27*s),4,7.58)
    hedge([(-321,-337+16*s),(-325,-337+11*s),(-330,-338+10*s),(-342,-339+10*s)],lambda x,y:el(x,y)+.54,1.03)
    hedge([(-318,-338+15*s),(-320,-337+30*s)],lambda x,y:el(x,y)+.73,1.18)
    for u in (12.6,15.5,18.1):crown(-324,-337+u*s,1.16,1.53,1.52)
    for v in (-310,-304,-298):
        y=-338+.128*(v+316)+s*7.41
        tree(v,y,7.4)
        cyl(v+1.55,y,el(v,y)-.3,.078,5.87,MT)
        bar((v+1.55,y,5.53),(v+1.5,y-s*.86,5.75),.07,FR)
        box(v+1.5,y-s*1.02,5.65,.38,.67,.18,TR)
    hedge([(-309,-339+9*s),(-296,-341+10*s)],lambda x,y:el(x,y)+.49,.78)
    row((-341,-303 if s<0 else -165),(-360,-249 if s<0 else -115),9,8.86)
    hedge([(-309,-214+9.2*s),(-280,-208+9.2*s)],lambda x,y:el(x,y)+.57,.89)
for i in range(10):
    x,y=-258+3.65*cos(i*.628),-419+8.5*sin(i*.628)
    crown(x,y,1.1,1.75,.9,TREE)
for j in range(7):
    a=2*pi*j/7
    palm(-258+3.1*cos(a),-419+5.61*sin(a),3.8+rng.random()*1.4)
def willow(x,y):
    z=el(x,y);h=rng.uniform(6.3,8.41)
    bar((x,y,z-.51),(x+.3,y,z+h*.71),.24,BARK,8,.13)
    for j in range(7):
        a=2*pi*j/7
        xx=x+cos(a)*2.12;yy=y+sin(a)*2.12
        bar((x+.22,y,z+h*.52),(xx,yy,z+h*.93),.125,BARK,6,.056)
        crown(xx,yy,z+h*.87,1.39,1.73)
        for k in range(4):
            b=a+(k-1.5)*.38
            crown(xx+.97*cos(b),yy+.97*sin(b),z+h*.63,.43,rng.uniform(1.72,3.21))
    crown(x,y,z+h,1.96,1.32)
for x,y in [(-117,49),(-83,55),(-64,49),(-121,20),(-98,16),(-82,14),(-70,3),(-277,-382),(-256,-376),(-221,-404),(-245,-459),(-293,-453)]:
    willow(x,y)
for i in range(12):
    a=(i+.5)*pi/6
    tree(-181+21*cos(a),-340+21*sin(a),4.3+.51*(i%3))
for t in range(7):
    palm(-238+3.46*t,-275+2.4*sin(t*.49),4.7)
for t in range(5):
    crown(-234.37,-294+t*2.93,5.34,1.28,1.24)
for i in (-1,1):
    for k in range(3):
        crown(-331-k*4,-337+14*i,1.29,1.8,1.64,TREE)
finish('校门绿篱与圆顶楼棕榈道')
for i in (-1,1):
    for j in range(2):
        y=-186+18*j
        for t in (0,1,2):
            a=-180+i*(21+t*.8)
            tree(a,y+t*5.4+.5,5.5+t*.58,garden(y+t*5.4))
        p=smooth([(AX+i*x,y+v) for x,v in ((8.9,11.7),(9.9,10.1),(13.2,8.5),(19.6,10.4),(22.8,9.8),(21.9,7.65),(19.5,5.87),(16.6,5.21),(14.8,6.74))],3)
        hedge(p,lambda x,y:garden(y)+.28,.76)
        hedge([(x,y-.78) for x,y in p],lambda x,y:garden(y)+.27,.61)
        hedge([(AX+i*8.36,y+.23),(AX+i*8.36,y+12)],lambda x,y:garden(y)+.23,.43)
        for k in range(4):
            crown(AX+i*(11+2.2*k),y+2.75,garden(y+2.75)+.26,.55,.59,TREE)
        if i==1:
            for k in range(20):
                t=y+.39+.589*k
                for v in (-.45,0,.45):crown(AX+v,t,garden(t)+.54,.45,.37,GR)
            for t in (y+1.34,y+4.4,y+7.5,y+10.55):
                crown(AX,t,garden(t)+.79,.48,.45)
        for k in (0,1):
            x=-180+i*9.41;t=y+1.45+9.8*k;z=garden(t)
            cyl(x,t,z-.4,.09,4.99,MT,8)
            cyl(x,t,z,.19,.46,FR)
            for v in range(6):
                a=v*pi/3
                bar((x,t,z+4.18),(x+.6*cos(a),t+.6*sin(a),z+4.67),.035,FR)
                crown(x+.6*cos(a),t+.6*sin(a),z+4.87,.179,.213,TR)
            crown(x,t,z+5,.23,.26,TR)
    row((-181+i*5.4,-317),(-181+i*6,-246),10,6.41,True)
    row((-313,-337+9.9*i),(-306,-336+9.9*i),2,6.3)
    row((-4.35+i*21,-280),(-4.35+i*21,-263),3,5.5)
    tree(-3.88,-348.52+i*6.2,6.6,9.08)
for a,b,n,h in [
    ((-271,-218),(-199,-218),9,7),((-165,-218),(-105,-218),8,6.4),((-291,-95),(-141,-94),18,6),
    ((-64,-89),(-40,-89),5,5.7),((-56,-68),(-56,60),15,6.1),((-75,-177),(-75,-118),8,5.9),
    ((-6,-286),(-6,-222),9,5.6),((-6,-435),(-6,-362),10,6.6),((-5,-337),(-5,-308),5,6.9),((98,-296),(99,-402),14,6.6),
    ((154,-145),(154,-90),8,6.2),((170,-43),(170,56),14,7.4),((75,-43),(75,-3),8,7.12),((75,15),(75,48),7,7.4),
    ((189,81),(260,81),10,5.8),((293,81),(486,81),24,6.6),((191,16),(267,16),9,5.8),
    ((183,-1),(357,-1),22,7.1),((389,-66),(473,-67),11,6.8),((102,91.5),(270,91.5),20,6),
    ((294,94),(308,94),3,5.2),((336,94),(489,94),19,5.4),((189,165),(226,165),6,7.2),((326,164),(489,164),18,8),
    ((-234,-349),(-187,-349),7,7),((-153,-349),(-36,-349),16,7),((-22,-367),(-22,-438),8,7),
    ((-64,-583),(-23,-583),6,6),((2,-583),(45,-583),6,6),((-275,-100),(-238,-100),6,5.4)]:
    row(a,b,n,h)
for x,y in [(177,114),(230,137),(364,146),(197,94),(260,96),(-237,-213),(-202,-214),(-160,-214),(-121,-214),(-189,-320),(-189,-257),(-28,-220),(74,26),(74,-15),(58.2,-101.5),(72,-144),(44,-153)]:
    z=el(x,y)
    cyl(x,y,z-.33,.091,6.52,FR)
    for d in (-1,1):
        bar((x,y,z+5.9),(x+d*1.27,y,z+6.53),.063,FR)
        box(x+d*1.33,y,z+6.49,.66,.28,.16,TR)
for i in (-1,1):
    row((-180+8.75*i,-193),(-180+8.75*i,-190),2,5.18,True)
    for j in range(6):
        a=-181+i*7.74;b=-303+j*11.7
        hedge([(a,b),(a,b+6.8)],lambda x,y:el(x,y)+.5,.81)
for j in range(2):
    hedge([(-266,-193.7+j*2.41),(-208,-193.7+j*2.41)],5.84,.67)
    hedge([(-154,-193.7+j*2.41),(-95,-193.7+j*2.41)],5.84,.67)
finish('道路行树与中轴花园')
def distance(p,a,b):
    u,v=b[0]-a[0],b[1]-a[1]
    dx,dy=p[0]-a[0],p[1]-a[1]
    t=max(0,min(1,(dx*u+dy*v)/(u*u+v*v+.0001)))
    return hypot(dx-t*u,dy-t*v)
patches=[(-218,83,-57,245,550),(-214,63,-144,146,95),(-61,105,61,234,225),(84,183,217,209,55),(-211,-85,-131,-14,105),(-130,-83,-65,-23,93),(-152,-16,-132,63,29),(-160,-326,-31,-245,127),(-158,-391,-30,-353,52),(-240,-389,-194,-357,15),(-251,-537,-40,-418,310),(-300,-459,-260,-357,55),(-288,-316,-263,-246,20),(-315,-182,-285,-118,14),(-137,-231,-61,-208,27),(173,-162,374,-11,312),(77,-98,88,-72,6),(123,49,165,73,8),(-265,-266,-190,-235,18),(-73,-552,-36,-480,24),(-125,-387,-56,-356,30),(-10,105,36,151,14)]
patches+=[(-322,-327,-197,-235,265),(-254,-365,-214,-312,67),(-209,-397,-29,-222,360),(-356,-390,-307,-356,65),(-292,-504,-221,-471,41),(-95,-491,-6,-464,53),(-252,-422,-70,-379,85),(-35,-580,-19,-486,26),(-89,-198,30,-165,58),(-79,-292,-34,-203,67),(-306,-135,-224,-102,19),(-200,-84,-151,-16,52),(-176,57,-101,188,87),(-355,-315,-344,-122,35),(-255,136,-210,282,145),(88,160,174,221,94),(322,163,476,202,82),(491,124,634,177,131),(513,-64,523,121,45),(180,-147,365,-14,136),(-201,-430,-62,-383,64),(-274,-549,-137,-469,119),(-348,-439,-317,-369,60),(521,97,775,153,316),(362,135,505,174,108),(115,175,207,223,71)]
for idx,(x1,y1,x2,y2,num) in enumerate(patches):
    for _ in range(num):
        x,y=rng.uniform(x1,x2),rng.uniform(y1,y2)
        if not at_y(left,y)+6<x<at_y(right,y)-6:continue
        if (x+260)**2+(y+420)**2<48**2 or (x+217)**2+(y+288)**2<22**2 or (x+181)**2+(y+340)**2<23**2:continue
        if any(distance((x,y),a,b)<w/2+2.7 for r,w in roads if min(t[0] for t in r)-12<x<max(t[0] for t in r)+12 for a,b in zip(r,r[1:])):continue
        if -201<x<-167 and -336<y<-207:continue
        if -190<x<-170 and -389<y<-300 or -353<y<-332 and -260<x<0:continue
        if -333<x<-310 and -327<y<-119:continue
        if -343<x<-289 and -356<y<-321:continue
        if -306<x<-280 and -185<y<-116:continue
        if -206<x<-176 and -303<y<-268:continue
        if -296<x<-255 and -365<y<-310:continue
        if -56<x<51 and -447<y<-418 or -24<x<104 and -465<y<-312:continue
        if -184<x<-170 and -235<y<-197:continue
        if 165<x<520 and 78<y<162:continue
        if -75<x<103 and -160<y<-74:continue
        if -312<x<-285 and -124<y<-111:continue
        if -195<x<-131 and -14<y<58:continue
        if (x+121)**2+(y+472)**2<7.9**2 or (x+120)**2+(y-161)**2<7.9**2:continue
        if -307<x<-278 and -182<y<-122:continue
        if -331<x<-276 and -221<y<-193:continue
        h=rng.uniform(4.74,11.86)
        if -219<x<-130 and abs(y+401-.139*(x+232))<.27*(x+232):
            h*=.3
        tree(x,y,h,thin=rng.random()<.14)
    if vs:finish('林地 %02d'%(idx+1))
for a,b,n,h in [((-73,-615),(46,-615),20,5.9),((-68,-601),(-27,-601),7,6.1),
                ((-6,-562),(-6,-516),7,6.5),((54,-577),(54,-482),14,7),
                ((-71,-580),(-71,-527),8,6),((-209,-54),(-202,-12),6,7.8),
                ((-243,-36),(-239,-3),6,8.4),((-237,-30),(-216,-28),5,6.85),
                ((-112,49),(-88,56),6,7.81),((-115,18),(-90,15),7,7.62)]:
    row(a,b,n,h)
for x,y in [(-96,51),(-75,53),(-96,20),(-108,19),(-101,52),(-115,50),(-84,19)]:
    willow(x,y)
row((-77,54),(-60,56),6,8)
row((-103,54),(-77,55),8,9)
row((-98,18),(-74,13),6,8)
for x,y,h in [(-163.3,.76,5.31),(-152.1,.46,4.32),(-147.2,1,4.61),(-179,29,5.0)]:
    palm(x,y,h)
for x,y in [(-181,24),(-178,20),(-168,13),(-173,5),(-169,2),(-142,26),(-141,17),(-157,43),(-164,49),(-177,-4)]:
    tree(x,y,rng.uniform(6.6,9.6))
for x in range(-173,-141,5):
    tree(x,14.3+rng.uniform(0,4),rng.uniform(8.84,12.4))
for x in range(9,94,7):
    if 42<x<56:continue
    y=-452.68+.377*x
    tree(x,y,rng.uniform(4,6),8.77)
    box(x,y,8.76,2.31,2.31,.12,GR)
finish('校界和湖岸行树')
# 食堂街角绿化，入口平台与通道留空。
group('07D · 食堂街角绿化')
def planter(x,y,w,d,h):
    box(x,y,pave-.09,w,d,.38,GR)
    border(x,y,w+.2,d+.2,pave,.384,.17,W)
    border(x,y,w+.29,d+.29,pave+.38,.076,.27,TR)
    tree(x,y,h,pave+.28)
    for j in range(round(w*d*1.58)):
        u=x+rng.uniform(-w/2+.33,w/2-.33);v=y+rng.uniform(-d/2+.33,d/2-.33)
        crown(u,v,pave+.48,rng.uniform(.27,.47),rng.uniform(.25,.56),GR if j%3 else TREE)
for x,y,w,d,h in [(83.68,-89.8,4.71,2.14,5.63),(85.72,-77.14,4.17,3.16,5.32),
                  (92.16,-76.47,2.04,2.67,4.75),(144.26,-77.78,2.43,4.56,5.7),
                  (148.25,-88.35,4.2,4,6.7),(146.8,-81.24,3.82,4.2,6.75),
                  (70.48,-135.76,5.06,2.37,4.62),
                  (68.23,-144.46,2.07,6.5,5.53),(78.86,-149.47,7.22,2.13,5.34),
                  (85.61,-155.96,5.14,3.04,5.56),(98.48,-158.14,7.55,2.46,5.46),
                  (143.24,-158.19,6.41,2.37,6.04)]:
    planter(x,y,w,d,h)
for a,b,n,h in [((59,-99),(58,-110),3,5.92),((54.7,-125.9),(48.1,-144.8),5,5.36),
                ((64,-158.5),(73.56,-159.56),3,5.73),((101,-160.1),(103.96,-159.32),2,4.57),
                ((137,-54.38),(147,-54.38),3,5.48),((94.88,-55.35),(111.85,-55.35),4,5.32)]:
    row(a,b,n,h)
for j in range(10):
    x=46.2+rng.uniform(-1.22,1.5)
    y=-103.82-j*4.51
    if -126<y<-115:continue
    tree(x,y,rng.uniform(4.94,7.14))
for p in [[(43,-101),(43,-116)],[(43,-127),(43,-144),(45.43,-149.36)],
          [(57.12,-101),(56,-112),(55.36,-116)],[(54,-127),(50,-138),(45.56,-146.09)]]:
    hedge(p,8.96,.83)
for p in [[(86,-163.08),(103,-163.08)],[(115,-162.76),(123,-162.86)],[(133,-162.79),(144,-162.7)]]:
    hedge(p,8.97,.68)
# 新增花池单独取随机数，保持球场步道和贺胜路原有树位。
street_rng=rng
rng=random.Random(507)
for x,y in ((90.28,-57.16),(85.51,-58.55),(151.65,-52.92),(107.82,-49.57),(141.61,-49.57),
            (103.64,-50.7),(111.61,-51.2),(137.16,-50.06),(148.32,-49.22),(99.88,-50.2)):
    tree(x,y,5.27)
for bed in [(87.29,-81.7,4.32,3.06,5.34),(148.37,-94.93,3.64,3.08,5.66),(148.42,-100.52,3.42,3.08,5.04),
            (73.49,-109.14,3.19,3.64,4.91),(74.3,-94.63,3.05,3.19,4.75),(77.96,-140.64,4.12,5.71,5.67)]:
    planter(*bed)
rng=street_rng
finish('食堂与篮球场 · 街树、花池和树篱')
# 先按用户手绘图与校方航拍展示两片网球场后的绿地，公示 6 号楼独立保留。
group('09A · 网球场东侧绿地｜与 09B 公寓择一')
walks=[
    ([(49,-169),(48,-183),(42,-196),(32,-208),(32,-221.5)],3.34),
    ([(-14,-220),(4,-216),(13,-216),(32,-216),(50,-215),(67,-207),(75,-203),(95,-203),(107,-199)],2.64),
    ([(13,-216),(13,-221.5)],2.43),
    ([(48,-215),(48,-239),(53,-251),(58,-264),(57,-276),(47,-293)],3.27),
    ([(58,-264),(73,-259),(88,-244),(104,-240)],2.05),
    ([(13,-294),(22,-274),(30,-266),(51,-259)],2.34)]
tracks=[]
for j,(p,w) in enumerate(walks):
    tracks.append((smooth(p,3),w))
    route(p,w+.39,FR,.132+.002*j,3)
    route(p,w,PA,.159+.002*j,3)
# 门前两处休息坪
for x in (13,32):
    cyl(x,-216.2,8.42,3.57,.159,W,36)
    cyl(x,-216.2,8.56,3.32,.052,PA,36)
    for i in range(3):cyl(x+2+i*.48,-218.21,8.4,.068,.88,MT,8)
finish('食堂至图书馆 · 球场步道与入口坪')
for x,y,a in [(12.9,-213.66,0),(34.94,-211.73,-1.6),(44.71,-232.8,-pi/2),
              (44.71,-235.2,-pi/2),(67.6,-204.51,.3),(69.8,-203.85,.3),
              (49.61,-255.65,-1.25),(60.97,-265.17,.32)]:
    box(x,y,8.34,2.23,1.61,.22,PA,a)
    finish('座椅铺地')
    bench(x,y,8.56,a)
for x,y in [(47,-179),(39,-195),(28.6,-211.36),(9,-218.85),(50.5,-224),(50.83,-242),
            (58.9,-256.19),(56.68,-281.5),(68.51,-204.11),(87,-205.73),(18.5,-277.43)]:
    cyl(x,y,8.32,.122,.6,FR,10)
    cyl(x,y,8.9,.066,3.75,MT,10)
    cyl(x,y,12.54,.226,.42,TR,12)
    cyl(x,y,12.93,.348,.084,MT,12)
    cyl(x,y,12.47,.258,.071,MT,12)
finish('球场步道 · 庭院灯')
# 靠图书馆和环路为行道树，中间保留航拍可见的开敞草地
for p,q,n,h in [((5,-285),(13,-285),2,6.7),((21,-285),(47,-285),5,6.83),((57,-285),(96,-285),7,7.75),
                ((96,-276),(96,-246),6,7.62),((96,-234),(96,-211),4,7.2),
                ((55,-178),(91,-178),6,6.46),((5,-261.5),(39,-261.5),6,4.12)]:
    row(p,q,n,h)
for x,y,w,m in [(58,-196,15,15),(79,-221,11,7),(70,-278,11,6),(28,-198,7,6),(11,-269,6,4)]:
    # 不规则低矮灌木群
    for j in range(m):
        a=rng.uniform(0,2*pi);r=w*rng.uniform(.32,.93)
        u=x+cos(a)*r;v=y+sin(a)*r*.47
        if any(distance((u,v),a,b)<d*.5+1.7 for path,d in tracks for a,b in zip(path,path[1:])):continue
        crown(u,v,8.96,rng.uniform(.9,1.7),rng.uniform(.51,1.1),FL if j%2 else GR)
planted=[]
for _ in range(650):
    x,y=rng.uniform(-4.2,95.8),rng.uniform(-281,-177)
    if x<45 and -262<y<-218 or x>46 and -246<y<-215 and ((x-68)/13)**2+((y+231)/12)**2<1:continue
    if -220<y<-208 and (x-13)**2+(y+216)**2<29:continue
    if x>90 and y>-193:continue
    if y>-.76*x-201 and x<34:continue
    if any(distance((x,y),a,b)<d*.5+3.65 for path,d in tracks for a,b in zip(path,path[1:])):continue
    if any(hypot(x-a,y-b)<4.71 for a,b in planted):continue
    planted.append((x,y))
    tree(x,y,rng.uniform(4.37,9.43),thin=rng.random()<.13)
    if len(planted)>=119:break
for x,y,h in [(6,-208.1,5.1),(13,-204.1,5.8),(21,-200.1,5.73),(29.3,-193.9,6.8),(38,-186.15,6.5)]:
    tree(x,y,h)
for a,b in [((2,-224),(2,-255)),((43.39,-225),(43.39,-242)),((43.39,-246),(43.39,-256)),((3,-259.51),(39,-259.51)),
            ((51,-177),(77,-177)),((96.95,-217),(96.95,-229)),((96.95,-249),(96.95,-274)),((65,-286.67),(96,-286.67))]:
    hedge([a,b],8.9,.73)
finish('网球场 · 草坪与林缘')
group('15 · 贺胜路沿街段｜校界外')
# 正门所在路段。以公示图西侧红线为局部纵轴，道路断面参考校方航拍，端面止于地块转角。
a=atan2(43,311)
origin=(at_y(left,-341),-341,0)
lo=(-423+341)/cos(a);hi=(-112+341)/cos(a)
rect(-46.4,lo,.03,hi,-7,7,BASE)
rect(-46.4,lo,0,hi,0,.12,PA)
rect(-40.1,lo,-19.3,hi,.12,.056,RD)
for s in (-1,1):
    rect(-29.78+s*.17,lo,-29.64+s*.17,hi,.178,.015,LN)
    x=-29.7+3.63*s
    for j in range(32):
        t=lo+j*9.86
        if not -18<t<17:box(x,t+1.5,.178,.16,3,.02,LN)
    x=-29.7+7.45*s
    for y1,y2 in [(lo,-18),(18,hi)]:
        box(x,(y1+y2)/2,.178,.15,y2-y1,.02,LN)
    x=-29.7+s*10.43
    if s<0:box(x,(lo+hi)/2,.12,.22,hi-lo,.19,TR)
for y1,y2 in [(lo,-18),(18,hi)]:
    for x,w,mat in [(-19.21,.22,TR),(-12.52,.2,TR),(-7.98,7.96,GR),(-.43,.27,TR)]:
        box(x,(y1+y2)/2,.12,w,y2-y1,.17 if mat==TR else .11,mat)
    for i in range(int((y2-y1)/7.3)):
        y=y1+4+i*7.3
        tree(-8.08,y,rng.uniform(5.31,8.38),.2)
        tree(-43.86,y,rng.uniform(5.66,8.41),.04)
        if i%5==0:
            cyl(-17.6,y,.12,.15,9.3,FR)
            bar((-17.6,y,8.69),(-21.71,y,9.98),.089,FR)
            box(-21.82,y,9.73,1.29,.46,.24,TR)
prism([(-19.35,-18),(-13.9,-11.3),(-7.9,-8.34),(2,-7.34),(2,5.23),(-9.2,7.19),(-14.2,9.86),(-19.35,17.94)],.12,.108,RD)
for t in (-15,15):
    for j in range(16):box(-39.25+j*1.24,t,.18,.57,3.51,.021,LN)
finish('贺胜路 · 外部道路与入口接驳',origin,a)
group('16 · 白模视角')
def cam(name,eye,target,lens=48,ortho=None):
    cd=bpy.data.cameras.new(name);cd.clip_end=8000;cd.clip_start=.6;cd.lens=lens
    c=bpy.data.objects.new(name,cd);col.objects.link(c);c.location=eye
    c.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    if ortho:cd.type='ORTHO';cd.ortho_scale=ortho
    c.hide_set(True)
    return c
cameras=[
    cam('01 手绘地图方向',(-910,542,935),(85,-78,5),ortho=1269),
    cam('02 总平面',(72,-84,1500),(72,-84,0),ortho=1950),
    cam('03 校园全景',(-925,-882,717),(-17,-144,-25),37.1),
    cam('04 教学楼中轴',(-180,-360,32),(-180,-161,13.4),33.2),
    cam('05 贺胜路正门',(-359,-345,6.02),(-315,-337,5.84),29.6),
    cam('06 运动场与文体中心',(-189,-238,153),(53,1,9),41),
    cam('07 图书馆与实训楼',(-171,-199,102),(41,-361,16),45),
    cam('08 学生公寓',(567,-345,308),(322,30,13),36.2),
    cam('09 圆顶楼与教学区',(-257.4,-205.4,13.7),(-323,-213.8,9.3),29.8),
    cam('10 教学楼主入口',(-180,-202,8.08),(-180,-144,17.18),27),
    cam('11 图书馆入口',(-23.5,-348.52,11.21),(1,-348.52,13.33),41),
    cam('12 八号公寓',(270,77,25.9),(339,111,29),26.2),
    cam('13 正门至天鹅湖',(-466,-461,55),(-210,-285,27.3),32.7),
    cam('14 文体中心',(12,32,25.1),(109,2.8,19.96),32.4),
    cam('15 校训石',(-295,-346.8,2.52),(-281.8,-340.15,1.79),36),
    cam('16 天鹅湖临水亭',(-275,-407,4.10),(-232,-398,4.18),46),
    cam('17 食堂商铺与网球场',(-143,-149.5,175),(57,-191,6.4),38),
    cam('18 南门与教职工公寓',(-180,-756,119),(-33,-550,9),38),
    cam('19 月牙湖与运动场',(-119,37.5,12.72),(54,21.2,15.56),30.8),
    cam('20 卧龙山鹿苑',(-157.7,-9.36,18.26),(-156.36,1.73,18.47),22.5),
    cam('21 篮排球场与网球场',(-196,-250,172),(-6,-159,5),34.1),
    cam('22 风雨球场',(504,103,26),(420,118,20.5),30.8),
    cam('23 实训楼南院',(-74,-521,51),(42,-405,18.5),33.7),
    cam('24 食堂正面与弧厅',(29, -116.8, 21.75),(85.3, -120.72, 14.2),30.7),
    cam('25 食堂朝文体中心的店面',(116.05,-49.88,18.95),(116.05,-87,18.95),23.17),
    cam('26 食堂侧门与坡道',(125.74,-74.53,10.55),(104.44,-86.54,12.56),24.51),
    cam('27 网球场与食堂步道',(-14,-295,44),(42,-205,10.7),31.3),
    cam('28 食堂转角全貌',(63,-63,26.6),(103,-108,13.6),25.2),
    cam('29 食堂门厅局部',(84.28,-119.1,10.66),(95,-121,10.75),18.4),
    cam('30 张亮麻辣烫门面',(135.16,-77.12,10.68),(135.1,-86.6,10.985),32.73),
    cam('31 塔斯汀与侧门',(101.7,-72.33,10.84),(101.61,-87,11.89),21.32),
    cam('32 食堂正门人视',(52.4,-114.39,10.39),(81.48,-120.9,13.59),31.21),
    cam('33 食堂左段商铺',(131.71,-70.83,11.88),(131.14,-87,11.12),24.29),
    cam('34 食堂望向文体中心',(134.4,-85.29,10.75),(123.87,-43,17.88),25.31),
    cam('35 沿食堂侧门看左段',(91.97,-77.34,10.32),(101.64,-87,11.92),21.87),
    cam('36 蜜雪冰城门面',(130.88,-79.53,10.56),(130.19,-87,11.205),30.12),
    cam('37 港仔烧腊门面',(123.24,-78.95,10.56),(124.6,-87,11.22),33.1)]
cameras[1].rotation_euler=(0,0,.3985)
cameras[24].data.shift_y=-.064  # 平视移轴，25 号各店立柱保持平行。
sun=bpy.data.lights.new('日光','SUN');sun.energy=3.93;sun.angle=.098
ob=bpy.data.objects.new('日光',sun);col.objects.link(ob)
ob.rotation_euler=Vector((.83,.52,-1.04)).to_track_quat('-Z','Y').to_euler()
ob.hide_set(True)
world=bpy.data.worlds.new('白模漫射天光')
world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.86,.932,1,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.51
lightpath=world.node_tree.nodes.new('ShaderNodeLightPath')
sky=world.node_tree.nodes.new('ShaderNodeMath')
sky.operation='MULTIPLY_ADD'
sky.inputs[1].default_value=1.046
sky.inputs[2].default_value=.51
world.node_tree.links.new(lightpath.outputs['Is Camera Ray'],sky.inputs[0])
world.node_tree.links.new(sky.outputs[0],world.node_tree.nodes['Background'].inputs[1])
sc.world=world
sc.render.engine='CYCLES'
def setup():
    p=bpy.context.preferences.addons['cycles'].preferences
    if any(d.type=='OPTIX' for d in p.get_devices_for_type('OPTIX')):
        p.compute_device_type='OPTIX'
        for d in p.devices:d.use=d.type=='OPTIX'
        sc.cycles.device='GPU'
setup()
sc.cycles.samples=48;sc.cycles.use_denoising=True
sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=0
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.032
sc.render.resolution_x=3840;sc.render.resolution_y=2160;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.18
sc.camera=cameras[0]
sc.render.filepath='//白模预览/'
sc['比例']='米制，田径场中心 (0,0)，正北相对场地纵轴逆时针约 22.8°'
sc['说明']='09A 绿地与 09B 公示 6 号公寓择一显示。10 为 4 号扩建。请同时切换集合的视口和渲染开关。'
sc['食堂']='文体中心楼本身无商铺。25 为食堂朝文体中心一面。面对食堂，从左至右为 A 店名待核、B 张亮麻辣烫暂排、C 蜜雪冰城、D 港仔烧腊，再经坡道与玻璃侧门到塔斯汀。C、D 经用户确认，07F 仅试排 A 的菜单。开间、门窗及陈设按图估计。'
sc['精度']='地形、园林、局部门窗与无标注尺寸均为估算。'
sc['公示规划净用地 ㎡']=484368.09
sc['机位']=f'相机视图第 1—{len(cameras)} 帧对应同编号核对图。17、24—37 为食堂周边。'
for i,c in enumerate(cameras):
    mk=sc.timeline_markers.new(c.name,frame=i+1);mk.camera=c
sc.frame_end=len(cameras);sc.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=9000;space.clip_start=.16
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
        space.shading.curvature_ridge_factor=1.25;space.shading.curvature_valley_factor=1.4
        space.region_3d.view_distance=895;space.region_3d.view_location=(85,-78,5)
        space.region_3d.view_rotation=cameras[0].rotation_euler.to_quaternion()
        space.region_3d.view_perspective='ORTHO'
bpy.context.view_layer.update()
assert sc.unit_settings.scale_length==1 and len(cameras)==37
assert abs(tastien.location.x+tastien['估算开间 m']/2-100.6)<.001 and zhang.location.x>120.9
assert all(abs(t.location.y+87)<.001 for t in (tastien,roast,drinkfront,zhang,endshop)) and names.hide_render
assert endshop.location.x>zhang.location.x>drinkfront.location.x>roast.location.x>tastien.location.x
assert abs(drinkfront.location.x-roast.location.x-(drinkfront['估算开间 m']+roast['估算开间 m'])/2)<.001
for store,letter,brand in ((drinkfront,'C','蜜雪冰城'),(roast,'D','港仔烧腊')):
    assert store['已确认店位']==letter and any(child.name==brand and store.users_collection[0] in child.users_collection for child in store.children)
assert len(bpy.data.objects)>60 and len(vs)==0
print('Meshes',len(bpy.data.meshes),'Faces',sum(len(m.polygons) for m in bpy.data.meshes),'Time',time.time()-T,flush=True)
for f in list(bpy.data.fonts):
    if f.filepath and not f.filepath.startswith('<'):bpy.data.fonts.remove(f,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'咸宁校区_白模.blend'),compress=True)
if '--' in sys.argv:
    args=sys.argv[sys.argv.index('--')+1:]
    pct=int(args[0])
    sc.render.resolution_percentage=pct
    if pct<100:
        sc.cycles.samples=5
        sc.render.use_persistent_data=True
        if sc.cycles.device=='GPU':sc.cycles.denoiser='OPTIX'
    for i in map(int,args[1:]):
        sc.frame_set(i)
        sc.render.filepath=str(root/('白模预览' if pct==100 else '.work')/(sc.camera.name+'.png'))
        bpy.ops.render.render(write_still=True)

