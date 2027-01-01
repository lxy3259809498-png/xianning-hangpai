"""在 Blender 后台重开模型，核对网格、机位、字面、相邻门店及贴图。"""
from pathlib import Path
import bpy, sys, json
from mathutils import Vector
s=bpy.context.scene
src=Path(bpy.data.filepath)
assert src.name=='咸宁校区_开放世界版.blend' and s['版本']=='1.2'
assert len(s.timeline_markers)==55
assert all(any(m.frame==i and m.camera for m in s.timeline_markers) for i in range(1,56))
assert not any('香酥' in ob.name for ob in s.objects)
names=[o for o in s.objects if o.get('店名')=='临榆炸鸡腿']
assert len(names)==2
for ob in names:
    print('店名网格',ob.name,len(ob.data.vertices),len(ob.data.polygons),tuple(round(i,3) for i in ob.dimensions))
    assert len(ob.data.vertices)>1200 and min(ob.dimensions)>.08
for label in ['可多便利店','手工包子铺','热干面','煎饼豆浆','蜜雪冰城','港仔烧腊','正门石狮','弧顶采光板','图书馆 · 石材分格','临水亭 · 双层瓦当']:
    assert any(label in o.name for o in s.objects),label
missing=[str(p) for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and not Path(p).exists()]
assert not missing,missing
print('材质',len(bpy.data.materials),'物体',len(s.objects),'网格顶点数',sum(len(o.data.vertices) for o in s.objects if o.type=='MESH'),'缺失外链',missing)
if '--deliver' in sys.argv:
    dst=Path(__file__).resolve().parents[2]/src.name
    assert not dst.exists()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=True)
print('开放世界版模型复核通过')
