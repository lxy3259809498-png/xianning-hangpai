extends SceneTree

# 用发布包的相机、路网和界面拍摄。存档隔离由启动脚本的 APPDATA 保证。
var base=OS.get_environment("PROMO").replace("\\","/")
var args=OS.get_cmdline_user_args()
var test="proof" in args
var lane="lane" in args
var kind="lane" if lane else "game"
var out=base.path_join(("qa/play" if test else "shots/")+kind)
var phone=SubViewport.new()
var eye=Camera3D.new()
var poses=[]
var course_length=0.
var last_yaw=0.
var rate=24. if lane else 30.
var view=SubViewport.new()
var g
var cursor=Node2D.new()
var guide=Vector2.ZERO
var f=948 if lane else 120
var step_marks=[]

func _initialize():
	start.call_deferred()

func smooth(a,b):
	return smoothstep(float(a),float(b),float(f))

func point_at(target):
	var d=target-g.camera.position
	g.yaw=atan2(-d.x,-d.z)
	g.pitch=atan2(d.y,Vector2(d.x,d.z).length())
	g.update_camera()

func arrive(n):
	g.warp(g.SPOTS[n][1],n)
	assert(g.in_range()==n)
	g.message_until=0
	g.flash=0

func walk(direction,running=false):
	var before=int(g.phase)
	g.motion(1./rate,direction,running,0.)
	if int(g.phase)>before:step_marks.append(f)

# 先将街道方向变为玩家的前进和侧移输入，转头时仍按路面碰撞行走。
func street(v):
	var front=g.facing()
	walk(Vector2(v.dot(Vector2(-front.y,front.x)),v.dot(front)).limit_length())

func street_view():
	if f==948:
		g.start_walk()
		g.warp(Vector2(137.5,-84.5))
		g.quiet=false
		g.flash=0
		g.message_until=0
		assert(g.point.distance_to(Vector2(137.5,-84.5))<.1)
	else:
		street(Vector2(1,-.18*smooth(1030,1083)))
	point_at(Vector3(159,15.46,-90.85).lerp(Vector3(161.54,15.01,-91.35),smooth(967,1091)))
	g.camera.fov=lerpf(53.7,45.45,smooth(1014,1103))

func follow_path():
	# 先匀速出门，再压缩中段。每个物理子步依然按真实路线爬坡和避让。
	var u=smooth(341,396)
	var goal=course_length-(f-329)*.275-u*(course_length-10.55-75*.275)
	var before=g.phase
	for j in 160:
		if g.remaining_distance(g.route)<=goal:break
		g.turn_free=1.
		g.motion(1./30,Vector2.ZERO,true,0.)
	assert(g.guided and not g.route.is_empty())
	# 加速段对准前方道路，落点前逐渐把视线交给金牛。限制转速消除拐角的瞬间摆头。
	var to=g.point
	var dist=20.
	for p in g.route:
		var delta=p-to
		to+=delta.limit_length(dist)
		dist-=delta.length()
		if dist<=0.:break
	var target=Vector3(to.x,g.paths.height(to)+2.15,to.y).lerp(Vector3(-181,12.03,340.),smooth(367,383))
	var d=target-g.camera.position
	g.yaw+=clampf(angle_difference(g.yaw,atan2(-d.x,-d.z))*lerpf(.24,1.,smooth(371,388)),-.068,.068)
	g.pitch=lerpf(g.pitch,atan2(d.y,Vector2(d.x,d.z).length()),.14)
	g.camera.fov=68.+11.*smooth(332,359)+9.*smooth(380,405)
	g.bob*=.32
	g.update_camera()
	# 听感按屏幕时间记录脚步，避免延时镜头多步音效叠在同一帧。
	g.phase=before+.275/1.68
	if int(g.phase)>int(before):step_marks.append(f)

func pointer():
	if g.state!="map":return
	var k=clampf((f-(275 if f<307 else 311))/14.,0.,1.)
	if k>0. and k<1.:
		cursor.draw_arc(guide,14+38*k,0.,TAU,64,Color(1.,.57,.12,1.-k),5.,true)
	cursor.draw_circle(guide,10.,Color("073d36"),true,-1,true)
	cursor.draw_circle(guide,8.,Color("fffcf5"),true,-1,true)
	cursor.draw_circle(guide,5.,Color("ed833f"),true,-1,true)

func action():
	match f:
		120:
			g.start_walk()
			g.message_until=0
			g.quiet=false
		183:
			assert(g.in_range()==0)
			g.act("stamp")
		240:
			g.map_page(0)
			g.seal_time=0
		275:
			g.act("pin24")
			assert(not g.preview.is_empty())
		330:
			g.act("go")
			assert(g.guided)
			course_length=g.remaining_distance(g.route)
			print("实际导航 ",g.route," 全长 ",course_length)
			g.message_until=0.
		405:
			print("导航抵近 ",g.point," ",g.remaining_distance(g.route)," ",g.journal.meters)
		458:
			assert(g.in_range()==24)
			g.act("stamp")
		510:
			g.act("book")
			g.hud.pointer=Vector2(-1,-1)
		570:
			g.warp(Vector2(152.08,-84.5))
			assert(g.in_range()==27)
			g.flash=0
			g.message_until=0
			g.quiet=true
		675:
			arrive(6)
			g.quiet=true
		705,735:
			g.act("hour")
			g.quiet=true
		765:
			arrive(2)
			g.rig.set_hour(1)
			g.prefs.hour=1
			g.act("photo")
			point_at(Vector3(-234,4.25,397.5))
		840:
			g.act("snap")
		859:
			assert(not g.shoot_file.is_empty())
			g.act("album")
			g.hud.pointer=Vector2(-1,-1)
		900:
			arrive(19)
			g.rig.set_hour(0)
			g.prefs.hour=0
			g.quiet=true
		945:
			arrive(17)
			g.quiet=true
		990:
			g.act("drone")
			g.quiet=true
			g.rig.set_hour(1)
			g.prefs.hour=1

	if f<183:
		g.yaw=lerpf(-1.415,-1.352,smooth(125,183))
		g.pitch=lerpf(.111,.183,smooth(127,190))
		walk(Vector2(0,1))
	elif f<240:
		walk(Vector2.ZERO)
		g.camera.fov=68.-5.4*smooth(183,251)
	elif f<330:
		g.camera.fov=68.
		var u=smooth(242,272)
		g.hud.center=Vector2(194,161).lerp(Vector2(-226,319),u)
		g.hud.zoom=lerpf(g.hud.fit_zoom(),2.65,u)
		var pin=g.hud.project(g.SPOTS[24][1])
		guide=Vector2(406,322).lerp(pin,smooth(249,275)).lerp(Vector2(1343,651),smooth(286,311))
		g.hud.pointer_move(guide)
	elif f<405:
		follow_path()
	elif f<510:
		if f<448:
			g.turn_free=.1
			walk(Vector2.ZERO,true)
		else:
			walk(Vector2.ZERO)
		g.message_until=0
		var prev=Vector2(g.yaw,g.pitch)
		point_at(Vector3(-181,12.03,340.0))
		g.yaw=prev.x+clampf(angle_difference(prev.x,g.yaw),-.068,.068)
		g.pitch=lerpf(prev.y,g.pitch,.25)
		g.update_camera()
		g.camera.fov=lerpf(88.,64.,smooth(423,492))
	elif f<570:
		g.camera.fov=68.
		g.hud.pointer=Vector2(165,774) if f>525 else Vector2(-1,-1)
	elif f<675:
		street(Vector2(1.-smooth(634,674),-.34*smooth(605,660)))
		point_at(Vector3(156.8,15.56,-91.4).lerp(Vector3(161.537,15.08,-91.35),smooth(570,625)))
		g.camera.fov=61.-11.*smooth(587,671)
	elif f<765:
		walk(Vector2(0,1))
		g.camera.fov=55.-10.*(f-675)/90.
		point_at(Vector3(-180,17,145))
	elif f<840:
		g.lens=62.-34.*smooth(768,831)
		g.frame_lens()
	elif f>=900 and f<945:
		g.camera.fov=57.-17.*smooth(890,956)
		walk(Vector2(.4,0))
	elif f>=945 and f<990:
		g.camera.fov=60.
		g.yaw=-.225
		walk(Vector2(0,1),true)
	elif f>=990:
		var u=(f-990.)/210.
		g.aerial=Vector3(-148.-173.*u,70.+110.*u,43.+207.*u)
		g.update_camera()
		point_at(Vector3(24.-46.*u,11.,-5.+68.*u))
		g.camera.fov=56.
	cursor.queue_redraw()

func vertical_view():
	var use=lane or (570<=f and f<765) or f>=900
	phone.render_target_update_mode=SubViewport.UPDATE_ONCE if use else SubViewport.UPDATE_DISABLED
	if not use:return
	eye.global_transform=g.camera.global_transform
	eye.fov=g.camera.fov
	if lane:eye.fov=68.35+17.*smooth(1014,1103)
	elif f<675:
		eye.fov=74.+17.*smooth(587,674)
		eye.look_at(Vector3(161.537,15.24,-91.26))
	elif f<765:eye.fov=g.camera.fov*1.38
	elif f<945:eye.fov=g.camera.fov*1.28
	elif f<990:eye.fov=73.
	else:eye.fov=64.

func save_frame(v,folder):
	var img=v.get_texture().get_image()
	assert(img.get_size()==v.size)
	var dest=folder.path_join("%04d.jpg"%f)
	assert(test or not FileAccess.file_exists(dest))
	var err=img.save_jpg(dest,.979)
	if err!=OK:
		push_error("录制写入错误 "+str(err))
		quit(1)

func start():
	if not OS.get_environment("APPDATA").replace("\\","/").begins_with(base+"/qa/"):
		push_error("需要单独的录制目录")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.make_dir_recursive_absolute(out+"V")
	view.size=Vector2i(960,540) if test else Vector2i(3840,2160)
	view.size_2d_override=Vector2i(1600,900)
	view.size_2d_override_stretch=true
	view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	view.screen_space_aa=Viewport.SCREEN_SPACE_AA_FXAA
	root.add_child(view)
	g=load("res://main.tscn").instantiate()
	g.testing=true
	view.add_child(g)
	g.set_physics_process(false)
	while not g.loaded:
		if g.load_error:
			push_error(g.load_error)
			quit(1)
			return
		await process_frame
	assert(g.journal.seq==0 and g.journal.stamps.is_empty())
	g.set_process(false)
	g.rig.detail(2)
	phone.size=Vector2i(324,576) if test else Vector2i(1080,1920)
	phone.world_3d=view.world_3d
	phone.screen_space_aa=Viewport.SCREEN_SPACE_AA_FXAA
	phone.render_target_update_mode=SubViewport.UPDATE_DISABLED
	root.add_child(phone)
	phone.add_child(eye)
	eye.near=g.camera.near
	eye.far=g.camera.far
	eye.current=true
	view.add_child(cursor)
	cursor.draw.connect(pointer)
	for j in 10:await process_frame
	var selects=[120,152,180,185,207,239,240,257,276,295,323,330,371,404,405,422,439,449,457,463,497,512,545,570,594,622,623,650,673,675,704,716,750,765,800,839,841,855,862,885,900,944,945,987,990,1030,1080,1199]
	selects.append_array([336,345,355,365,376,381,386,392,396,400,409,415,418,426,429,433,436,443,458,459,580,604,614,634,644,664,674,840,842,843,844])
	if lane:selects=[948,949,968,988,1008,1028,1048,1068,1088,1103]
	while f<(1104 if lane else 1200):
		g._process(1./rate)
		if lane:street_view()
		else:action()
		vertical_view()
		poses.append([f,g.point.x,g.point.y,g.camera.position.y,g.yaw,g.pitch,g.camera.fov,g.flash,g.journal.stamps.size(),g.journal.files.size()])
		if not lane and 331<=f and f<=457:assert(absf(angle_difference(last_yaw,g.yaw))<.07)
		last_yaw=g.yaw
		await process_frame
		await RenderingServer.frame_post_draw
		if f in selects:print(f," ",g.state," ",g.point," ",g.in_range()," ",g.seal," ",g.camera.fov)
		if not test or f in selects:
			save_frame(view,out)
			if lane or (570<=f and f<765) or f>=900:save_frame(phone,out+"V")
		if not lane and f in [239,509,596,674,764]:
			var quiet=g.quiet
			await g.shoot()
			g.quiet=quiet
			assert(not g.shoot_file.is_empty())
			g.flash=0
			g.message_until=0
		f+=1
	if not lane:assert(g.journal.stamps.size()==2 and g.journal.files.size()==6)
	var trace=FileAccess.open(out.path_join("poses.json"),FileAccess.WRITE)
	trace.store_string(JSON.stringify(poses))
	trace.close()
	trace=FileAccess.open(out.path_join("steps.json"),FileAccess.WRITE)
	trace.store_string(JSON.stringify(step_marks))
	trace.close()
	print("GAME PASS ",g.journal.stamps.keys()," ",g.journal.files.size()," ",view.size)
	phone.queue_free()
	await process_frame
	await g.exit_walk()
