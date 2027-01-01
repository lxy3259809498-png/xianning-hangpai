"""从实景修订版另存开放世界版。仅替换经店名及坐标双重核对的两个旧网格。"""
from pathlib import Path
from math import sin, cos, pi, atan2, hypot, sqrt, radians
import sys, ast, json, random
import bpy
from mathutils import Vector, Matrix, Euler
work=Path(__file__).resolve().parent
root=work.parents[1]
sc=bpy.context.scene
assert Path(bpy.data.filepath).name=='咸宁校区_实景修订版.blend'
sc.frame_set(25)
bpy.context.view_layer.update()
vs=[];fs=[];ids=[];rounded=[]
clays=[bpy.data.materials[n] for n in json.loads((work.parent/'walk/layout.json').read_text('utf8'))['mats']]
W,FR,MT,TR,GL,PA,SH,GR=40,9,8,47,55,35,68,58
# 沿用原米制网格、食铺外壳和字形工具，只取定义，避免运行旧生成器的写盘分支。
for src,names in [(root/'白模.py','group finish face quad box rect loop prism cyl bar border cam'),(work.parent/'walk/update.py','done letters ball tube material shell lip')]:
    defs=[n for n in ast.parse(src.read_text('utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name in names.split()]
    assert len(defs)==len(names.split())
    exec(compile(ast.Module(defs,[]),str(src),'exec'))
title='临榆炸鸡腿'
shop=(161.537,91.48,13.316)
side=(165.43,93.39,13.326)
old='生活街 · 香酥炸鸡腿'
for n,p in ((old,shop),('生活街 · 侧面灯箱',side)):
    ob=sc.objects[n]
    assert (ob.location-Vector(p)).length<.002 and ob.users_collection[0].name.startswith('21 ')
    data=ob.data
    bpy.data.objects.remove(ob,do_unlink=True)
    assert not data.users
    bpy.data.meshes.remove(data)
saved={o.name:len(o.data.vertices) for o in sc.objects if o.type=='MESH'}
assert len([o for o in saved if o.startswith('生活街 · 侧面灯箱')])==2
red=material('临榆 · 朱漆烤板',(.49,.022,.012),.22,.27)
wine=material('临榆 · 深枣红绞边',(.168,.008,.006),.31,.31)
gold=material('临榆 · 古金包边',(.77,.39,.077),.69,.26)
enamel=material('临榆 · 象牙暖瓷',(.97,.79,.505),.11,.26)
glow=material('临榆 · 蛋黄发光字',(.99,.676,.183),.11,.294)
batter=material('临榆 · 酥炸面衣',(.79,.295,.04),.025,.54)
kraft=material('临榆 · 牛皮纸袋',(.639,.35,.153),.02,.67)
steel=material('临榆 · 磨砂不锈钢',(.32,.35,.365),.65,.37)
# 细密面衣纹理由三维噪声生成，随鸡腿一起移动，不绑定镜头。
nt=clays[batter].node_tree
bs=nt.nodes.get('Principled BSDF')
noise=nt.nodes.new('ShaderNodeTexNoise');noise.location=(-740,-70)
noise.inputs['Scale'].default_value=110;noise.inputs['Detail'].default_value=3.8;noise.inputs['Roughness'].default_value=.62
geo=nt.nodes.new('ShaderNodeNewGeometry');geo.location=(-970,-80)
nt.links.new(geo.outputs['Position'],noise.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-496,150)
for e,v,c in zip(ramp.color_ramp.elements,[.325,.691],[(.279,.052,.003,1),(.99,.481,.081,1)]):e.position=v;e.color=c
nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
bump=nt.nodes.new('ShaderNodeBump');bump.location=(-355,-149);bump.inputs['Distance'].default_value=.0045;bump.inputs['Strength'].default_value=.65
nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
for m,intensity in [(glow,.46),(enamel,.092)]:
    b=clays[m].node_tree.nodes.get('Principled BSDF')
    b.inputs['Emission Color'].default_value=clays[m].diffuse_color
    b.inputs['Emission Strength'].default_value=intensity
# 招牌按真实厚度挤出，正面、侧壁和斜切倒角采用不同反射率。坐标均以门脸朝南计。
def raised(text,x,y,z,w,h,front=glow,edge=gold,depth=.064,wide=1.15):
    f=bpy.data.curves.new('字坯','FONT')
    f.font=bpy.data.fonts.load('C:/Windows/Fonts/msyhbd.ttc',check_existing=True)
    f.body=text;f.align_x='CENTER';f.align_y='CENTER';f.space_character=1.09;f.resolution_u=5
    f.extrude=.05;f.bevel_depth=.004;f.bevel_resolution=2
    ob=bpy.data.objects.new('字坯',f);col.objects.link(ob)
    bpy.context.view_layer.update()
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    lo,hi=[Vector([fn(v.co[k] for v in me.vertices) for k in range(3)]) for fn in (min,max)]
    scale=min(w/((hi.x-lo.x)*wide),h/(hi.y-lo.y))
    base=len(vs)
    for v in me.vertices:
        u,vv,d=v.co-(lo+hi)*.5
        vs.append((x+u*scale*wide,y-depth*(.5+d/(hi.z-lo.z)),z+vv*scale))
    for p in me.polygons:face(tuple(base+j for j in p.vertices),front if p.normal.z>.45 else edge)
    assert len(me.polygons)>120 and depth>=.009
    ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(f)

def disk(x,y,z,r,d,m,n=48):
    bar((x,y,z),(x,y-d,z),r,m,n)

def badge(x,y,z,r):
    # 圆形鸡腿浮雕，骨节、肉身、压线分层，供正招、转角、外带袋共用。
    disk(x,y,z,r,.028,gold)
    disk(x,y-.029,z,r*.95,.012,enamel)
    disk(x,y-.042,z,r*.858,.009,wine)
    def P(u,v,d=.057):return (x+r*u,y-d,z+r*v)
    bar(P(.04,-.02),P(.443,-.421),r*.102,enamel,12)
    for u,v in ((.51,-.325),(.36,-.51)):ball(*P(u,v),r*.148,.018,r*.145,enamel,n=16)
    ball(*P(-.177,.165,.066),r*.47,.032,r*.359,glow,(0,-.76,0),24)
    bar(P(-.047,.06,.067),P(.216,-.204,.067),r*.334,glow,16,r*.164)
    for k in range(3):
        u=-.28+.145*k;v=.128+.104*k
        bar(P(u-.062,v+.067,.099),P(u+.041,v-.036,.099),r*.032,wine,8)
    for d in (-1,1):disk(x+.675*r*d,y-.054,z,r*.047,.01,gold,12)

def area(name,p,target,power,size):
    light=bpy.data.lights.new(name,'AREA');light.energy=power;light.shape='RECTANGLE'
    light.size=size;light.size_y=.37;light.color=(1,.716,.409)
    ob=bpy.data.objects.new(name,light);col.objects.link(ob);ob.location=p
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()

group('21 · 五栋街口｜临榆炸鸡腿')
shell(7.676,3.97)
# 正招和雨篷为两层不同深度的金属折板。浅色面层的上下线投下细阴影。
box(0,-.43,2.326,7.62,.522,.708,wine)
box(0,-.70,2.343,7.56,.041,.671,red)
for t in (-1,1):
    box(3.754*t,-.726,2.352,.024,.029,.655,gold)
    box(t*3.799,-.367,2.338,.042,.73,.69,wine)
for k in (2.355,2.978):box(0,-.726,k,7.53,.028,.019,gold)
box(0,-.387,3.033,7.645,.817,.035,9)
for u in (-3.535,-2.275,1.927,3.53):
    for z in (2.434,2.925):disk(u,-.729,z,.011,.012,8,10)
for u in (-2.385,1.997):
    box(u,-.733,2.475,.012,.034,.406,gold)
done('临榆 · 店体与折板门楣',shop)
badge(-3.04,-.727,2.678,.293)
raised(title,-.205,-.728,2.678,4.02,.513,glow,gold,.089,1.26)
raised('现点现炸',2.833,-.732,2.678,1.277,.219,enamel,wine,.039)
for z in (2.49,2.858):box(2.826,-.754,z,1.21,.022,.013,gold)
sign=done('生活街 · '+title+' · 立体字与鸡腿章',shop)
sign['店名']=title
for i in range(18):
    u=(i-8.5)*.421
    lip((u,-.15,2.341),(u,-1.04,2.223),.421,.031,red if i%2 else wine)
    box(u,-1.035,2.112,.421,.043,.109,red if i%2 else wine)
    box(u,-1.06,2.131,.421,.013,.013,enamel)
    bar((u-.21,-.19,2.343),(u-.21,-1.04,2.226),.007,gold,6)
for t in (-1,1):
    u=t*3.561
    bar((u,-.03,1.84),(u,-.968,2.187),.022,8)
    bar((u,-.03,2.206),(u,-.998,2.184),.022,8)
    for k in (1.774,2.113):box(u,-.106,k,.092,.048,.134,9)
for i in range(9):
    u=(i-4)*.831
    cyl(u,-.673,2.222,.069,.045,9,20);cyl(u,-.673,2.212,.052,.011,41,20)
done('临榆 · 暗红分片雨篷与檐灯',shop)
# 公寓侧墙同一店铺独立转角牌，避免改到对面两块早餐灯箱。
# 原侧灯箱后半截被楼体挡住，缩进街角外露的 1.8 米墙面并抬过车把。
box(0,0,1.052,1.706,.177,1.896,9)
box(0,-.096,1.079,1.66,.039,1.833,wine)
box(0,-.121,1.103,1.608,.02,1.777,red)
for t in (-1,1):
    box(.765*t,-.142,1.135,.017,.022,1.706,gold)
    box(0,-.142,1.985+t*.844,1.542,.022,.018,gold)
badge(0,-.136,2.528,.249)
raised(title,0,-.143,1.996,1.436,.349,glow,gold,.058,1.01)
letters('取 餐 口',.114,-.152,1.565,.699,.145,enamel)
# 侧牌面朝东，正门在南，左箭头指向取餐口。
bar((-.558,-.161,1.576),(-.339,-.161,1.576),.016,enamel,8)
for t in (-1,1):bar((-.558,-.161,1.576),(-.454,-.161,1.576+.069*t),.016,enamel,8)
side_sign=done('临榆 · 街角灯箱和取餐导向',(side[0],92.497,side[2]),pi/2)
side_sign['店名']=title
# 沿原边界重做玻璃门窗和分缝柜台，保留便利店入口及街道既有活动宽度。
for i in range(12):
    x=-3.434+i*.523
    box(x,.288,0,.516,.597,.883,wine)
    box(x,-.017,.125,.503,.026,.697,red)
    for k in range(5):box(x+.099*(k-2),-.033,.135,.016,.013,.678,wine)
box(-.55,.29,.843,6.348,.685,.073,steel)
box(-.55,.28,.913,6.382,.793,.064,12)
box(-.55,-.114,.934,6.38,.019,.023,gold)
box(-.55,-.051,.071,6.252,.04,.041,gold)
box(-1.525,-.057,.252,3.88,.05,.445,wine)
raised('鸡 腿   ·   鸡 排   ·   鸡 柳',-1.525,-.093,.473,3.415,.222,enamel,gold,.018,1.08)
for t in (-1,1):
    for i in range(3):disk(-1.525+t*(1.781-i*.092),-.096,.476,.025-i*.004,.016,gold,12)
for x in (2.64,3.667,-3.645,.267):
    box(x,.027,0 if x>2 else .977,.084,.114,2.32 if x>2 else 1.345,9)
    box(x,-.036,.039 if x>2 else .99,.036,.021,2.24 if x>2 else 1.307,10)
for z in (.03,2.187,1.856):
    box(3.16,.028,z,.974,.101,.064,9)
box(3.155,.036,.094,.923,.012,1.756,56)
box(3.155,.036,1.918,.923,.012,.265,56)
box(3.155,-.002,1.132,.927,.021,.089,red)
box(3.155,-.002,.102,.927,.04,.172,8)
for z in (.36,1.629):cyl(3.61,-.03,z,.027,.134,8,14)
for z in (.946,1.43):bar((2.798,-.023,z),(2.798,-.142,z),.022,8)
bar((2.798,-.142,.881),(2.798,-.142,1.495),.023,8,14)
box(3.185,-.003,1.381,.434,.047,.218,wine)
letters('员工通道',3.185,-.038,1.495,.384,.082,enamel)
for x in (-2.648,-.702,1.461):
    width=1.862 if x<0 else 2.248
    for z in (1.868,2.249):box(x,.026,z,width,.085,.049,9)
    box(x,.021,1.917,width,.012,.328,56)
    for t in (-1,1):box(x+t*width*.5,.022,1.913,.039,.056,.348,8)
# 两扇玻璃推至两侧，中间留出操作空间。
for x in (.479,2.458):
    box(x,.062,.985,.321,.016,.884,56)
    for d in (-.155,.155):box(x+d,.062,.983,.025,.044,.901,10)
    for z in (.984,1.841):box(x,.058,z,.309,.045,.022,8)
    box(x+(.113 if x<1 else -.113),.025,1.272,.034,.037,.264,9)
box(1.427,.034,1.859,2.227,.166,.168,wine)
letters('点 单',.842,-.054,1.943,.48,.119,enamel)
letters('取 餐',2.029,-.054,1.943,.48,.119,enamel)
box(1.433,-.055,1.884,.013,.017,.111,gold)
done('临榆 · 双轨推窗、独立窄门与拼板柜台',shop)
# 小型保温柜。玻璃面、门轨、两层架、分格托盘及灯条独立建模。
cx=-1.641
box(cx,.218,.982,3.564,.698,.074,steel)
for x in (-3.407,-1.641,.125):
    for y in (-.119,.557):
        box(x,y,.999,.042,.042,.854,8)
        box(x,y-.021,1.006,.018,.01,.819,9)
# 采用单片玻璃并使外法线一致，避免夹角斜视时内外两面全反射挡住食物。
for y in (-.111,.554):quad((-3.398,y,1.074),(.115,y,1.074),(.115,y,1.769),(-3.398,y,1.769),56)
for x in (-3.406,.122):box(x,.209,1.074,.012,.65,.704,56)
for z in (1.061,1.416,1.765):
    box(cx,.214,z-.014,3.572,.692,.038,steel)
    box(cx,-.142,z-.024,3.551,.023,.042,10)
    box(cx,-.156,z-.003,3.514,.014,.011,gold)
    if z>1.1:box(cx,.05,z-.036,3.409,.025,.019,41)
box(cx,.213,1.789,3.584,.704,.085,wine)
box(cx,-.149,1.788,3.591,.028,.014,gold)
for i in range(9):box(-3.224+i*.067,-.147,1.811,.037,.025,.035,9)
for i in range(3):disk(-.197+i*.082,-.147,1.833,.02,.019,41 if i==1 else red,12)
for j in range(2):
    for i in range(4):
        x=cx+(i-1.5)*.867;z=1.096+.355*j
        box(x,.246,z,.829,.542,.022,10)
        for t in (-1,1):
            box(x+.404*t,.246,z,.018,.539,.058,8)
            box(x,.246+.267*t,z,.817,.016,.052,steel)
        for k in range(11):box(x+.072*(k-5),.24,z+.022,.012,.503,.009,8)
for x,text in zip((-2.938,-2.067,-1.21,-.344),('香辣鸡腿','原味鸡腿','鸡锁骨','鸡柳')):
    box(x,-.161,.995,.527,.026,.098,wine)
    letters(text,x,-.178,1.044,.442,.066,enamel)
done('临榆 · 保温柜和八只沥油盘',shop)
# 变化每一块炸物的方向、截面和表面碎屑，避免货架像重复排球。
rng=random.Random(1011)
def leg(x,y,z,a,q):
    def p(u,v,w):return (x+q*(u*cos(a)-v*sin(a)),y+q*(u*sin(a)+v*cos(a)),z+q*w)
    ball(*p(-.034,0,.075),.133*q,.088*q,.079*q,batter,(0,-.09,a),16)
    bar(p(-.004,0,.072),p(.143,.007,.118),.082*q,batter,12,.035*q)
    bar(p(.115,.008,.105),p(.194,.008,.137),.021*q,87,9)
    for v in (-.013,.016):ball(*p(.19,v,.14),.026*q,.023*q,.021*q,87,n=8)
    for i in range(51):
        b=rng.random()*pi*2;t=rng.uniform(-.48,1.12);r=rng.uniform(.006,.017)*q
        ball(*p(-.034+.127*cos(t)*cos(b),.083*cos(t)*sin(b),.077+.075*sin(t)),r*1.49,r,r*.62,rng.choice((82,batter,batter,84)),(t,0,b+a),6)
for j in range(2):
    for i in range(4):
        x=cx+(i-1.5)*.867;z=1.128+.355*j
        for k in range(2):
            for t in (-1,1):
                xx=x+t*.192+rng.uniform(-.012,.012)
                yy=.117+k*.242
                if i<2:leg(xx,yy,z,.42+rng.random()*.31+k*pi,rng.uniform(.88,1.04))
                elif i==2:
                    for a in (-1,1):
                        ball(xx+a*.064,yy,z+.056,.105,.053,.054,batter,(0,.1,.59*a),10)
                        ball(xx+a*.046,yy+.019,z+.107,.067,.051,.034,batter,(0,.3,.44),8)
                else:
                    for m in range(7):
                        b=rng.uniform(-1.15,1.15);t2=m%3
                        base=z+.035+.041*(m//3);cy=yy-.067+t2*.067
                        tube([(xx-.125+.024*b,cy-.044*b,base,.019),(xx-.041,cy+.014*b,base+.017*b,.025),(xx+.027,cy+.031*b,base+.016,.023),(xx+.123-.029*b,cy+.052*b,base+.039*b,.016)],batter,7)
done('临榆 · 带骨炸鸡、鸡柳与面衣颗粒',shop)
# 取餐口收银屏、包装纸袋、调味瓶和纸杯。
box(.957,.14,.984,.385,.253,.044,7)
bar((.956,.128,1.),(.956,.16,1.216),.039,8)
box(.957,.083,1.119,.436,.063,.284,9)
box(.957,.045,1.138,.394,.021,.24,15)
letters('请取餐',.955,.031,1.261,.279,.076,86)
for i in range(3):
    x=1.248+i*.12
    cyl(x,.173,.981,.046,.162,[red,glow,wine][i],16)
    bar((x,.173,1.139),(x,.173,1.176),.046,38,12,.018)
    cyl(x,.173,1.17,.012,.028,38)
for i,x in enumerate((1.763,2.079)):
    y=.176+.124*i
    box(x,y,.982,.264,.175,.314,kraft)
    box(x,y,1.29,.27,.18,.045,87)
    box(x,y-.092,1.277,.273,.011,.017,wine)
    disk(x,y-.091,1.179,.072,.006,wine,24)
    letters('临榆',x,y-.099,1.178,.112,.055,enamel)
    for t in (-1,1):tube([(x+.068*cos(k*pi/9),y+.05*t,1.332+.074*sin(k*pi/9),.004) for k in range(10)],87,6)
for i in range(4):
    x=2.39;y=.126+.116*i
    bar((x,y,.982),(x,y,1.109),.034,wine if i%2 else red,12,.05)
    cyl(x,y,1.109,.052,.011,38,16)
    cyl(x,y,1.041,.044,.012,87)
done('临榆 · 收银屏和带提手外带袋',shop)
for i in range(12):
    for j in range(10):
        box(-3.291+i*.596,3.757,.022+j*.278,.59,.041,.272,38 if (i+j)%4 else 40)
for x in (-2.56,-.553,1.463):
    box(x,3.205,.037,1.952,.842,.784,steel)
    box(x,3.211,.82,1.974,.893,.064,10)
    for t in (-1,1):
        box(x+t*.47,2.77,.107,.898,.033,.657,8)
        box(x+t*.47,2.735,.661,.313,.06,.022,7)
        box(x+t*.47,3.147,.882,.794,.6,.064,9)
        bar((x+t*.47,2.97,.941),(x+t*.47,2.621,1.049),.024,7)
for x in (-2.4,-.58,1.238):
    box(x,2.537,1.561,1.735,.133,.986,7)
    box(x,2.46,1.592,1.676,.033,.921,43)
    box(x,2.431,1.645,1.586,.022,.15,red)
    for k in range(6):box(x-.535+.21*k,2.408,1.711,.15,.021,.013,gold)
for x,txt in zip((-2.4,-.58,1.238),('炸鸡腿','炸鸡排','鸡柳')):
    letters(txt,x,2.422,2.095,1.35,.312,wine)
    bar((x,2.52,2.537),(x,2.52,2.863),.016,9)
for i in range(25):box(-3.484+i*.289,1.894,2.767,.049,3.55,.085,45)
for u in (-2.848,-1.555,-.233,1.061,2.348):
    bar((u,1.15,2.799),(u,1.15,2.338),.009,7)
    bar((u,1.15,2.214),(u,1.15,2.403),.133,wine,24,.045)
    cyl(u,1.15,2.202,.126,.014,41,24)
# 路口临墙的通风百叶和排水管。
for i in range(8):box(3.86,1.23,.449+.058*i,.094,.814,.024,9)
for t in (-1,1):box(3.885,1.23+.414*t,.424,.117,.032,.499,8)
cyl(3.918,3.595,.098,.047,2.848,8,14)
for h in (.4,1.79,2.71):cyl(3.918,3.595,h,.058,.035,9,14)
done('临榆 · 菜单灯箱、后厨、吊顶与街角百叶',shop)
area('临榆 · 内场暖光',(161,92.671,15.947),(161,92.1,14.24),60,4.76)
area('临榆 · 保温柜灯',(159.89,91.615,15.027),(159.89,91.741,14.676),9,3.03)
area('临榆 · 下层柜灯',(159.89,91.526,14.67),(159.89,91.761,14.53),8,3.07)
area('临榆 · 檐下洗墙',(161.5,90.824,15.491),(161.5,91.504,14.813),31,5.38)

# 参考库 28、29。沿正门局部轴补门岗、道闸、玻璃塔扣件和既有石狮的雕刻层。
group('27 · 贺胜路入口｜门岗与石雕')
gate=(-316,-337,.26)
az=-pi/2+.124
for u in (-7.92,11.03):
    for h,w,d in ((.067,1.285,1.342),(.572,1.273,1.325),(.636,1.312,1.374),(.974,1.182,1.252)):
        box(u,-5,h,w,d,.045,48)
    box(u,-5.661,.159,.998,.03,.34,47)
    for h in (.147,.479):box(u,-5.683,h,1.023,.017,.017,48)
    for t in (-1,1):
        box(u+t*.501,-5.683,.151,.016,.017,.335,48)
        # 托腮卷毛、耳轮、眉弓、石爪与鼻翼。
        ball(u+t*.178,-5.445,1.862,.142,.086,.089,47,(.09,t*.34,0),16)
        ball(u+t*.256,-5.132,2.243,.102,.042,.103,48,(0,t*.35,0),16)
        ball(u+t*.245,-5.162,2.243,.069,.015,.071,47,n=14)
        ball(u+t*.131,-5.508,2.067,.131,.062,.046,47,(0,-t*.26,0),16)
        ball(u+t*.134,-5.505,2.009,.057,.031,.042,48,n=16)
        ball(u+t*.134,-5.536,2.008,.021,.016,.024,5,n=12)
        ball(u+t*.082,-5.515,1.912,.103,.069,.071,47,n=16)
        ball(u+t*.043,-5.595,1.954,.021,.011,.012,5,n=10)
        for i in range(3):ball(u+t*.225+(i-1)*.065,-5.396,1.07,.043,.058,.053,47,n=12)
    ball(u,-5.552,1.954,.101,.056,.061,48,n=18)
    ball(u,-5.456,1.826,.121,.061,.053,47,n=16)
    for i in range(15):
        a=i*2*pi/15
        x=u+.366*cos(a);z=1.978+.354*sin(a)
        ball(x,-5.202,z,.081,.102,.089,47,n=12)
        tube([(x+.055*(1-k*.04)*cos(k*.54),-5.302,z+.055*(1-k*.04)*sin(k*.54),.011) for k in range(17)],48,6)
    for i in range(5):
        x=u+(i-2)*.136
        ball(x,-5.141,1.586+.03*abs(2-i),.037,.047,.069,48,n=10)
    ball(u,-5.214,1.518,.055,.046,.053,47,n=12)
    bar((u,-5.215,1.418),(u,-5.215,1.515),.067,47,12,.019)
done('正门石狮 · 卷鬃、眉眼、璎珞及石座压线',gate,az)
for u in (-3.92,7.0):
    box(u,-2.069,.252,.344,.053,.872,9)
    for z in (.333,.464,.595,.726,.857):box(u,-2.102,z,.248,.02,.032,2)
    for i in range(5):box(u,-1.923,1.43+.68*i,.132,.035,.26,70)
    disk(u,-2.099,1.224,.061,.022,70)
    for i in range(4):cyl(u+.152*(i%2*2-1),-1.87+.14*(i//2*2-1),.019,.027,.076,8,10)
for s in (-1,1):
    for z in (.45,1.34,2.061,2.633):
        box(8.22,-3.171,z,1.775,.077,.052,8)
    box(8.22+s*.837,-3.15,.241,.061,.094,2.509,8)
    box(8.22+s*.837,-3.12,2.946,.089,.618,.138,10)
    for j in range(8):disk(-6.6+s*.778,-4.885,.211+j*1.492,.032,.025,10,12)
box(8.22,-3.164,.124,1.815,.104,.299,9)
box(8.22,-3.17,2.638,1.938,.101,.225,4)
letters('门 卫',8.22,-3.226,2.757,.68,.157,42)
for j in range(5):
    box(-11.53+(j-2)*.725,-3.97,.312,.027,.058,3.497,10)
for t in (-1,1):
    box(-11.53+t*1.731,-3.866,.154,.094,.167,3.741,8)
    box(-11.53+t*1.731,-3.878,3.716,.206,.249,.154,9)
for x in (-8.6,4.812,8.031):
    bar((x,-.933,6.439),(x,-.933,6.102),.046,10,10)
    box(x,-1.068,6.01,.196,.366,.152,38)
    disk(x,-1.26,6.08,.058,.049,9,12)
for k in range(9):
    x=-4.68+1.648*k
    box(x,-1.199,6.427,1.603,.424,.037,9)
    box(x,-1.216,6.411,1.274,.084,.018,41)
for x,y in ((-15.401,-1.011),(9.721,-1.429)):
    box(x,y,.09,.112,.104,8.318,8)
    for z in (.913,2.944,5.121,7.82):box(x,y,z,.183,.181,.074,10)
done('正门 · 门卫铝窗、道闸反光条、监控和雨棚暗灯',gate,az)
# 参考库 31。钢架对应原有五榀弧梁，玻璃按弧距独立分块，并补吊爪。
group('28 · 教学楼、图书馆和临水亭')
for j in range(20):
    a=-12+j*1.2+.022;b=a+1.156
    def roofz(u):return 34.134-.016*u*u
    for k in range(4):
        y=-149.921+3.958*k;v=y+3.914
        quad((-180+a,y,roofz(a)),(-180+b,y,roofz(b)),(-180+b,v,roofz(b)),(-180+a,v,roofz(a)),56)
        for x in (a+.071,b-.071):cyl(-180+x,y+.098,roofz(x)-.096,.05,.154,8,10)
    bar((-180+a,-149.968,roofz(a)-.022),(-180+a,-134.103,roofz(a)-.022),.042,10,8)
for x in (-189.65,-184.55,-175.45,-170.35):
    for z in (14.451,18.36,22.271,26.18,30.092):
        box(x,-146.534 if abs(x+180)<6 else -146.561,z,.924,.112,.093,9)
for t in (-1,1):
    for j in range(6):
        x=-180+t*(5.63+j*1.649)
        for k in range(4):
            z=11.593+3.91*k
            cyl(x,-145.427,z,.028,.482,8,8)
            bar((x,-145.428,z+.403),(x+1.65*t,-145.428,z+.403),.029,8,8)
for x in (-183.342,-181.06,-178.94,-176.659):
    box(x,-146.217,11.761,1.99,.034,.068,4)
    box(x,-146.229,11.833,1.99,.038,.018,69)
for x in (-183.184,-181.063,-178.942,-176.821):cyl(x,-146.576,13.661,.093,.036,41)
done('教学楼 · 弧顶采光板、不锈钢吊爪和门廊')
# 参考库 15。原图书馆题名保留，按实景增加立柱石缝、门楣阴影、蓝腰线和细灯。
for t in (-1,1):
    y=-348.52+3.8*t
    for j in range(1,8):box(-.77,y,8.78+j*.88,.034,.883,.014,9)
    for j in range(3):
        x=-.027-j*.31
        box(x,y+.443*t,8.817,.012,.017,7.101,9)
    for j in range(6):
        y2=-348.52+t*(3.995+j*1.231)
        box(-.034,y2,9.92,.042,1.216,.09,4)
        if j<3:box(-.036,y2,10.014,.042,1.207,.024,69)
for j in range(4):
    y=-348.52+(j-1.5)*1.568
    box(-.691,y,9.951,.046,1.511,.09,4)
    box(-.694,y,10.045,.046,1.511,.023,69)
    box(-.636,y,8.853,.102,1.51,.132,8)
    box(-1.252,y,11.763,.08,1.197,.03,41)
    for k in range(4):
        box(-.125,y,12.471+.782*k,.012,1.542,.027,9)
for j in range(3):
    box(-.917,-348.52,16.017+.27*j,.343,19.08,.081,9)
for i in range(5):
    y=-348.52+3.12*(i-2)
    box(-.118,y,12.538,.087,.052,3.339,10)
for y in (-354.7,-342.3):
    for j in range(5):
        for k in range(4):
            x=-3.89+.39*(j-2)
            yy=y+.426*(k-1.5)
            ball(x,yy,9.211,.252,.242,.164+.045*sin(j*k),29 if (j+k)%2 else 26,n=8)
            for h in range(3):ball(x+.086*cos(h*2.06),yy+.088*sin(h*2.06),9.37,.044,.041,.028,31 if h else 32,n=6)
done('图书馆 · 石材分格、蓝腰线、门五金和花池')
# 参考库 21。将重檐的木构、瓦当与临水石台补齐。
for k in range(2):
    r=7.42*(.71-.25*k);h=5.11+1.09*k
    for i in range(4):
        a=i*pi/2;dx=cos(a);dy=sin(a)
        P=lambda u,v,z:(-232+u*dx-v*dy,-401+u*dy+v*dx,z)
        for j in range(45-16*k):
            u=(j/(44-16*k)-.5)*(2*r-.14)
            bar(P(u,-r+.046,h+.018),P(u,-r-.086,h+.018),.057,3,10)
            bar(P(u,-r-.084,h+.018),P(u,-r-.109,h+.018),.03,45,10)
        for j in range(15-4*k):
            u=(j/(14-4*k)-.5)*(2*r-.288)
            bar(P(u,-r+.14,h-.149),P(u*.56,-r*.56,h-.149),.059,45,8)
        for t in (-1,1):
            u=(2.839-1.131*k)*t
            for j in range(3):
                box(*P(u,-abs(u),h-.667+.147*j),.517+.195*j,.42+.147*j,.118,45 if j%2 else 44,a)
        bar(P(-r,-r,h+.08),P(0,0,h+1.572),.079,3,10)
for t in (-1,1):
    for d in (-1,1):
        x=-232+t*2.82;y=-401+d*2.82
        for h in (1.534,1.657,4.178,4.31):box(x,y,h,.376,.376,.079,45)
        for i in range(6):box(x,y,.294+.156*i,.551,.551,.018,48)
for r,z,h in ((.241,7.644,.08),(.147,7.718,.097),(.097,7.827,.155)):cyl(-232,-401,z,r,h,68,20)
ball(-232,-401,7.861,.138,.138,.148,68,n=18)
done('临水亭 · 双层瓦当、木构托座和铜顶')
# 湖面依合照保留小尺度水禽，脖颈沿曲线收细。水线高 0.25 米。
for i,(x,y,a) in enumerate([(-241.5,-399.54,.61),(-242.92,-400.47,.42),(-242.55,-402.36,-.21)]):
    ball(0,0,.133,.214,.431,.173,83,(.13,0,0),20)
    for t in (-1,1):ball(t*.134,.064,.229,.093,.327,.129,38,(.34,0,.16*t),16)
    tube([(0,-.212,.178,.115),(0,-.33,.284,.088),(0,-.366,.411,.056),(0,-.308,.533,.045),(0,-.284,.657,.041),(0,-.339,.714,.044),(0,-.395,.723,.052)],83,12)
    ball(0,-.41,.735,.063,.09,.062,38,n=16)
    bar((0,-.467,.727),(0,-.575,.703),.038,89,10,.018)
    for t in (-1,1):ball(.053*t,-.449,.746,.009,.011,.009,7,n=8)
    done('天鹅湖 · 白鹅 %d'%(i+1),(x,y,.25),a)
bpy.context.view_layer.update()
assert all(n in sc.objects and len(sc.objects[n].data.vertices)==v for n,v in saved.items())
assert old not in sc.objects and not any('香酥' in o.name for o in sc.objects)
assert len([o for o in sc.objects if o.get('店名')==title])==2
assert sign.dimensions.y>.09 and side_sign.dimensions.x>1.66
if '--save' in sys.argv:
    group('29 · 开放世界机位')
    for j,(label,p,t,f) in enumerate([('临榆炸鸡腿门脸',(161.537,85.08,14.946),(161.537,91.34,14.944),23),
      ('沿街望向可多',(166.61,86.33,14.878),(161.036,91.37,15.054),23),
      ('取餐窗口',(161.119,89.15,14.791),(161.375,91.56,14.704),23),
      ('街角小招',(168.8,91.09,15.351),(165.45,92.49,15.33),34),
      ('重檐临水',(-254.45,-404.3,2.22),(-232,-401,3.192),34),
      ('图书馆门厅',(-12.6,-351.62,10.697),(0,-348.48,12.1),26)],50):
        c=cam('%02d %s'%(j,label),p,t,f)
        c.data.clip_start=.066
        sc.timeline_markers.new(c.name,frame=j).camera=c
    sc.frame_end=j;sc.frame_set(50);sc.camera=sc.timeline_markers.get('50 临榆炸鸡腿门脸').camera
    sc['版本']='1.2'
    sc['修订说明']='临榆炸鸡腿门面及转角招牌、正门、教学楼、图书馆、临水亭与湖面。店名依据用户反馈，铺面设计及未实测细部为艺术估拟。'
    dst=work/'试制'/'咸宁校区_开放世界版.blend'
    assert not dst.exists()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
print('精修核查通过',title,len(saved),'个既有网格未改',len(sc.objects),'个场景对象',flush=True)
