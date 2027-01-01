"""Blender 后台转换，读取材质版或其另存的实景修订版。米制坐标 (x,y,z) -> (x,z,-y)。"""
import bpy, json, struct, math, ast
import numpy as np
from pathlib import Path
work=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.unit_settings.scale_length==1 and '材质版' in s.name
s.frame_set(25)
bpy.context.view_layer.update()
def read(a,k,n=1,dtype=np.float32):
    v=np.empty((len(a),n),dtype)
    a.foreach_get(k,v.ravel())
    return v if n>1 else v[:,0]
def game(p):
    return p[:,(0,2,1)] * np.array([1,1,-1],np.float32)
def dump(f,desc):
    raw=json.dumps(desc,ensure_ascii=False,separators=(',',':')).encode()
    f.write(struct.pack('<I',len(raw))+raw)
def mat_info():
    opts={}
    for n in ast.walk(ast.parse((work.parent/'color/shaders.py').read_text('utf-8-sig'))):
        if isinstance(n,ast.Call) and getattr(n.func,'id','')=='material' and isinstance(n.args[1],ast.Constant):
            opts[n.args[1].value]={p.arg:ast.literal_eval(p.value) for p in n.keywords}
    result={}
    # 地表烘焙表中的 1.0 材质编号必须保持不变，新增材质统一追加。
    original=json.loads((work/'base1/layout.json').read_text('utf-8'))['mats']
    for m in sorted(bpy.data.materials,key=lambda t:(t.name not in original,t.name)):
        if not m.users:continue
        info=opts.get(m.name,{})
        if m.name.startswith('临榆 · '):
            bs=m.node_tree.nodes.get('Principled BSDF')
            info['glow']=float(bs.inputs['Emission Strength'].default_value)
        info.update(rgb=[round(float(x),6) for x in m.diffuse_color[:3]],rough=m.roughness,metal=m.metallic)
        result[m.name]=info
    assert list(result)[:len(original)]==original and len(result)<256
    return result
materials=mat_info()
print('Materials',len(materials))
meshfile=open(work/'world.dat','wb')
colfile=open(work/'triangles.dat','wb')
dump(meshfile,materials)
names=[]
veg=[]
def collision(name,group,pos,idx,mi,matnames):
    # 平地、立面、树干在地表烘焙阶段分别处理。忽略字形、路面标线和装饰细节。
    if group in ('17','植物原型') or name=='鹿苑 · 饲草' or len(matnames)==1 and any(x in matnames[0] for x in ('铭牌','灯箱','交通','座椅')):return
    if '外廊阳台' in name or '印花' in name or '菜单' in name or '食 堂 公 示 栏' in name:return
    take=np.ones(len(idx),bool)
    if group in ('08','09','11','03','04','05','06','07','07A','07B','07E') and pos[:,2].min()>0:
        take&=np.min(pos[idx,2],axis=1)<pos[:,2].min()+9
    if not take.any():return
    # 三角形记录保留材质及对象 ID，便于烘焙遮挡、道路和足下材质。
    ids=np.array([list(materials).index(m) for m in matnames],'i')
    raw=np.empty((int(take.sum()),10),'<f4')
    raw.view('<i4')[:,0]=len(names)*256+ids[mi[take]]
    raw[:,1:]=pos[idx[take]].reshape(-1,9)
    raw.tofile(colfile)
    names.append((group,name))
def write_object(o,tree=-1):
    name=o.name
    group=o.users_collection[0].name.split()[0]
    if name=='展台背景' or o.type!='MESH' or o.hide_render or o.users_collection[0].hide_render:return
    me=o.data
    local=read(me.vertices,'co',3)
    matrix=np.array(o.matrix_world,dtype=np.float32)
    raw=local@matrix[:3,:3].T+matrix[:3,3]
    keep=None
    if o.get('实例数'):
        a=me.attributes
        mask=read(a['植点'].data,'value',1,bool)
        assert mask.sum()==o['实例数']
        sz=read(a['比例'].data,'vector',3)[mask]
        typ=read(a['树种'].data,'value',1,np.int32)[mask]
        rot=read(a['方位角'].data,'vector',3)[mask,2]+o.rotation_euler.z
        veg.append(np.c_[raw[mask],sz,rot,typ].astype('<f4'))
        keep=~read(a['植被代理'].data,'value',1,bool)
    if not len(me.polygons):return
    matnames=[m.name for m in me.materials]
    if name=='环境 · 轮廓外缓坡':
        # 远山原网格为规则采样。校园内部已另有专属三角网。
        w=int(np.where(local[:,1]!=local[0,1])[0][0])
        grid=np.arange(len(local),dtype='i').reshape(-1,w)
        a=grid[np.r_[np.arange(0,len(grid)-1,3),len(grid)-1]][:,np.r_[np.arange(0,w-1,3),w-1]]
        b,c,d,e=a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]
        idx=np.stack((b,c,d,b,d,e),-1).reshape(-1,3)
        mi=(local[idx[:,0],2]>17).astype('i')
    else:
        me.calc_loop_triangles()
        idx=read(me.loop_triangles,'vertices',3,np.int32)
        mi=read(me.polygons,'material_index',1,np.int32)[read(me.loop_triangles,'polygon_index',1,np.int32)]
        if keep is not None:
            sel=keep[idx[:,0]]
            mi,idx=mi[sel],idx[sel]
    if len(idx)==0:return
    assert all(n in materials for n in matnames if n)
    if tree<0 and not name.startswith("金牛 · 铜铸") and not name.startswith("金牛 · 角、"):collision(name,group,raw,idx,mi,matnames)
    terrain=name in ('卧龙山 · 校园台地','环境 · 轮廓外缓坡')
    organic=name=='金牛 · 铜铸主体'
    if organic:
        normals=game(read(me.vertices,'normal',3)@np.linalg.inv(matrix[:3,:3]))
    elif terrain:
        normals=game(read(me.vertices,'normal',3))
        normals[normals[:,1]<0]*=-1
    # 根据 Blender 的局部法线决定每个面的贴图平面，保留米制砖缝。
    norm=None
    if not (terrain or organic):
        a,b,c=local[idx[:,0]],local[idx[:,1]],local[idx[:,2]]
        norm=np.cross(b-a,c-a)
        norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-8)
        axes=np.argmax(abs(norm),axis=1)
        norm=game(norm@np.linalg.inv(matrix[:3,:3]))
        norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-8)
    pos=game(raw)
    parts=[]
    for j in np.unique(mi):
        mid=matnames[j]
        keep=mi==j
        i=idx[keep][:,(0,2,1)]
        if terrain or organic:
            vertices,ix=np.unique(i.ravel(),return_inverse=True)
            points=pos[vertices]
            ns=normals[vertices]
            uv=raw[vertices,:2]*[1,-1]
        else:
            # 按面拆分硬边，四边形的对角线两侧共享顶点。
            f=np.where(keep)[0]
            key=np.column_stack([i.reshape(-1),np.repeat(np.rint(norm[f]*1024).astype(np.int32),3,axis=0)])
            key=key.view('V16').ravel()
            _,first,ix=np.unique(key,return_index=True,return_inverse=True)
            vertices=i.ravel()[first]
            points=pos[vertices]
            face=f[first//3]
            ns=norm[face]
            ax=axes[face]
            rotate=any(n.type=='VECT_TRANSFORM' for n in bpy.data.materials[mid].node_tree.nodes)
            p=raw if not rotate else raw@np.linalg.inv(matrix[:3,:3]).T
            uv=np.stack((p[vertices,np.where(ax==0,1,0)],-p[vertices,np.where(ax==2,1,2)]),1)
        uv=uv/materials[mid].get('meters',1)
        # 使 UV 靠近零，降低大地块上的量化误差。
        uv-=np.floor(uv.mean(0))
        parts.append((mid,points,ns,uv,ix))
    dump(meshfile,[name,group,tree,[[m,len(pt),ix.size] for m,pt,n,uv,ix in parts]])
    for m,pt,n,uv,ix in parts:
        assert np.isfinite(pt).all() and np.isfinite(n).all()
        for val in (pt,n,uv):np.ascontiguousarray(val,'<f4').tofile(meshfile)
        np.ascontiguousarray(ix,'<i4').tofile(meshfile)
    print(name,len(idx),flush=True)
for o in s.objects:write_object(o)
for i,o in enumerate(bpy.data.collections['植物原型 · 共享网格'].objects):
    assert int(o.name[:2])==i
    if i<12:write_object(o,i)
v=np.vstack(veg)
assert int((v[:,7]<12).sum())==6880+sum(ob.get('实例数',0) for ob in s.objects if ob.name.startswith('生活区与文体 ·'))
v.tofile(work/'trees.dat')
dump(meshfile,[])
meshfile.close()
colfile.close()
(work/'layout.json').write_text(json.dumps(dict(groups=names,mats=list(materials)),ensure_ascii=False),'utf-8')
print('EXPORTED',len(names),len(v),(work/'world.dat').stat().st_size)
