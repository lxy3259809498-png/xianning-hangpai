"""Blender 后台只读计算屏幕占比。直接使用正片的机位函数，不触发渲染。"""
import ast,sys,json,bpy
from pathlib import Path
from math import radians,sin,cos,pi,degrees,atan
from mathutils import Vector,Quaternion
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from 分镜 import shots,portrait
src=root/'campus.py'
pose_def=next(n for n in ast.parse(src.read_text('utf8')).body if isinstance(n,ast.FunctionDef) and n.name=='pose')
exec(compile(ast.Module(body=[pose_def],type_ignores=[]),str(src),'exec'))
def vertices(name):
    obj=bpy.context.scene.objects[name]
    m=np.array(obj.matrix_world)
    points=np.empty(len(obj.data.vertices)*3,'f')
    obj.data.vertices.foreach_get('co',points)
    return points.reshape(-1,3)@m[:3,:3].T+m[:3,3]
sign=vertices('生活街 · 临榆炸鸡腿 · 立体字与鸡腿章')
# 正招两侧另有鸡腿章与「现点现炸」，此处取五个独立立体字。
title=sign[(sign[:,0]>159.27)&(sign[:,0]<163.41)]
assert len(title)>200
targets={'motto':np.vstack([vertices(n) for n in '梦想 行动 智慧 快乐 Dream Action Wisdom Happiness'.split()]),
         'lake':np.vstack([vertices('临水亭 · 双层瓦当、木构托座和铜顶')]+[vertices('天鹅湖 · 白鹅 %d'%n) for n in (1,2,3)]),
         'bull':vertices('金牛 · 角、蹄与面部刻线'),'sign':title,'letters':title}
for tall in (False,True):
    for sh in shots:
        a,b,name=sh[:3]
        if name not in targets:continue
        bounds=[]
        for i in range(a,b):
            eye,at,q,f=pose(sh,i)
            x,y,z=((targets[name]-np.array(eye))@np.array(q.inverted().to_matrix()).T).T
            assert z.max()<0
            u=.5-x*f/z/(11.390625 if tall else 36)
            v=.5+y*f/z/20.25
            bounds.append([u.min(),v.min(),1-u.max(),1-v.max()])
        margin=np.array(bounds)
        print('竖幅' if tall else '横幅',name,a,b-1,'左、上、右、下最小余量（%）',(margin.min(0)*100).round(2).tolist(),'越界帧',np.where(margin.min(1)<0)[0]+a,flush=True)
        assert margin.min()>.04,(tall,name,a+int(margin.min(1).argmin()),float(margin.min()))
print('各段校训、临水亭与三只白鹅、牛角、店招均保留至少 4% 画面边距',flush=True)
# 实机导出的每一帧位姿与 Blender 共用米制坐标，Godot 的负 Z 轴对应场景正 Y。
route=json.loads((root/'shots/lane/poses.json').read_text())
for tag,frame,record in [('alley',947,route[0]),('sign',1104,route[-1])]:
    n,x,neg_y,z,yaw,pitch,fov=record[:7]
    assert abs(frame-n)==1
    live=Vector((-sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)))
    for tall in (False,True):
        eye,at,q,f=pose(next(s for s in shots if s[2]==tag),frame)
        gap=(eye-Vector((x,-neg_y,z))).length
        turn=degrees((at-eye).angle(live))
        print('竖幅' if tall else '横幅',min(n,frame),'→',max(n,frame),'切点距离 %.3f 米，视线变化 %.3f°'%(gap,turn),flush=True)
        assert gap<.145 and turn<1.5
        if not tall:assert abs(degrees(2*atan(10.125/f))-fov)<.1
