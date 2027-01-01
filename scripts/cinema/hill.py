import bpy,sys,json
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
S=['路网 · 环路与登山步道','卧龙山 · 校园台地','停车位与教学广场','标准 400 米跑道 · 八道与足球场','五栋 · 连通入口、下坡步道和室外台阶']
obj=[s.objects[n] for n in S]
def z(o,x,y):
 mat=o.matrix_world
 hit,p,n,i=o.ray_cast(mat.inverted()@Vector((x,y,100)),(0,0,-1))
 return round((mat@p).z,4) if hit else '-'

import numpy as np
for y in range(-423,-380,3):
 print('profile',y,*(str(z(obj[1],x,y))+'|'+str(z(obj[0],x,y)) for x in range(-222,-191,3)))
for o in list(s.objects):
 if not o.get('实例数'):continue
 p=o.data
 for j,q in enumerate(p.vertices):
  if not p.attributes['植点'].data[j].value:continue
  x,y,h=o.matrix_world@q.co
  if -225<x<-192 and -422<y<-379:print('root',o.name,round(x,2),round(y,2),round(h,2),z(obj[1],x,y),p.attributes['树种'].data[j].value)
o=s.objects['图书馆 · 北院六层｜底部两层架空连桥']
print('hardware')
for v in o.data.vertices:
 x,y,h=o.matrix_world@v.co
 if -.89<x<-.31 and abs(y+348.52)<3.125 and 9.67<h<10.55:
  print(round(x,4), round(y+348.52,4), round(h,4))
