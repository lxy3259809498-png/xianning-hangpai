extends Node
# 只在隔离的临时用户目录下执行。模拟按键与鼠标输入，正式移动、寻路、存档逻辑保持不变。
var app
var output=OS.get_environment("WALK_QA").replace("\\","/")
var mode=OS.get_cmdline_user_args()[-1]
var failures=0
var last_point
var furthest=0.0
var crossed=false
var track
var count=0
var report
var begin=0
var first_tick=0
var intervals=[]
var last_frame=0
var recording=false
var milestones=[20,35,90,185,285,385,455,490]
var index=0
var movie=OS.get_environment("WALK_RECORD")=="1"
var frame_no=0

@onready var root=get_tree().root
@onready var physics_frame=get_tree().physics_frame
@onready var process_frame=get_tree().process_frame

func _ready():run.call_deferred()

func note(s):
	print(s)
	report.store_line(str(s))
	report.flush()

func verify(cond,what):
	note(("PASS " if cond else "FAIL ")+str(what))
	if not cond:
		failures+=1
		get_tree().quit(1)
		assert(cond,what)
	return cond

func frames(n):
	for j in n:await physics_frame

func key(k,pressed=true):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=pressed
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func tap(k):
	key(k)
	key(k,false)

func mouse(delta):
	var e=InputEventMouseMotion.new()
	e.relative=delta
	e.screen_relative=delta
	root.push_input(e,true)

func press(p,btn,down):
	var e=InputEventMouseButton.new()
	e.position=p
	e.button_index=btn
	e.pressed=down
	root.push_input(e,true)

func click(p,btn=MOUSE_BUTTON_LEFT):
	press(p,btn,true)
	press(p,btn,false)

func button(id):
	for j in 2:await process_frame
	if not verify(app.hud.buttons.has(id),"button "+id):return
	click(app.hud.buttons[id].get_center())
	await process_frame

func shot(label):
	for j in 3:await process_frame
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	verify(image.save_png(output.path_join(label+".png"))==OK,"frame "+label)

func observe():
	if not recording:return
	count+=1
	var v=app.point
	var step=v.distance_to(last_point)
	furthest=maxf(furthest,step)
	if not app.paths.sample(v) or step>.15 or app.drone:
		verify(false,"bad walk sample %s step %.4f m"%[v,step])
	if v.x>=-315.1 and last_point.x< -315.1:
		crossed=v.y>338 and v.y<339.9
		note("Gate passage "+str(v))
	if count%6==0 or count==1:
		track.store_line("%d,%.4f,%.4f,%.4f,%.5f,%.4f,%d"%[count,v.x,v.y,app.height,step,app.journal.meters,app.route.size()])
		if count%120==0:track.flush()
	last_point=v

func measure():
	if not recording:return
	var t=Time.get_ticks_usec()
	if last_frame:intervals.append((t-last_frame)*.001)
	last_frame=t

func sample_video():
	await RenderingServer.frame_post_draw
	var im=root.get_texture().get_image()
	var path=output.path_join("frames/%05d.jpg"%frame_no)
	if im.save_jpg(path,.94)!=OK:verify(false,"recording frame")
	frame_no+=1

func travel():
	if not verify(app.journal.seq==0 and app.journal.stamps.is_empty(),"fresh test profile"):return
	await shot("01_title")
	await button("start")
	await frames(4)
	if not verify(app.state=="walk" and app.point==app.Paths.SPAWN and app.camera.current,"WASD spawn outside gate"):return
	await shot("02_gate")
	tap(KEY_E)
	verify(app.journal.stamps.is_empty(),"no remote stamp")
	var angle=app.yaw
	mouse(Vector2(76,5))
	verify(app.yaw<angle-.10,"mouse look")
	mouse(Vector2(-76,-5))
	track=FileAccess.open(output.path_join("walk.csv"),FileAccess.WRITE)
	track.store_line("tick,x,z,elevation,step_m,distance_m,waypoints_left")
	last_point=app.point
	physics_frame.connect(observe)
	process_frame.connect(measure)
	recording=true
	key(KEY_W)
	await frames(98)
	key(KEY_W,false)
	if not verify(app.journal.meters>4.8 and app.journal.meters<6.3,"walk W %.3f m"%app.journal.meters):return
	tap(KEY_SPACE)
	await frames(12)
	verify(app.jump>.2,"jump leaves ground")
	await frames(26)
	verify(app.jump==0 and app.in_range()==0,"land at school gate")
	tap(KEY_E)
	tap(KEY_E)
	if not verify(app.journal.stamps.size()==1 and app.journal.stamps.has("贺胜路正门"),"gate stamp once only"):return
	await frames(18)
	await shot("03_gate_stamp")
	tap(KEY_M)
	await shot("04_before")
	if not verify(app.state=="map","open M map"):return
	var ui=app.hud
	note("Pin 06 at "+str(ui.project(app.SPOTS[6][1]))+" rect "+str(ui.buttons.get("pin6")))
	click(ui.project(app.SPOTS[6][1]))
	await process_frame
	note("Selected "+str(app.selected)+" pointer "+str(ui.pointer))
	verify(app.selected==6,"click teaching building pin")
	click(ui.project(app.SPOTS[14][1]))
	await process_frame
	verify(app.selected==14 and app.preview.size()>10,"click student canteen and obtain walkable path")
	await shot("04_map")
	await button("route")
	verify(app.target==14 and not app.guided and app.state=="walk","route only")
	tap(KEY_G)
	if not verify(app.guided and app.target==14,"G auto walk"):return
	if movie:DirAccess.make_dir_recursive_absolute(output.path_join("frames"))
	begin=Time.get_ticks_msec()
	first_tick=count
	last_frame=0
	intervals.clear()
	while app.guided and count-first_tick<7600:
		if movie and (count-first_tick)%4==0:sample_video()
		if index<milestones.size() and app.journal.meters>milestones[index]:
			note("WALK %.2f m  %s  %.2f s"%[app.journal.meters,app.point,(Time.get_ticks_msec()-begin)*.001])
			await shot("05_%02d"%index)
			index+=1
		await physics_frame
	recording=false
	track.close()
	if movie:note("Recorded "+str(frame_no)+" gameplay frames")
	intervals.sort()
	note("ARRIVAL game ticks %d, elapsed %.2f s, walked %.3f m, max physics step %.4f m, median frame %.2f ms, p95 %.2f ms"%[count-first_tick,(Time.get_ticks_msec()-begin)*.001,app.journal.meters,furthest,intervals[intervals.size()/2],intervals[int(intervals.size()*.95)]])
	if not verify(crossed and app.in_range()==14 and app.journal.meters>500. and app.journal.meters<540. and furthest<=.15 and app.point.distance_to(app.SPOTS[14][1])<.1,"from gate to canteen continuously, no teleport"):return
	if not verify(app.journal.stamps.size()==1,"no auto-stamp at destination"):return
	await shot("06_arrival")
	tap(KEY_E)
	await frames(20)
	verify(app.journal.stamps.has("学生食堂") and app.journal.stamps.size()==2,"canteen stamp")
	await shot("07_canteen_stamp")
	tap(KEY_B)
	await shot("08_book")
	tap(KEY_ESCAPE)
	tap(KEY_P)
	await shot("09_camera")
	click(Vector2(730,386))
	while app.taking:await process_frame
	if not verify(not app.shoot_file.is_empty(),"shutter saves PNG"):return
	tap(KEY_L)
	await shot("10_album")
	await button("pic0")
	if not verify(app.state=="viewer" and app.hud.photo!=null and app.hud.photo.get_size()==Vector2(3840,2160),"reopen 4K photo in viewer"):return
	await shot("11_photo")
	tap(KEY_ESCAPE)
	tap(KEY_L)
	if not verify(app.state=="walk","return to walk"):return
	tap(KEY_T)
	tap(KEY_ESCAPE)
	await button("save")
	if not verify(app.journal.seq>=3,"autosave and menu save"):return
	await shot("12_saved")
	note("POSE "+str(app.journal.pose)+" · "+app.shoot_file+" · slot "+str(app.journal.seq))
	finish()

func resume_game():
	if not verify(app.journal.seq>=3 and app.journal.stamps.has("贺胜路正门") and app.journal.stamps.has("学生食堂"),"two stamps loaded from disk"):return
	if not verify(app.journal.recovered==(mode=="recover"),"backup recovery status"):return
	if not verify(app.point.distance_to(app.SPOTS[14][1])<.1 and app.journal.meters>500. and app.journal.meters<540.,"position and walked distance restored"):return
	if not verify(app.prefs.hour==1 and app.rig.hour==1,"evening light restored"):return
	tap(KEY_ENTER)
	await frames(7)
	verify(app.in_range()==14 and app.state=="walk","resumed first person at canteen")
	await shot("13_"+mode)
	tap(KEY_L)
	await button("pic0")
	if not verify(app.hud.photo and app.hud.photo.get_size()==Vector2(3840,2160),"4K photo remains after restart"):return
	tap(KEY_L)
	tap(KEY_E)
	verify(app.journal.stamps.size()==2,"repeat check-in does not duplicate")
	finish()

func approach(from:Vector2,direction:Vector2,ticks:int):
	app.warp(from)
	app.yaw=atan2(-direction.x,-direction.y)
	app.pitch=0.
	app.update_camera()
	key(KEY_W)
	key(KEY_SHIFT)
	await frames(ticks)
	note("Sprint from %s to %s, W=%s, Shift=%s, screen=%s"%[from,app.point,app.key(KEY_W),app.key(KEY_SHIFT),app.state])
	key(KEY_SHIFT,false)
	key(KEY_W,false)
	await frames(4)
	return from.distance_to(app.point)

func checks():
	tap(KEY_ENTER)
	await frames(6)
	await shot("gate")
	var wall=await approach(Vector2(-325.,331.5),Vector2.RIGHT,100)
	verify(wall>2.5 and wall<3.2,"gate pier stops sprint at %.2f m"%wall)
	var rail=await approach(Vector2(-321.,341.),Vector2.RIGHT,98)
	verify(rail>5.5 and rail<=6.2,"gate arm blocks sprint at %.2f m"%rail)
	var water=await approach(Vector2(-259.,373.),Vector2.DOWN,115)
	verify(water>7.0 and water<7.9,"lake edge blocks sprint at %.2f m"%water)
	var frame=await approach(Vector2(69.5,120.92),Vector2.RIGHT,163)
	verify(frame>11.8 and frame<12.7,"door frame stops sprint at %.2f m"%frame)
	var hall=await approach(Vector2(69.5,119.84),Vector2.RIGHT,157)
	verify(hall>18. and app.height>9.04 and app.height<9.25,"climb four steps and pass open door, inside canteen at "+str(app.point))
	await shot("foyer")
	var front=await approach(Vector2(106.7,78.),Vector2.DOWN,105)
	verify(front>11. and app.height>9.,"open side door enters dining hall")
	var shops=await approach(Vector2(126.,76.),Vector2.DOWN,139)
	verify(shops>9.8 and shops<10.9,"closed shopfront blocks %.2f m"%shops)
	var steps=await approach(Vector2(-176.,191.),Vector2.UP,318)
	verify(steps>38. and app.height>10.5,"climbed both teaching terraces at height %.2f"%app.height)
	await shot("stairs")
	var edge=await approach(Vector2(-84.5,598.5),Vector2.DOWN,232)
	verify(edge<21.0 and app.paths.sample(app.point)!=0,"cannot leave campus bounds")
	app.warp(app.Paths.SPAWN)
	var start=app.point
	key(KEY_A)
	await frames(28)
	key(KEY_A,false)
	verify(app.point.distance_to(start)>1.2,"strafe A")
	key(KEY_D)
	await frames(28)
	key(KEY_D,false)
	verify(app.point.distance_to(start)<.6,"strafe D")
	key(KEY_S)
	await frames(16)
	key(KEY_S,false)
	verify((app.point-start).dot(app.facing())<-.6,"backward S")
	tap(KEY_ESCAPE)
	var paused=app.point
	key(KEY_W)
	await frames(12)
	key(KEY_W,false)
	verify(app.state=="pause" and paused==app.point,"pause stops motion")
	await button("quality")
	verify(app.rig.quality==2,"MSAA detail")
	await button("sway")
	await button("sens_more")
	await button("softer")
	verify(app.prefs.sensitivity>1.1 and app.prefs.volume<.5 and app.prefs.sway==false,"controls saved")
	await button("quality")
	await button("quality")
	verify(app.rig.quality==1,"balanced quality")
	await button("walk")
	tap(KEY_M)
	await button("zoom_in")
	var ui=app.hud
	verify(ui.zoom>ui.fit_zoom(),"map zoom button")
	var at=ui.center
	var pos=ui.map_center()
	press(pos,MOUSE_BUTTON_LEFT,true)
	var move=InputEventMouseMotion.new()
	move.position=pos+Vector2(80,30)
	root.push_input(move,true)
	press(move.position,MOUSE_BUTTON_LEFT,false)
	verify(ui.center.distance_to(at)>20.,"pan map")
	await button("fit")
	await process_frame
	verify(ui.buttons.keys().filter(func(id):return id.begins_with("place")).size()==app.SPOTS.size(),"all labels on full map")
	click(ui.project(Vector2(-98,342)))
	await process_frame
	verify(app.selected==-1 and app.picked.distance_to(Vector2(-98,342))<2. and app.preview.size()>0,"custom map position on path")
	var pick=app.picked
	await button("teleport")
	verify(app.point==pick and app.paths.sample(app.point)!=0 and app.state=="walk","custom position travel")
	tap(KEY_M)
	await frames(3)
	var last=app.picked
	click(ui.project(Vector2(-266,422)))
	verify(app.picked==last,"lake middle rejected")
	tap(KEY_M)
	tap(KEY_B)
	await button("visit14")
	verify(app.state=="map" and app.selected==14,"book to map")
	tap(KEY_ENTER)
	await frames(12)
	var at2=app.point
	verify(app.guided,"map enter starts auto-walk")
	key(KEY_D)
	await frames(10)
	key(KEY_D,false)
	verify(not app.guided and app.point.distance_to(at2)>.25,"manual override of auto-walk")
	tap(KEY_X)
	verify(app.route.is_empty() and app.target==-2,"cancel route")
	tap(KEY_R)
	verify(app.paths.sample(app.point)>0 and app.state=="walk","safe position")
	app.warp(app.SPOTS[15][1],15)
	var ground=app.point
	var previous=app.journal.stamps.size()
	tap(KEY_F)
	tap(KEY_E)
	verify(app.drone and app.journal.stamps.size()==previous,"no stamp from air")
	await shot("air")
	key(KEY_SPACE)
	await frames(32)
	key(KEY_SPACE,false)
	verify(app.aerial.y>105.,"fly up")
	tap(KEY_F)
	verify(not app.drone and app.point==ground,"return to previous ground point")
	tap(KEY_H)
	verify(app.quiet,"HUD hidden")
	tap(KEY_T)
	await shot("stores")
	tap(KEY_T)
	await shot("night")
	tap(KEY_T)
	tap(KEY_H)
	tap(KEY_P)
	click(Vector2(800,450),MOUSE_BUTTON_WHEEL_UP)
	verify(app.lens<60,"photo zoom")
	await shot("zoom")
	tap(KEY_G)
	verify(not app.grid,"grid toggle")
	tap(KEY_P)
	verify(app.camera.fov==68. and app.state=="walk","reset lens")
	tap(KEY_F12)
	while app.taking:await process_frame
	verify(app.journal.files.size()==1 and FileAccess.file_exists(app.journal.PHOTOS+app.shoot_file),"F12 quick photo")
	tap(KEY_F1)
	await shot("guide")
	tap(KEY_ESCAPE)
	if not verify(app.state=="walk","close help"):return
	finish()

func revision():
	if not verify(app.journal.stamps.has("贺胜路正门") and app.journal.stamps.has("学生食堂") and app.journal.files.size()>0,"1.0 check-ins and album retained"):return
	tap(KEY_ENTER)
	await frames(6)
	var g=app.paths
	var z0=g.height(Vector2(-181.5,204))
	var z1=g.height(Vector2(-181.5,330))
	var crest=g.height(Vector2(-85,341))
	verify(z1>z0+3.9 and z1<z0+4.4,"uphill from teaching block %.2f to %.2f m"%[z0,z1])
	verify(crest>g.height(Vector2(-20,341))+2. and crest>z1+1.3,"library path crest %.2f m"%crest)
	var march=await approach(Vector2(-181.5,204),Vector2.DOWN,1110)
	verify(march>132 and march<133.1 and app.height>9.5,"slope walk stops at pedestal")
	await shot("bull_arrival")
	var to_crest=await approach(Vector2(-20,341),Vector2.LEFT,527)
	verify(to_crest>64 and app.height>11.,"reached library rise")
	await shot("gentle_grade")
	var descent=await approach(app.point,Vector2.LEFT,645)
	verify(descent>79. and app.height<9.75,"descended from crest")
	app.warp(app.SPOTS[24][1],24)
	await frames(32)
	tap(KEY_E)
	verify(app.journal.stamps.has("金牛广场"),"new bull stamp")
	await shot("gold_stamp")
	var stairs=await approach(Vector2(125.9,76.5),Vector2.UP,264)
	verify(stairs>32 and app.height>11.6,"cross from canteen and climb both terraces")
	var upper=await approach(Vector2(98.5,37.87),Vector2.RIGHT,197)
	verify(upper>24. and app.height>21.1,"up west flight to upper landing")
	var down=await approach(app.point,Vector2.RIGHT,191)
	verify(down>22. and app.height<11.9,"down east flight to forecourt")
	var passage=await approach(Vector2(182.5,-6.5),Vector2.LEFT,201)
	verify(passage>20.4 and passage<21.6,"east entry plaza and closed glass doors")
	tap(KEY_H)
	for i in [24,25,26,27,28,29]:
		app.warp(app.SPOTS[i][1],i)
		await frames(34)
		await shot("site"+str(i+1))
	tap(KEY_H)
	# 选择五栋后连续行走到早餐街、七栋和充电区。途经点均由正式导航计算。
	app.warp(app.SPOTS[26][1],26)
	for i in [27,29,28]:
		app.map_page(i)
		await shot("map"+str(i+1))
		tap(KEY_ENTER)
		key(KEY_SHIFT)
		var start=app.journal.meters
		var ticks=0
		while app.guided and ticks<2100:
			await physics_frame
			ticks+=1
		key(KEY_SHIFT,false)
		await frames(5)
		if not verify(ticks>80 and app.in_range()==i and app.journal.meters>start+38.,"walk to %s %.2f m, %d ticks"%[app.SPOTS[i][0],app.journal.meters-start,ticks]):return
		tap(KEY_E)
		await shot("stamp"+str(i+1))
	var lane=await approach(Vector2(128.51,-85.6),Vector2.UP,91)
	verify(lane>10.8 and app.height>16.25,"five dorm lower stairs")
	var store=await approach(Vector2(153.38,-84.5),Vector2.UP,116)
	verify(store>9.7 and store<10.5 and app.height>13.2,"convenience store entrance and shelf collision")
	await shot("store_aisle")
	var snack=await approach(Vector2(161.37,-86.3),Vector2.UP,84)
	verify(snack>4.43 and snack<5.36,"food stall counter collision")
	var charger=await approach(Vector2(153.50,-168),Vector2.DOWN,75)
	verify(charger>3.1 and charger<6.9,"charging rack collision")
	verify(app.journal.stamps.size()==6 and app.journal.files.size()>0,"new and imported records coexist")
	finish()

func tour():
	tap(KEY_ENTER)
	await frames(4)
	var ui=app.hud
	for i in app.SPOTS.size():
		tap(KEY_M)
		await process_frame
		await RenderingServer.frame_post_draw
		click(ui.project(app.SPOTS[i][1]))
		if not verify(app.selected==i,"map hit %02d %s"%[i+1,app.SPOTS[i][0]]):return
		if not verify(app.preview.size()>0,"connected from previous point"):return
		tap(KEY_V)
		await frames(3)
		if not verify(app.in_range()==i and app.point==app.SPOTS[i][1] and app.journal.stamps.size()==i,"safe arrival without auto stamp"):return
		tap(KEY_E)
		tap(KEY_E)
		if not verify(app.journal.stamps.size()==i+1,"stamp count "+str(i+1)):return
	tap(KEY_B)
	await shot("fullbook")
	verify(app.journal.stamps.size()==app.SPOTS.size() and app.state=="book","collectible set complete")
	finish()

func finish():
	note(("VERIFIED " if not failures else "FAILED ")+mode)
	report.close()
	app.exit_walk(failures)

func run():
	if output.is_empty() or not OS.get_user_data_dir().replace("\\","/").begins_with(output+"/") or "--walk-test" not in OS.get_cmdline_user_args():
		printerr("Refusing unisolated test")
		get_tree().quit(2)
		return
	if not mode in ["boot","travel","resume","checks","recover","tour","revision"]:
		get_tree().quit(2)
		return
	report=FileAccess.open(output.path_join(mode+".txt"),FileAccess.WRITE)
	note("Engine %s   %s   %s   %s"%[Engine.get_version_info().string,RenderingServer.get_video_adapter_name(),root.size,Time.get_datetime_string_from_system()])
	var t=Time.get_ticks_msec()
	app=get_parent()
	while not app.loaded and not app.load_error:await process_frame
	await frames(6)
	if not verify(app.loaded and app.state=="title" and app.get_child_count()>=7,"scene loaded %d ms, GPU and navigation ready"%(Time.get_ticks_msec()-t)):return
	if mode=="travel":await travel()
	elif mode in ["resume","recover"]:await resume_game()
	elif mode=="checks":await checks()
	elif mode=="tour":await tour()
	elif mode=="revision":await revision()
	else:finish()
