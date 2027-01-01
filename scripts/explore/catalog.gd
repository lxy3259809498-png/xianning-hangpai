extends SceneTree
const Sites=preload("res://places.gd").ALL
func _initialize():
	render.call_deferred()

func render():
	var g=load("res://paths.gd").new()
	assert(g.prepare())
	root.add_child(load("res://campus.scn").instantiate())
	var rig=load("res://light.gd").new()
	rig.quality=2
	root.add_child(rig)
	var cam=Camera3D.new()
	root.add_child(cam)
	cam.far=3600
	cam.near=.085
	cam.fov=68
	var sheet=Image.create(1600,225*ceili(Sites.size()/4.),false,Image.FORMAT_RGB8)
	for i in Sites.size():
		var p=Sites[i][1]
		cam.position=Vector3(p.x,g.height(p)+1.66,p.y)
		var d=Sites[i][2]-p
		cam.rotation=Vector3(deg_to_rad(Sites[i][3]),atan2(-d.x,-d.y),0.)
		for k in 4:await process_frame
		await RenderingServer.frame_post_draw
		var image=root.get_texture().get_image()
		image.convert(Image.FORMAT_RGB8)
		image.save_jpg("res://assets/site%02d.jpg"%i,.90)
		image.resize(400,225,Image.INTERPOLATE_LANCZOS)
		sheet.blit_rect(image,Rect2i(0,0,400,225),Vector2i(i%4*400,i/4*225))
	sheet.save_jpg("res://../qa/sites.jpg",.91)
	print("Rendered ",Sites.size()," exact destinations.")
	quit()
