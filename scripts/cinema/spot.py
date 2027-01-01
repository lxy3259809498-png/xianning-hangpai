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
print('Footprint',S)
for x,y,dx,dy,n in [(-180,-201,2,0,5),(-187,-193,2,0,9),(-192,-203,0,2,5),(-310,-344,0,1.25,10),(-301,-341,0,1.25,7),(-221,-211,2,0,4),(-121,-198,2,0,4),(35,-302,1.5,0,4),(220,12,1.5,0,4),(357,12,1.5,0,4),(433,12,1.5,0,4),(37,2,1.2,0,8),(37,50,1.2,0,8),(38,-62,1,0,7),(151,88,1.5,0,20),(162,83,1.5,0,15),(176,81,0,1,11),(-25,-346,0,1.5,6),(-279,-211,1,0,5),(65,-113,1,0,8)]:
 for j in range(n):
  a,b=x+dx*j,y+dy*j
  print('spot',round(a,2),round(b,2),*(z(o,a,b) for o in obj))
print('file',len(s.objects),len(bpy.data.images),bpy.utils.blend_paths(absolute=True,packed=False)[:3])
