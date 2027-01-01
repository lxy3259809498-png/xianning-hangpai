extends Node
const Paths=preload("res://paths.gd")
const Places=preload("res://places.gd")
const LightRig=preload("res://light.gd")
const CAMPUS="res://campus.scn"
const SPOTS=Places.ALL

var paths=Paths.new()
var journal=preload("res://journal.gd").new()
var prefs=journal.settings
var rig
var camera=Camera3D.new()
var hud
var state="title"
var return_page="walk"
var loaded=false
var progress=0.
var load_error=""
var nav_thread=Thread.new()
var started=false
var quiet=false
var testing="--walk-test" in OS.get_cmdline_user_args()

var point=Paths.SPAWN
var yaw=-1.416
var pitch=.143
var height=0.
var phase=0.
var bob=0.
var jump=0.
var jump_speed=0.
var auto_save=0.
var dirty=false
var drone=false
var aerial=Vector3.ZERO
var foot_view=Vector2.ZERO
var selected=Places.FOOD
var picked=SPOTS[selected][1]
var preview=PackedVector2Array()
var target=-2
var pin=Vector2.INF
var route=PackedVector2Array()
var guided=false
var passed_from=point
var recalc=0.
var turn_free=0.
var stopped=0.
var message=""
var message_until=0.
var seal=-1
var seal_time=0.
var flash=0.
var lens=59.
var grid=true
var taking=false
var closing=false
var sounds={}
var wind=AudioStreamPlayer.new()
var steps=AudioStreamPlayer.new()
var effects=AudioStreamPlayer.new()
var shoot_file=""

func _ready():
	get_tree().auto_accept_quit=false
	if not testing:
		DisplayServer.window_set_min_size(Vector2i(960,540))
		if prefs.fullscreen:fullscreen(true)
	add_child(camera)
	get_viewport().size_changed.connect(frame_lens)
	camera.near=.085
	camera.far=3600
	camera.fov=68.
	for n in ["grass","stone","seal","click","shutter","leaves"]:
		sounds[n]=load("res://assets/"+n+".wav")
	add_child(wind)
	add_child(steps)
	add_child(effects)
	wind.stream=sounds.leaves
	wind.stream.loop_mode=AudioStreamWAV.LOOP_FORWARD
	wind.stream.loop_end=wind.stream.get_length()*wind.stream.mix_rate
	wind.volume_db=-9
	volume(0.)
	hud=load("res://hud.gd").new()
	hud.game=self
	add_child(hud)
	if ResourceLoader.load_threaded_request(CAMPUS,"PackedScene")!=OK:
		load_error="校园场景文件缺失，请检查游戏数据包。"
		return
	if nav_thread.start(paths.prepare)!=OK:load_error="无法启动路网加载线程。"
	if testing and OS.has_environment("WALK_QA"):
		add_child(load("res://verify.gd").new())

func loading():
	if load_error!="":return
	var percent=[]
	var status=ResourceLoader.load_threaded_get_status(CAMPUS,percent)
	if status==ResourceLoader.THREAD_LOAD_FAILED or status==ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		load_error="校园场景载入失败，请将程序和数据包放在同一目录。"
		return
	progress=(float(percent[0])*.84 if percent else .02)+(0. if nav_thread.is_alive() else .1)
	if status!=ResourceLoader.THREAD_LOAD_LOADED or nav_thread.is_alive():return
	if not nav_thread.wait_to_finish():
		load_error="步行数据损坏，请检查游戏数据包。"
		return
	var packed=ResourceLoader.load_threaded_get(CAMPUS)
	if not packed:
		load_error="未能读取校园模型。"
		return
	var world=packed.instantiate()
	add_child(world)
	rig=LightRig.new()
	rig.hour=prefs.hour
	rig.quality=prefs.quality
	add_child(rig)
	if not journal.pose.is_empty():
		var p=Vector2(journal.pose[0],journal.pose[1])
		if not paths.sample(p):p=paths.snap(p,12)
		if p.is_finite():
			point=p
			yaw=journal.pose[2]
			pitch=journal.pose[3]
		else:journal.recovered=true
	height=paths.height(point)
	update_camera()
	progress=1.
	loaded=true
	print("CAMPUS READY ",world.get_child_count()," nodes · ",SPOTS.size()," spots · ",point)

func _process(dt):
	if not loaded:loading()
	flash=maxf(0.,flash-dt*3.8)
	if seal_time>0:seal_time=maxf(0.,seal_time-dt)
	if hud:hud.queue_redraw()

func _notification(what):
	if what==NOTIFICATION_WM_CLOSE_REQUEST:
		exit_walk()
	elif what==NOTIFICATION_APPLICATION_FOCUS_OUT and not testing and started and not closing:
		if state in ["walk","photo"] and not taking:page("pause")
		save_walk()

func _exit_tree():
	if nav_thread.is_started():nav_thread.wait_to_finish()
	if started and dirty:save_walk()

func save_walk()->bool:
	if not started:return true
	var pose=foot_view if drone else Vector2(yaw,pitch)
	if not journal.write(point,pose.x,pose.y):
		notify("未能写入存档，请检查可用空间。",5)
		return false
	dirty=false
	auto_save=0
	return true

func exit_walk(code=0):
	if closing:return
	if started and not save_walk() and not testing:
		if state!="save_error":
			page("save_error")
			return
	closing=true
	set_physics_process(false)
	var pending=[]
	for voice in [wind,steps,effects]:
		if voice.has_stream_playback():pending.append(weakref(voice.get_stream_playback()))
		voice.stop()
		voice.stream=null
	# 读取大照片的长帧可能一次消耗完计时器，直接等混音线程释放最后的播放实例。
	var end=Time.get_ticks_msec()+1000
	while Time.get_ticks_msec()<end and pending.any(func(ref):return ref.get_ref()!=null):
		await get_tree().process_frame
	get_tree().quit(code)

func notify(s,t=2.65):
	message=s
	message_until=Time.get_ticks_msec()*.001+t

func sound(key):
	effects.stream=sounds[key]
	effects.play()

func volume(d):
	prefs.volume=clampf(prefs.volume+d,0.,1.)
	AudioServer.set_bus_volume_db(0,linear_to_db(prefs.volume))
	AudioServer.set_bus_mute(0,prefs.volume<.005)

func fullscreen(value):
	prefs.fullscreen=value
	if not testing:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if value else DisplayServer.WINDOW_MODE_WINDOWED)

func time_change():
	prefs.hour=(prefs.hour+1)%3
	rig.set_hour(prefs.hour)
	notify(LightRig.HOURS[prefs.hour])
	dirty=true

func page(to):
	if state=="photo" and to!="photo":camera.fov=68
	if to!=state:message_until=0.
	state=to
	quiet=false
	turn_free=0
	hud.page_changed()
	if not testing:
		Input.mouse_mode=Input.MOUSE_MODE_CAPTURED if to in ["walk","photo"] else Input.MOUSE_MODE_VISIBLE
	if to=="photo":
		guided=false
		lens=60.
		frame_lens()
	if to=="pause" and dirty:save_walk()

func start_walk():
	if not loaded:return
	sound("click")
	started=true
	page("walk")
	wind.play()
	if journal.recovered:notify("已跳过不完整的记录，使用最近有效进度。",5)
	elif journal.seq>0:notify("上次的位置和印章已恢复")
	else:notify("走近校门按 E 盖章，按 M 选一条路线。",5)
	dirty=true

func facing()->Vector2:
	return Vector2(-sin(yaw),-cos(yaw))

func place_look(i):
	var dir=SPOTS[i][2]-point
	yaw=atan2(-dir.x,-dir.y)
	pitch=deg_to_rad(SPOTS[i][3])

func here()->Vector2:
	return Vector2(aerial.x,aerial.z) if drone else point

func nearest()->int:
	return Places.nearest(here())

func in_range()->int:
	if drone or jump>.04:return -1
	var i=nearest()
	if point.distance_to(SPOTS[i][1])>Places.RADIUS:return -1
	if not paths.clear(point,SPOTS[i][1]):return -1
	return i

func stamp():
	var i=in_range()
	if i<0:
		notify("请先降落到步行模式" if drone else "走到打卡点 6 米内，留意盖章提示。")
		return
	var label=SPOTS[i][0]
	var fresh=not journal.stamps.has(label)
	if fresh:
		journal.stamps[label]=Time.get_datetime_string_from_system(false,true).left(16)
		dirty=true
		if not save_walk():
			journal.stamps.erase(label)
			return
	seal=i
	seal_time=3.65
	message_until=0.
	sound("seal" if fresh else "click")
	if i==target:cancel_route()

func remaining_distance(path:PackedVector2Array)->float:
	var dist=0.
	var at=point
	for v in path:
		dist+=at.distance_to(v)
		at=v
	return dist

func route_title(i):
	return SPOTS[i][0] if i>=0 else "自选位置"

func cancel_route():
	route.clear()
	target=-2
	pin=Vector2.INF
	guided=false
	stopped=0.

func choose(i,p=Vector2.ZERO):
	var spot=SPOTS[i][1] if i>=0 else paths.snap(p,10)
	if not spot.is_finite():
		notify("这里没有可走的路，请点附近的陆地。")
		return
	selected=i
	picked=spot
	preview=paths.route(point,picked)

func map_page(i=-2):
	page("map")
	if i>=0:choose(i)
	elif target!=-2:choose(target,pin)
	else:choose(selected,picked)
	hud.frame_map()

func follow(auto_walk):
	if preview.is_empty():
		notify("没有连通的步道，请改选附近的路面。")
		return
	if drone:fly()
	if point.distance_to(picked)<.35:
		cancel_route()
		page("walk")
		if selected>=0:place_look(selected)
		notify("已到达"+route_title(selected))
		return
	route=preview.duplicate()
	target=selected
	pin=picked
	passed_from=point
	guided=auto_walk
	stopped=0.
	page("walk")
	notify(("自动步行中，方向键可接管" if guided else "沿指引前往"+route_title(target)))

func warp(at:Vector2,id=-1):
	if not at.is_finite() or not paths.sample(at):
		notify("落点被遮挡，请重新选点。")
		return
	if drone:fly()
	cancel_route()
	point=at
	jump=0.
	jump_speed=0.
	bob=0.
	height=paths.height(point)
	if id>=0:place_look(id)
	elif at==Paths.SPAWN:
		yaw=-1.416
		pitch=.143
	elif pitch<-.5:pitch=0.
	page("walk")
	update_camera()
	flash=.42
	seal_time=0.
	notify("已到达"+route_title(id) if id>=0 else "已返回正门" if at==Paths.SPAWN else "已抵达所选位置")
	save_walk()

func fly():
	if not drone:
		foot_view=Vector2(yaw,pitch)
		aerial=Vector3(point.x,98.,point.y)
		pitch=-.68
		guided=false
		notify("航拍中，空格上升，Ctrl 下降，F 回到原地。",4)
	else:
		yaw=foot_view.x
		pitch=foot_view.y
		notify("已回到步行位置")
	drone=not drone
	update_camera()

func update_camera():
	camera.position=aerial if drone else Vector3(point.x,height+1.66+jump+bob,point.y)
	camera.rotation=Vector3(pitch,yaw,0.)

func turn_towards(d:Vector2,dt,angle=0.):
	if d.length_squared()<.00001:return
	yaw=lerp_angle(yaw,atan2(-d.x,-d.y),1.-exp(-5.7*dt))
	pitch=lerpf(pitch,angle,1.-exp(-4.*dt))

func check_course(dt):
	if route.is_empty():return
	recalc-=dt
	while not route.is_empty():
		var near=point.distance_to(route[0])<(.008 if guided else 2.25)
		if not near and not guided and route.size()>1 and point.distance_to(route[1])<route[0].distance_to(route[1]) and paths.clear(point,route[1]):near=true
		if not near:break
		passed_from=route[0]
		route.remove_at(0)
	if route.is_empty():
		if guided and target>=0 and turn_free<=0:place_look(target)
		notify("到达"+route_title(target)+("，按 E 盖章" if target>=0 else ""))
		cancel_route()
	elif recalc<=0 and not guided:
		recalc=1.5
		var diff=Geometry2D.get_closest_point_to_segment(point,passed_from,route[0]).distance_to(point)
		if diff>8. or not paths.clear(point,route[0]):
			var new_course=paths.route(point,pin)
			if not new_course.is_empty():
				passed_from=point
				route=new_course

func motion(dt,direction:Vector2,running,vertical):
	var step_dir=facing()
	var delta=step_dir*direction.y+Vector2(-step_dir.y,step_dir.x)*direction.x
	if drone:
		aerial+=Vector3(delta.x,vertical,delta.y)*(80. if running else 25.)*dt
		aerial=aerial.clamp(Vector3(-422,53,-316),Vector3(805,530,645))
		update_camera()
		return
	turn_free-=dt
	if direction.length_squared()>.01 and guided:
		guided=false
		notify("已接管步行，按 G 可继续跟随")
	check_course(dt)
	var speed=7.45 if running else 3.36
	var d=delta*speed*dt
	if guided and not route.is_empty():
		var to=route[0]-point
		d=to.limit_length((8.25 if running else 5.46)*dt)
		if turn_free<=0:
			var ahead=to
			if to.length()<2.5 and route.size()>1:ahead+=route[0].direction_to(route[1])*(2.5-to.length())
			turn_towards(ahead,dt,.026)
	var old=point
	if d.length_squared()>0:point=paths.slide(point,d)
	var moved=old.distance_to(point)
	if guided and moved<.0001:
		stopped+=dt
		if stopped>.6:
			guided=false
			notify("前方受阻，请绕开或重新选一条路线。")
	else:stopped=0.
	if jump>0. or jump_speed>0.:
		jump_speed-=14.5*dt
		jump=maxf(0.,jump+jump_speed*dt)
		if jump==0:jump_speed=0.
	height=lerpf(height,paths.height(point),1.-exp(-19.*dt))
	if moved>.0001:
		journal.meters+=moved
		dirty=true
		var last=int(phase)
		phase+=moved/(1.68 if running else 1.35)
		if int(phase)>last and jump==0:
			steps.stream=sounds.grass if paths.sample(point)>>12==1 else sounds.stone
			steps.pitch_scale=randf_range(.87,1.14)
			steps.volume_db=-11 if running else -14
			steps.play()
	var sway=sin(phase*TAU)*.029 if moved>.0001 and prefs.sway and state!="photo" else 0.
	bob=lerpf(bob,sway,1.-exp(-21.*dt))
	update_camera()

func _physics_process(dt):
	if not started or taking or state not in ["walk","photo"]:return
	var movement=Vector2(int(key(KEY_D))-int(key(KEY_A)),int(key(KEY_W))-int(key(KEY_S))).limit_length()
	var vertical=int(key(KEY_SPACE))-int(key(KEY_CTRL))
	if key(KEY_LEFT) or key(KEY_RIGHT) or key(KEY_UP) or key(KEY_DOWN):
		look(Vector2(int(key(KEY_RIGHT))-int(key(KEY_LEFT)),int(key(KEY_DOWN))-int(key(KEY_UP)))*dt*820.)
	motion(dt,movement,key(KEY_SHIFT),vertical)
	auto_save+=dt
	if auto_save>12. and dirty:save_walk()

func key(k):
	return Input.is_physical_key_pressed(k)

func look(change):
	var factor=prefs.sensitivity*.0022*(lens/68. if state=="photo" else 1.)
	yaw=wrapf(yaw-change.x*factor,-PI,PI)
	pitch=clampf(pitch-change.y*factor,-1.553,1.553)
	turn_free=2.1
	dirty=true
	update_camera()

func frame_lens():
	if state!="photo":return
	var size=get_viewport().get_visible_rect().size
	if size.x<1 or size.y<1:return
	var extra=maxf(1.,size.y*16./(size.x*9.))
	camera.fov=rad_to_deg(2.*atan(tan(deg_to_rad(lens*.5))*extra))

func shoot():
	if taking:return
	taking=true
	sound("shutter")
	# 单独在原场景渲染 4K，画面不含 HUD，也不改变玩家窗口分辨率。
	var view=SubViewport.new()
	view.size=Vector2i(3840,2160)
	view.world_3d=get_viewport().world_3d
	view.screen_space_aa=Viewport.SCREEN_SPACE_AA_FXAA
	view.render_target_update_mode=SubViewport.UPDATE_ONCE
	add_child(view)
	var eye=Camera3D.new()
	view.add_child(eye)
	eye.global_transform=camera.global_transform
	eye.fov=lens if state=="photo" else camera.fov
	eye.near=camera.near
	eye.far=camera.far
	eye.current=true
	notify("正在冲印 4K 照片…")
	await RenderingServer.frame_post_draw
	var image=view.get_texture().get_image()
	view.queue_free()
	var label=SPOTS[nearest()][0] if here().distance_to(SPOTS[nearest()][1])<65 else "校园"
	shoot_file=journal.capture(image,label,LightRig.HOURS[rig.hour])
	taking=false
	flash=1.
	quiet=false
	if shoot_file.is_empty():notify("照片保存失败，请检查本地目录和磁盘空间。",5)
	else:notify("已保存  %d × %d    ·    L 打开相册"%[image.get_width(),image.get_height()])

func back():
	match state:
		"title":exit_walk()
		"help":page(return_page)
		"walk":
			if quiet:quiet=false
			else:page("pause")
		"viewer":page("album")
		_:page("walk")

func act(id:String):
	if taking:return
	if id not in ["stamp","snap","go","route","exit","start","reset"]:sound("click")
	if id.begins_with("pin"):
		choose(id.trim_prefix("pin").to_int())
	elif id.begins_with("visit"):
		map_page(id.trim_prefix("visit").to_int())
	elif id.begins_with("pic"):
		hud.view_photo(id.trim_prefix("pic").to_int())
	else:
		match id:
			"start":start_walk()
			"back":back()
			"help":
				return_page=state
				page("help")
			"exit":exit_walk()
			"walk":page("walk")
			"pause":page("pause")
			"map":map_page()
			"book":page("book")
			"album":page("album")
			"photo":page("photo")
			"folder":
				if OS.shell_open(journal.folder)!=OK:notify(journal.folder,6)
			"prev","next":hud.flip(-1 if id=="prev" else 1)
			"zoom_in","zoom_out":hud.zoom_map(1.32 if id=="zoom_in" else .76,hud.map_center())
			"fit":hud.frame_map()
			"me":hud.center_on(here())
			"locate":hud.center_on(picked)
			"go":follow(true)
			"route":follow(false)
			"cancel":
				cancel_route()
				page("walk")
				notify("导航已结束")
			"teleport":warp(picked,selected)
			"reset":warp(Paths.SPAWN)
			"stamp":stamp()
			"snap":shoot()
			"drone":fly()
			"hour":time_change()
			"quality":
				prefs.quality=(prefs.quality+1)%3
				rig.detail(prefs.quality)
			"sway":prefs.sway=not prefs.sway
			"fs":fullscreen(not prefs.fullscreen)
			"sens_more","sens_less":prefs.sensitivity=clampf(prefs.sensitivity+(.15 if id=="sens_more" else -.15),.25,2.5)
			"louder","softer":volume(.1 if id=="louder" else -.1)
			"save":
				if save_walk():notify("已保存当前位置和印章")
	if id in ["quality","sway","fs","sens_more","sens_less","louder","softer","hour"]:
		dirty=true
		if started:save_walk()

func _input(e):
	if not hud or taking or closing:return
	var live=state in ["walk","photo"]
	if e is InputEventMouseMotion:
		if live:look(e.screen_relative)
		else:hud.pointer_move(e.position)
	elif e is InputEventMouseButton:
		if not live:
			hud.pointer_click(e)
		elif e.pressed:
			match e.button_index:
				MOUSE_BUTTON_RIGHT:act("photo" if state=="walk" else "walk")
				MOUSE_BUTTON_LEFT:
					if state=="photo":shoot()
					elif in_range()>=0:stamp()
				MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN:
					if state=="photo":
						lens=clampf(lens+(-4. if e.button_index==MOUSE_BUTTON_WHEEL_UP else 4.),18.,92.)
						frame_lens()
	if not e is InputEventKey or not e.pressed or e.echo:return
	var k=e.physical_keycode if e.physical_keycode else e.keycode
	if k==KEY_ESCAPE:back()
	elif k==KEY_F11:act("fs")
	elif k==KEY_F1:
		if state=="help":back()
		else:act("help")
	elif not live and hud.menu_key(k,e.shift_pressed):return
	elif state=="title":
		if k in [KEY_ENTER,KEY_KP_ENTER,KEY_SPACE]:start_walk()
	elif state=="help":back()
	elif k==KEY_M:
		if state=="map":page("walk")
		else:act("map")
	elif k==KEY_B:act("walk" if state=="book" else "book")
	elif k==KEY_L:act("walk" if state in ["album","viewer"] else "album")
	elif k==KEY_P:act("walk" if state=="photo" else "photo")
	elif state=="map":
		match k:
			KEY_ENTER,KEY_KP_ENTER:act("go")
			KEY_N:act("route")
			KEY_V:act("teleport")
			KEY_HOME:act("fit")
			KEY_LEFT,KEY_RIGHT,KEY_DOWN,KEY_UP:
				var id=posmod(selected+(-1 if k in [KEY_LEFT,KEY_UP] else 1),SPOTS.size())
				choose(id)
				hud.ensure_pin()
	elif state in ["album","viewer"] and k in [KEY_LEFT,KEY_RIGHT]:
		hud.flip(1 if k==KEY_RIGHT else -1)
	elif state=="pause" and k in [KEY_SPACE,KEY_ENTER]:page("walk")
	elif live:
		match k:
			KEY_E:
				if state=="walk":stamp()
			KEY_SPACE:
				if state=="photo" and not drone:shoot()
				elif not drone and jump==0. and jump_speed==0.:jump_speed=3.18
			KEY_ENTER,KEY_KP_ENTER,KEY_F12:shoot()
			KEY_F:fly()
			KEY_T:act("hour")
			KEY_H:quiet=not quiet
			KEY_R:
				if drone:fly()
				else:
					var safe=paths.snap(point,12)
					warp(safe if safe.is_finite() else Paths.SPAWN)
					notify("已回到附近可走的位置")
			KEY_G:
				if state=="photo":grid=not grid
				elif route.is_empty():map_page()
				elif not drone:
					if guided:
						guided=false
						notify("已暂停跟随")
					else:
						choose(target,pin)
						follow(true)
			KEY_X:
				if not route.is_empty():act("cancel")
