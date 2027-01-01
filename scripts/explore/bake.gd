extends SceneTree
# 资源构建只读一次 Blender 导出的中间数据。最终游戏仅读取 scn 和二进制步行层。
const SOURCE="res://../"
var world=Node3D.new()
var materials={}
var trunks=[]
var flat=QuadMesh.new()
var vegetation=0

func header(f):
	return JSON.parse_string(f.get_buffer(f.get_32()).get_string_from_utf8())

func vec(c):
	return Vector3(c[0],c[1],c[2]) if c is Array else Vector3.ONE*c

func make_mat(label,info):
	if info.has("glass"):
		var glass=StandardMaterial3D.new()
		glass.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		glass.albedo_color=Color(.63,.87,.92,.235)
		glass.metallic=.3
		glass.roughness=.085
		glass.cull_mode=BaseMaterial3D.CULL_DISABLED
		return glass
	var mat=ShaderMaterial.new()
	mat.resource_name=label
	mat.shader=load("res://campus.gdshader")
	for k in ["rough","metal","glow"]:
		mat.set_shader_parameter(k,info.get(k,0.0))
	mat.set_shader_parameter("tone",vec(info.rgb))
	if info.has("tex"):
		mat.set_shader_parameter("tile",load("res://assets/%s_diff_1k.jpg"%info.tex))
		mat.set_shader_parameter("tint",vec(info.get("tint",1.0)))
		mat.set_shader_parameter("weight",info.get("weight",.75))
		mat.set_shader_parameter("depth",minf(.017,info.get("relief",.004)))
	var kind=0
	if label.begins_with("植被"):kind=1
	if label.ends_with("镀膜"):kind=2
	if label.ends_with("湖绿细波"):kind=3
	if label.ends_with("反光水帘"):kind=4
	if label.ends_with("混生草坪"):kind=5
	mat.set_shader_parameter("kind",kind)
	return mat

func add(instance,title):
	instance.name=title.validate_node_name()
	world.add_child(instance,true)
	instance.owner=world
	return instance

func load_geometry():
	var f=FileAccess.open(SOURCE+"world.dat",FileAccess.READ)
	var info=header(f)
	for k in info:materials[k]=make_mat(k,info[k])
	while true:
		var desc=header(f)
		if not desc:break
		var mesh=ArrayMesh.new()
		mesh.resource_name=desc[0]
		for part in desc[3]:
			var arr=[]
			arr.resize(Mesh.ARRAY_MAX)
			var n=int(part[1])
			arr[Mesh.ARRAY_VERTEX]=f.get_buffer(12*n).to_vector3_array()
			arr[Mesh.ARRAY_NORMAL]=f.get_buffer(12*n).to_vector3_array()
			arr[Mesh.ARRAY_TEX_UV]=f.get_buffer(8*n).to_vector2_array()
			arr[Mesh.ARRAY_INDEX]=f.get_buffer(4*int(part[2])).to_int32_array()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
			mesh.surface_set_material(mesh.get_surface_count()-1,materials[part[0]])
		if desc[2]>=0:
			assert(trunks.size()==int(desc[2]))
			trunks.append(mesh)
			continue
		var item=add(MeshInstance3D.new(),desc[0])
		item.mesh=mesh
		item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		if mesh.get_aabb().size.length()<10:item.visibility_range_end=146
		if desc[0].contains("外廊阳台"):item.visibility_range_end=168
		if desc[1]=="17" or desc[0]=="卧龙山 · 校园台地":
			item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	f.close()
	print("Geometry ",world.get_child_count()," Tree prototypes ",trunks.size()," Materials ",materials.size())

func batch(proto,points,bounds,far,outer):
	var mesh=MultiMesh.new()
	mesh.transform_format=MultiMesh.TRANSFORM_3D
	mesh.use_custom_data=far
	mesh.mesh=proto
	mesh.instance_count=points.size()
	mesh.custom_aabb=bounds
	for i in points.size():
		var row=points[i]
		var t:Transform3D=row[0]
		var id=int(row[1])
		if far:
			var height=.46 if id<6 else .61 if id==6 else 0.
			var scale=1.34 if id<6 else 1.68 if id==6 else 2.26
			var dims=t.basis.get_scale()
			t.origin.y+=height*dims.y
			t.basis=Basis.from_scale(dims*scale)
			mesh.set_instance_custom_data(i,Color(id%4,id/4,randf_range(.65,.90),0))
		mesh.set_instance_transform(i,t)
	vegetation+=1
	var node=add(MultiMeshInstance3D.new(),"冠%04d"%vegetation if far else "木%04d"%vegetation)
	node.multimesh=mesh
	node.custom_aabb=bounds
	if far:
		node.visibility_range_begin=0 if outer else 29
		node.visibility_range_end=720 if outer else 910
		if outer:node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	else:
		node.visibility_range_end=29

func forest():
	var m=ShaderMaterial.new()
	m.shader=load("res://grove.gdshader")
	m.set_shader_parameter("side",load("res://assets/tree.png"))
	m.set_shader_parameter("crown",load("res://assets/crown.png"))
	flat.material=m
	flat.size=Vector2.ONE
	var a=FileAccess.get_file_as_bytes(SOURCE+"trees.dat").to_float32_array()
	var tiles={}
	for i in range(0,a.size(),8):
		var p=Vector3(a[i],a[i+2],-a[i+1])
		var b=Basis(Vector3.UP,a[i+6]).scaled_local(Vector3(a[i+3],a[i+5],a[i+4]))
		var id=int(a[i+7])
		var size=16 if id<12 else 130
		var cell=Vector3i(floori(p.x/size),size,floori(p.z/size))
		if not tiles.has(cell):tiles[cell]=[]
		tiles[cell].append([Transform3D(b,p),id if id<12 else id-12])
	for cell in tiles:
		var aabb=AABB(Vector3(cell.x*cell.y-9,-4,cell.z*cell.y-9),Vector3(cell.y+18,54 if cell.y==16 else 90,cell.y+18))
		var points=tiles[cell]
		batch(flat,points,aabb,true,cell.y!=16)
		if cell.y!=16:continue
		var variants={}
		for row in points:
			if not variants.has(row[1]):variants[row[1]]=[]
			variants[row[1]].append(row)
		for id in variants:batch(trunks[id],variants[id],aabb,false,false)
	print("Vegetation ",a.size()/8," grouped into ",vegetation," batches")

func _initialize():
	seed(4212)
	world.name="湖北商贸学院 · 咸宁校区"
	var grid=FileAccess.get_file_as_bytes(SOURCE+"ground.dat")
	assert(grid.size()==4800*3720*2+1200*930)
	var dst=FileAccess.open("res://ground.bin",FileAccess.WRITE)
	dst.store_buffer(grid.compress(FileAccess.COMPRESSION_ZSTD))
	print("Compressed terrain ",dst.get_position())
	dst.close()
	if "--terrain" not in OS.get_cmdline_user_args():
		if DisplayServer.get_name()=="headless":
			push_error("MultiMesh 变换需要图形设备。请去掉 --headless 再烘焙。")
			world.free()
			quit(2)
			return
		load_geometry()
		forest()
		var packed=PackedScene.new()
		var status=packed.pack(world)
		assert(status==OK)
		status=ResourceSaver.save(packed,"res://campus.scn",ResourceSaver.FLAG_COMPRESS)
		assert(status==OK)
		print("Baked ",world.get_child_count()," world nodes")
	world.free()
	quit()
