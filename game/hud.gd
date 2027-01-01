extends Control

const Places=preload("res://places.gd")
const SITES=Places.ALL
const Paths=preload("res://paths.gd")
const JADE=Color("14564b")
const DEEP=Color("0a302f")
const INK=Color("153936")
const SOFT=Color("607871")
const PAPER=Color("f8f5eb")
const LIGHT=Color("fffdf7")
const LINE=Color("d5ded2")
const MINT=Color("88dfb5")
const GOLD=Color("ffd27b")
const CORAL=Color("d55334")
const FROST=Color("092928dd")
const ALPHA=Color("fbfff52d")
const WHITE=Color("fffdf6")
const INKS=[Color("bd482d"),Color("236059"),Color("b16632"),Color("365f91"),Color("9e4565")]
const LOGO=preload("res://walk.svg")
const ATLAS=preload("res://assets/atlas.png")
const WELCOME=preload("res://assets/welcome.png")
var regular=SystemFont.new()
var bold=SystemFont.new()
var brush=SystemFont.new()
var latin=SystemFont.new()
var shade=GradientTexture2D.new()
var game
var w:float
var h:float
var now:float
var buttons={}
var pointer=Vector2(-200,-200)
var active=""
var keyboard=false
var dragging=false
var drag_start=Vector2.ZERO
var before=Vector2.ZERO
var moving=false
var zoom=1.
var center=Vector2.ZERO
var map_box=Rect2()
var index=0
var photo_page=0
var photo
var views={}
var boxes={}
var last_state=""

func _ready():
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	regular.font_names=PackedStringArray(["Microsoft YaHei UI","Microsoft YaHei","Noto Sans CJK SC"])
	bold.font_names=regular.font_names
	bold.font_weight=700
	brush.font_names=PackedStringArray(["KaiTi","STKaiti","SimSun","Microsoft YaHei"])
	latin.font_names=PackedStringArray(["Segoe UI","Arial"])
	latin.font_weight=650
	shade.width=512
	shade.height=2
	shade.gradient=Gradient.new()
	shade.gradient.offsets=PackedFloat32Array([0,.20,.55,1])
	shade.gradient.colors=PackedColorArray([Color("042323f9"),Color("072b2be1"),Color("102f2e60"),Color("102f2e10")])

func page_changed():
	dragging=false
	moving=false
	if not game.testing:Input.set_default_cursor_shape(Input.CURSOR_ARROW)
	active=""
	keyboard=false
	buttons.clear()
	pointer=get_local_mouse_position()
	if game.state!="viewer":photo=null
	if game.state=="album" and last_state!="viewer":photo_page=0
	last_state=game.state

func box(r:Rect2,c:Color,radius=0,border=Color.TRANSPARENT,width=1):
	if radius==0 and not border.a:
		draw_rect(r,c)
		return
	var id=[c,radius,border,width]
	if not boxes.has(id):
		var style=StyleBoxFlat.new()
		style.bg_color=c
		style.set_corner_radius_all(radius)
		if border.a>0:
			style.border_color=border
			style.set_border_width_all(width)
		boxes[id]=style
	draw_style_box(boxes[id],r)

func txt(s,x,y,px,col=INK,font=null,align=0):
	var f=regular if not font else font
	s=str(s)
	var shift=f.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x*align*.5 if align else 0.
	var baseline=y+(f.get_ascent(px)-f.get_descent(px))*.5
	draw_string(f,Vector2(roundf(x-shift),roundf(baseline)),s,HORIZONTAL_ALIGNMENT_LEFT,-1,px,col)

func paragraph(s,x,y,width,px,col,spacing=1.58):
	var line=""
	for ch in s:
		if ch=="\n" or regular.get_string_size(line+ch,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x>width:
			txt(line,x,y,px,col)
			line=""
			y+=px*spacing
		if ch!="\n":line+=ch
	if line:txt(line,x,y,px,col)
	return y

func line_at(x1,y1,x2,y2,c=LINE,thickness=1.):
	draw_line(Vector2(x1,y1),Vector2(x2,y2),c,thickness,true)

func dot(p,r,c):
	draw_circle(p,r,c,true,-1.,true)

func ring(p,r,c,t=1.6):
	draw_arc(p,r,0,TAU,64,c,t,true)

func cover(tex,r):
	if not tex:return
	var sz=tex.get_size()
	var scale_by=maxf(r.size.x/sz.x,r.size.y/sz.y)
	var area=r.size/scale_by
	draw_texture_rect_region(tex,r,Rect2((sz-area)*.5,area))

func hit(id,r):
	buttons[id]=r
	return active==id if keyboard else r.has_point(pointer)

func button(id,s,x,y,width,height=53,style=0,px=20):
	var r=Rect2(x,y,width,height)
	var hot=hit(id,r)
	var fill=[JADE,LIGHT,Color("0f3935be"),GOLD,Color.TRANSPARENT,Color("e5eee4"),CORAL][style]
	var fore=[WHITE,INK,WHITE,DEEP,JADE,JADE,WHITE][style]
	var border=[Color.TRANSPARENT,LINE,Color("fefff770"),Color.TRANSPARENT,Color.TRANSPARENT,Color.TRANSPARENT,Color.TRANSPARENT][style]
	if hot:
		fill=[Color("207663"),Color("edf4e9"),Color("27645a"),Color("ffe2a6"),Color("e3ecdf"),Color("d0e7d7"),Color("bd4228")][style]
		if keyboard:border=CORAL if style in [1,4,5] else WHITE
	box(r,fill,12,border,2 if keyboard and hot else 1)
	txt(s,x+width*.5,y+height*.5,px,fore,bold,1)
	return hot

func pill(s,x,y,fill=FROST,fore=WHITE,px=18):
	var length=ceilf(regular.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x)+38
	box(Rect2(x-length*.5,y-21,length,42),fill,22)
	txt(s,x,y,px,fore,null,1)

func brand(x,y,night=false):
	var c=WHITE if night else INK
	draw_texture_rect(LOGO,Rect2(x,y,57,57),false)
	txt("湖北商贸学院  ·  咸宁校区",x+72,y+16,23,c,bold)
	txt("H U B E I    B U S I N E S S    C O L L E G E",x+74,y+45,13,Color(c,.76),latin)

func title():
	cover(WELCOME,Rect2(0,0,w,h))
	draw_texture_rect(shade,Rect2(0,0,w,h),false)
	box(Rect2(0,0,w,h),Color("072f2910"))
	brand(68,52,true)
	button("help","操作说明    F1",w-348,55,172,48,2,18)
	button("exit","退出",w-155,55,90,48,2,18)
	var x=88.
	var y=h*.45
	line_at(x+6,y-122,x+69,y-122,GOLD,3)
	txt("X I A N N I N G     /     C A M P U S   W A L K",x+86,y-123,17,GOLD,latin)
	var hero="咸宁散步"
	for i in hero.length():
		txt(hero[i],x-8+i*133,y-8+(4 if i%2 else -5),143,WHITE,brush)
	box(Rect2(x+544,y-48,43,86),CORAL,6)
	txt("校",x+565,y-28,31,WHITE,brush,1)
	txt("园",x+565,y+10,31,WHITE,brush,1)
	txt("沿着树影去上课，绕过球场吃顿饭。",x+7,y+101,27,Color("ecf3e9"))
	txt(str(SITES.size())+" 枚风景印章     /     3 种天光     /     一本随身相册",x+8,y+151,19,Color("b8d3c9"))
	if game.loaded:
		var name="继续散步" if game.journal.seq else "开始散步"
		button("start",name+"       →",x+6,y+224,290,76,3,28)
		txt("按 Enter 进入",x+329,y+262,19,WHITE)
		if game.journal.seq:
			txt("已收集   %02d / %d      ·      已走  %.2f km"%[game.journal.stamps.size(),SITES.size(),game.journal.meters/1000.],x+6,y+346,18,WHITE)
	elif game.load_error:
		txt(game.load_error,x+6,y+258,22,GOLD,bold)
	else:
		var bar=Rect2(x+6,y+277,430,7)
		box(bar,ALPHA,3)
		box(Rect2(bar.position,Vector2(430*maxf(.03,game.progress),7)),MINT,3)
		txt("正在载入校园",x+6,y+242,22,WHITE,bold)
		txt("%02d %%"%int(game.progress*100),x+436,y+242,21,GOLD,latin,2)
	txt("咸宁散步     /     离线版   1.0",70,h-47,17,Color("d3e3d8"))
	pill("卧龙山  ·  校园全景",w-167,h-52,Color("052f2ab5"),WHITE,17)

func _draw():
	if not game:return
	w=size.x
	h=size.y
	now=Time.get_ticks_msec()*.001
	buttons.clear()
	if game.state in ["title","help"] and not game.started:title()
	match game.state:
		"walk":
			if not game.quiet:play_view()
		"photo":
			photo_hud()
		"pause":pause_screen()
		"save_error":
			box(Rect2(0,0,w,h),FROST)
			box(Rect2(w*.5-340,h*.5-152,680,304),PAPER,22)
			txt("未能写入本地存档",w*.5,h*.5-89,29,INK,bold,1)
			txt("请检查磁盘空间。继续退出将失去本次未保存的进度。",w*.5,h*.5-22,20,SOFT,null,1)
			button("walk","返回漫游",w*.5-265,h*.5+42,250,62,0,21)
			button("exit","仍然退出",w*.5+15,h*.5+42,250,62,1,21)
		"help":
			buttons.clear()
			help_screen()
		"map":map_screen()
		"book":book_screen()
		"album":album_screen()
		"viewer":viewer_screen()
	if game.flash>0:draw_rect(Rect2(0,0,w,h),Color(1.,.99,.92,game.flash*.73))
	if game.seal_time>0 and game.state=="walk" and not game.quiet:sealing()
	if game.message_until>now and not game.quiet:
		pill(game.message,w*.5,108 if game.state in ["walk","photo"] else h-46,FROST,WHITE,19)

func header(title_text,subtitle,back_text="返回漫游  Esc"):
	box(Rect2(0,0,w,h),PAPER)
	draw_texture_rect(LOGO,Rect2(43,29,54,54),false)
	txt(title_text,114,54,32,INK,bold)
	txt(subtitle,296,57,15,SOFT,latin)
	for i in 3:
		var id=["map","book","album"][i]
		button(id,["地图  M","集章册  B","相册  L"][i],w-718+i*153,29,140,52,0 if game.state==id else 4,19)
	button("walk",back_text,w-227,29,184,52,1,18)
	line_at(43,105,w-43,105)

func map_center():
	return map_box.get_center()

func fit_zoom():
	return minf((map_box.size.x-45)/1200.,(map_box.size.y-36)/930.)

func frame_map():
	map_box=Rect2(42,128,size.x-542,size.y-207)
	zoom=fit_zoom()
	center=Vector2(194,161)

func zoom_map(factor,p):
	var old=zoom
	zoom=clampf(zoom*factor,fit_zoom(),12.)
	center+=(p-map_center())*(1./old-1./zoom)
	clamp_map()

func clamp_map():
	center=center.clamp(Paths.ORIGIN,Paths.ORIGIN+Vector2(Paths.SIZE))

func center_on(at):
	center=at
	zoom=maxf(zoom,2.8)
	clamp_map()

func ensure_pin():
	if not map_box.grow(-48).has_point(project(game.picked)):center=game.picked

func project(p):
	return (p-center)*zoom+map_center()

func north(p):
	dot(p,22,Color("fffdf3df"))
	draw_colored_polygon(PackedVector2Array([p+Vector2(0,-15),p+Vector2(7,10),p+Vector2(0,5),p+Vector2(-7,10)]),JADE)
	line_at(p.x,p.y-13,p.x,p.y+4,CORAL,2.)

func marker(p,d):
	dot(p,15,Color("fffef6bd"))
	var arrow=PackedVector2Array()
	for v in [Vector2(0,-16),Vector2(10,12),Vector2(0,8),Vector2(-10,12)]:
		arrow.append(p+v.rotated(d.angle()+PI*.5))
	draw_colored_polygon(arrow,Color("12578b"))
	arrow.append(arrow[0])
	draw_polyline(arrow,WHITE,2.,true)

func cartography(frame:Rect2,at:Vector2,k:float,path,mini=false):
	var top_left=frame.get_center()-(at-Paths.ORIGIN)*k
	var atlas_rect=Rect2(top_left,Vector2(Paths.SIZE)*k)
	var visible_rect=frame.intersection(atlas_rect)
	box(frame,Color("dfebdb"))
	if not mini:
		for i in range(1,int(frame.size.x/44.)+1):
			line_at(frame.position.x+i*44,frame.position.y,frame.position.x+i*44,frame.end.y,Color("3f6a5713"))
		for i in range(1,int(frame.size.y/44.)+1):
			line_at(frame.position.x,frame.position.y+i*44,frame.end.x,frame.position.y+i*44,Color("3f6a5713"))
	if visible_rect.has_area():
		draw_texture_rect_region(ATLAS,visible_rect,Rect2((visible_rect.position-top_left)*2./k,visible_rect.size*2./k))
	if path.size()>0:
		var vertices=PackedVector2Array([top_left+(game.point-Paths.ORIGIN)*k])
		for p in path:vertices.append(top_left+(p-Paths.ORIGIN)*k)
		var bounds=PackedVector2Array([frame.position,Vector2(frame.end.x,frame.position.y),frame.end,Vector2(frame.position.x,frame.end.y)])
		for clipped in Geometry2D.intersect_polyline_with_polygon(vertices,bounds):
			if clipped.size()<2:continue
			draw_polyline(clipped,WHITE,8.,true)
			draw_polyline(clipped,CORAL,4.3,true)
		if mini:
			var end=vertices[vertices.size()-1]
			if frame.grow(-9).has_point(end):
				dot(end,9,WHITE)
				dot(end,6,CORAL)
	if mini:
		for site in SITES:
			var q=top_left+(site[1]-Paths.ORIGIN)*k
			if not frame.grow(-8).has_point(q):continue
			dot(q,6,WHITE)
			dot(q,4,JADE if game.journal.stamps.has(site[0]) else CORAL)
	var player=top_left+(game.here()-Paths.ORIGIN)*k
	if mini and frame.grow(-10).has_point(player):marker(player,game.facing())
	draw_rect(frame,Color("143d342e"),false,1.5)

func pin_labels():
	var frame=map_box.grow(-8)
	var avoid=[Rect2(map_box.position,Vector2(100,88)),Rect2(map_box.end-Vector2(162,255),Vector2(162,255))]
	var candidates=[]
	var here=project(game.here())
	var at_pin=false
	for i in SITES.size():
		var p=project(SITES[i][1])
		if not frame.grow(-8).has_point(p):continue
		avoid.append(Rect2(p-Vector2(17,17),Vector2(34,34)))
		candidates.push_front(i)
	if game.selected in candidates:
		candidates.erase(game.selected)
		candidates.push_front(game.selected)
	for i in candidates:
		var site=SITES[i]
		var p=project(site[1])
		var chosen=i==game.selected
		var visited=game.journal.stamps.has(site[0])
		var hot=hit("pin"+str(i),Rect2(p-Vector2(16,16),Vector2(32,32)))
		var shade_color=CORAL if chosen else JADE if visited else DEEP
		var radius=16 if chosen or hot else 13
		if here.distance_to(p)<12.:
			# 站在图钉上时把方向箭头移到外沿，保留站号。
			at_pin=true
			var d=game.facing()
			var v=p+d*16.
			ring(p,17.,Color("12578b"),3.)
			draw_colored_polygon(PackedVector2Array([v+d*10.,v+d.orthogonal()*6.,v-d.orthogonal()*6.]),Color("12578b"))
		if chosen:ring(p,21+sin(now*3.)*2,CORAL,2.25)
		dot(p,radius+2,WHITE)
		dot(p,radius,shade_color if chosen or visited or hot else Color("fffdf8"))
		ring(p,radius,shade_color,1.8)
		txt("%02d"%(i+1),p.x,p.y,15,WHITE if chosen or visited or hot else INK,latin,1)
		var width=site[0].length()*16+12
		# 先放在路口上下，给东西向林荫道留出可点击的路面。
		var offsets=[Vector2(-width*.5,-40),Vector2(-width*.5,18),Vector2(20,-42),Vector2(-width-20,-42),Vector2(20,20),Vector2(-width-20,20)]
		for y in [-11,0,-22]:
			offsets.append_array([Vector2(18,y),Vector2(-width-18,y)])
		if chosen or hot:
			for extra in [32,65,95]:
				offsets.append_array([Vector2(24+extra,-14),Vector2(-width-24-extra,-14),Vector2(24+extra,1),Vector2(-width-24-extra,1)])
		for delta in offsets:
			var tag=Rect2(p+delta,Vector2(width,22))
			if not frame.encloses(tag):continue
			var ok=true
			for r in avoid:
				if tag.intersects(r):
					ok=false
					break
			if not ok:continue
			avoid.append(tag.grow(1))
			if absf(delta.x)>width+24 or delta.x>30:
				var turn=1 if delta.x>0 else -1
				line_at(p.x+turn*18,p.y,tag.get_center().x,tag.get_center().y,shade_color,1.75)
			box(tag,shade_color if chosen or hot else Color("fffef2ee"),7)
			txt(site[0],tag.get_center().x,tag.get_center().y,16,WHITE if chosen or hot else INK,bold,1)
			buttons["place"+str(i)]=tag
			break
	if game.selected==-1:
		var q=project(game.picked)
		if frame.has_point(q):
			dot(q,11,WHITE)
			dot(q,8,CORAL)
			ring(q,16,CORAL,2)
	if not at_pin and frame.grow(-6).has_point(here):
		draw_set_transform(here,0,Vector2.ONE*.70)
		marker(Vector2.ZERO,game.facing())
		draw_set_transform(Vector2.ZERO,0,Vector2.ONE)

func map_screen():
	header("校园地图","C A M P U S    M A P")
	map_box=Rect2(42,128,w-542,h-207)
	zoom=maxf(zoom,fit_zoom())
	cartography(map_box,center,zoom,game.preview)
	pin_labels()
	var mx=map_box.end.x-143
	var my=map_box.end.y-240
	north(map_box.position+Vector2(44,44))
	button("zoom_in","＋",map_box.end.x-65,146,48,48,1,23)
	button("zoom_out","－",map_box.end.x-65,199,48,48,1,23)
	button("fit","全校",mx,my,126,48,1,18)
	button("me","我的位置",mx,my+56,126,48,1,18)
	button("locate","所选位置",mx,my+112,126,48,1,18)
	var scale_m=100 if zoom<1.65 else 50 if zoom<3.1 else 20 if zoom<7.2 else 10
	var end=map_box.end-Vector2(26,28)
	line_at(end.x-scale_m*zoom,end.y,end.x,end.y,INK,3.)
	line_at(end.x-scale_m*zoom,end.y-8,end.x-scale_m*zoom,end.y,INK,2.)
	line_at(end.x,end.y-8,end.x,end.y,INK,2.)
	txt(str(scale_m)+" m",end.x-scale_m*zoom*.5,end.y-17,16,INK,latin,1)
	txt("单击标记或路面选点     ·     滚轮缩放     ·     拖动地图     ·     方向键切换地点",44,h-41,18,SOFT)
	var x=w-471
	var size_x=428.
	var id=game.selected
	box(Rect2(x,128,size_x,h-207),LIGHT,20,LINE)
	var name=game.route_title(id)
	var stamped=game.journal.stamps.has(name)
	txt("第 %02d 站    /    %s"%[id+1,Places.SETS[id/6]] if id>=0 else "自由探索   /   路面落点",x+24,164,16,SOFT,bold)
	txt(name,x+24,210,32,INK,bold)
	if id>=0:
		pill("已盖章" if stamped else "待打卡",x+357,206,JADE if stamped else Color("f7eadb"),WHITE if stamped else Color("a05336"),16)
		if not views.has(id):views[id]=load("res://assets/site%02d.jpg"%id)
		cover(views[id],Rect2(x+24,248,380,198))
	else:
		cartography(Rect2(x+24,248,380,198),game.picked,4.,game.preview,true)
		ring(Vector2(x+214,347),14,CORAL,3.)
		dot(Vector2(x+214,347),4,CORAL)
	var desc=SITES[id][4] if id>=0 else "落点已吸附到附近可行走的位置。自选地点可以自由探索和拍照，只有编号地点能盖章。"
	paragraph(desc,x+24,474,380,18,SOFT,1.49)
	var dist=game.remaining_distance(game.preview)
	var offset=h-343
	line_at(x+24,offset,x+404,offset)
	txt("步行路线",x+24,offset+32,18,SOFT)
	txt(("约 %d 米   /   %d 秒"%[ceili(dist),ceili(dist/5.46)]) if game.preview.size() else "暂无连通路线",x+404,offset+31,20,JADE,bold,2)
	button("go","自动走过去     Enter",x+24,offset+63,380,60,0,21)
	button("route","步行导航   N",x+24,offset+134,182,56,5,19)
	button("teleport","直接前往   V",x+218,offset+134,186,56,5,19)
	if game.target!=-2:button("cancel","结束当前导航",x+24,offset+197,380,52,4,17)
	else:txt("抵达后按 E 盖章",x+214,offset+222,17,SOFT,null,1)
	txt("已盖章    %02d  /  %d"%[game.journal.stamps.size(),SITES.size()],w-44,h-41,18,JADE,bold,2)

func arrow_tag(goal,dist,site_name,travel):
	var v=(goal-game.here()).normalized()
	var rad=game.facing().angle_to(v)
	var x=w*.5+clampf(rad*320,-w*.5+454,w*.5-422)
	var off=absf(rad)>1.15
	var title_text=site_name+"   "+str(ceili(dist))+" m"
	if off:title_text="‹   "+title_text if rad<0 else title_text+"   ›"
	pill(title_text,x,49,Color("093431e6") if not travel else Color("99452ae6"),WHITE,19)
	if not off:
		draw_colored_polygon(PackedVector2Array([Vector2(x-7,69),Vector2(x+7,69),Vector2(x,77)]),Color("99452ae6") if travel else Color("093431e6"))

func trail():
	var dist=game.remaining_distance(game.route)
	var p=game.point
	var markers=0
	var next_goal=game.route[0]
	var used=0.
	for q in game.route:
		if used>26:break
		var step=p.direction_to(q)
		var length=p.distance_to(q)
		if used<4.:next_goal=q
		while markers*4.+3.<=used+length and markers<6:
			var a=p+step*(markers*4.+3.-used)
			var v=Vector3(a.x,game.paths.height(a)+.13,a.y)
			if not game.camera.is_position_behind(v):
				var uv=game.camera.unproject_position(v)
				if uv.y>105 and uv.y<h-130 and uv.x>28 and uv.x<w-28:
					var d=clampf(24.-markers*3.,6.,25.)
					var shape=PackedVector2Array([uv+Vector2(-d,.25*d),uv-Vector2(0,.33*d),uv+Vector2(d,.25*d)])
					draw_polyline(shape,Color("65391f90"),8.,true)
					draw_polyline(shape,GOLD,4.,true)
			markers+=1
		used+=length
		p=q
	arrow_tag(next_goal,dist,game.route_title(game.target),true)

func play_view():
	var loc=game.here()
	var i=game.nearest()
	var name=SITES[i][0]
	var r=loc.distance_to(SITES[i][1])
	var live=game.in_range()
	var title_text="校园航拍" if game.drone else name if r<22. else "校园漫游"
	var count=game.journal.stamps.size()
	var hour=game.rig.HOURS[game.rig.hour]
	box(Rect2(32,29,270,81),FROST,17,ALPHA)
	draw_texture_rect(LOGO,Rect2(45,42,55,55),false)
	txt(title_text,114,54,22,WHITE,bold)
	txt(hour+"    ·    "+("%.2f km"%(game.journal.meters*.001)),114,85,16,Color("cbe2d3"))
	box(Rect2(w-263,29,230,62),FROST,17,ALPHA)
	txt("集章册",w-245,60,19,WHITE,bold)
	txt("%02d / %d"%[count,SITES.size()],w-165,60,19,GOLD,latin)
	box(Rect2(w-87,43,36,34),ALPHA,7,Color("f3f8e555"))
	txt("B",w-69,60,18,WHITE,latin,1)
	if not game.route.is_empty() and not game.drone:trail()
	elif live==-1 and r<83. and not game.drone:
		arrow_tag(SITES[i][1],r,name,false)
	var frame=Rect2(43,h-234,209,185)
	box(frame.grow(10),FROST,18,ALPHA)
	cartography(frame,loc,1.12 if not game.drone else .33,game.route,true)
	box(Rect2(51,h-91,104,34),FROST,9)
	txt("M   地图",103,h-74,17,WHITE,bold,1)
	txt("N",232,h-213,16,INK,latin,1)
	if not game.drone:
		dot(Vector2(w*.5,h*.5),3.3,Color("0d242499"))
		dot(Vector2(w*.5,h*.5),2.,WHITE)
	var footer="WASD  移动      Shift  跑步      P  拍照      Esc  菜单"
	if game.drone:footer="WASD  航拍      空格 / Ctrl  升降      P  拍照      F  返回"
	elif game.target!=-2:footer=("G  暂停跟随" if game.guided else "G  自动跟随")+"      X  结束导航      P  拍照      Esc  菜单"
	pill(footer,w-285,h-58,FROST,WHITE,17)
	if live>=0 and game.seal_time<=0:
		var label=SITES[live][0]
		var done=game.journal.stamps.has(label)
		var x=w*.5-174
		box(Rect2(x,h-147,348,76),FROST,20,Color("ffde96bc"))
		box(Rect2(x+14,h-134,51,50),GOLD,12)
		txt("E",x+39,h-109,26,INK,latin,1)
		txt(("查看印章" if done else "盖章打卡")+"   ·   "+label,x+81,h-110,21,WHITE,bold)
	elif game.drone:
		pill("高度  %d m"%roundi(game.aerial.y),w*.5,48)

func photo_hud():
	var x=maxf(0.,(w-h*16./9.)*.5)
	var y=maxf(0.,(h-w*9./16.)*.5)
	if x>0.:
		draw_rect(Rect2(0,0,x,h),Color.BLACK)
		draw_rect(Rect2(w-x,0,x,h),Color.BLACK)
	if y>0.:
		draw_rect(Rect2(0,0,w,y),Color.BLACK)
		draw_rect(Rect2(0,h-y,w,y),Color.BLACK)
	if game.quiet:return
	for p in [Vector2(x+47,y+47),Vector2(w-x-47,y+47),Vector2(x+47,h-y-47),Vector2(w-x-47,h-y-47)]:
		line_at(p.x,p.y,p.x+(50 if p.x<w*.5 else -50),p.y,WHITE,3)
		line_at(p.x,p.y,p.x,p.y+(50 if p.y<h*.5 else -50),WHITE,3)
	if game.grid:
		for j in [1,2]:
			var vx=x+(w-2*x)*j/3.
			var vy=y+(h-2*y)*j/3.
			line_at(vx,y,vx,h-y,Color("ffffff66"))
			line_at(x,vy,w-x,vy,Color("ffffff66"))
	pill("4K  取景   /   "+game.rig.HOURS[game.rig.hour],x+202,y+93)
	pill("视角  %d°"%game.lens,w-x-162,y+93)
	pill("左键拍摄     滚轮变焦     G 网格     T 光线     L 相册     P 返回",w*.5,h-y-74,FROST,WHITE,19)

# 每枚章共用外圈和编号，印面轮廓对应站点建筑、树木或器材。
func stroke(coords,c,width=3.1):
	var p=PackedVector2Array()
	for j in range(0,coords.size(),2):p.append(Vector2(coords[j],coords[j+1]))
	draw_polyline(p,c,width,true)

func design(i,c):
	match i:
		0,9:
			stroke([-29,14,-29,-9,29,-9,29,14,22,14,22,-3,-22,-3,-22,14,-29,14],c)
			if i==0:stroke([-18,14,-18,-21,-10,-21,-10,14],c)
			else:stroke([-28,-14,28,-14],c)
			stroke([-7,17,-2,6,3,6,8,17],c)
		1:
			stroke([-29,10,-24,-5,-17,-12,9,-16,22,-10,28,8,17,12,-21,13,-29,10],c)
			txt("梦想",0,-1,18,c,brush,1)
		2,18,22:
			if i==2:
				stroke([-24,0,-9,4,2,1,8,4,6,-10,10,-18,17,-18,23,-13,13,-13,14,0,17,5,10,11,-12,11,-24,0],c)
			elif i==18:
				draw_arc(Vector2.ZERO,16,.48,4.68,26,c,3.,true)
				stroke([0,-16,-6,-5,-3,3,6,8,15,7],c)
				dot(Vector2(17,-10),3,c)
			else:
				ring(Vector2(12,-9),8,c,2.5)
				stroke([-26,4,-13,-10,-3,1,1,-5,17,5,23,0],c)
			for j in (1 if i==2 else 2):
				var y=15-j*6
				stroke([-24,y,-11,y+2,0,y-1,13,y+1,24,y],c,2.)
		3,11,20:
			stroke([-29,-5,-14,-10,0,-20,14,-10,29,-5,20,-2,-20,-2,-29,-5],c)
			for x in [-17,17]:line_at(x,0,x,15,c,3)
			if i==3:stroke([-26,4,0,-2,26,4,-26,4],c,2.)
			if i==11:stroke([-10,14,-10,7,9,7,9,14],c)
			if i==20:stroke([-28,12,-18,5,-5,13,5,6,15,14],c,2.)
			stroke([-23,16,23,16],c,3.)
		4:
			stroke([-26,10,-26,-14,26,-14,26,10],c)
			for x in range(-18,21,7):line_at(x,-8,x,7+cos(x)*4,c,2.)
			stroke([-26,14,-18,10,-6,15,4,11,14,16,26,12],c)
		5:
			draw_arc(Vector2(0,-5),14,PI,TAU,20,c,3.,true)
			stroke([-26,14,-26,-4,26,-4,26,14,-26,14],c)
			for x in [-17,-8,0,8,17]:line_at(x,0,x,14,c,2)
		6:
			stroke([-30,9,-30,-10,-11,-10,-11,14,11,14,11,-10,30,-10,30,9],c)
			for y in [-15,-9,-3]:stroke([-11,y,-4,y-3,4,y-3,11,y],c,2.2)
			for x in [-23,23]:
				for y in [-4,2,8]:line_at(x-4,y,x+4,y,c,2.2)
		7:
			stroke([0,14,-10,9,-26,7,-26,-14,-11,-14,0,-8,11,-14,26,-14,26,7,10,9,0,14,0,-8],c)
			for x in [-13,13]:
				for y in [-6,0]:line_at(x-6,y,x+6,y,c,1.8)
		8,10,21,26,29:
			for x in [-16,2,20]:
				var y=-18 if x==2 else (-11 if i!=10 else -7)
				stroke([x-10,14,x-10,y,x+6,y,x+6,14],c,2.6)
				for j in range(y+6,13,6):line_at(x-6,j,x+2,j,c,2.1)
			if i in [21,26,29]:txt({21:"8",26:"5",29:"7"}[i],0,-8,13,c,latin,1)
			line_at(-26,15,26,15,c,3.)
		12,13:
			ring(Vector2.ZERO,21,c,3.)
			if i==12:
				for x in [-1,1]:stroke([x*9,-18,x*14,-10,x*16,0,x*14,10,x*9,18],c,2.6)
			else:
				line_at(-20,0,20,0,c,2.5)
				line_at(0,-20,0,20,c,2.5)
				for x in [-1,1]:stroke([x*13,-16,x*8,-9,x*7,2,x*9,13,x*13,16],c,2.4)
		14:
			stroke([-25,-1,25,-1,21,8,10,15,-10,15,-21,8,-25,-1],c)
			for x in [-10,0,10]:stroke([x,-6,x+3,-12,x-1,-18],c,2.6)
			line_at(-14,19,14,19,c,2.8)
		15:
			stroke([-19,-8,19,-8,13,18,-13,18,-19,-8,-22,-13,22,-13,19,-8],c)
			stroke([3,-14,8,-23,18,-23],c)
			for x in [-8,0,8]:dot(Vector2(x,10),2.3,c)
			txt("茶",0,-1,12,c,bold,1)
		16,23:
			if i==23:stroke([-28,-4,-16,-14,0,-17,16,-14,28,-4],c)
			else:stroke([-28,-5,-24,-13,24,-13,28,-5],c)
			stroke([-28,-4,28,-4,28,14,-28,14,-28,-4],c)
			for x in [-19,-10,0,10,19]:line_at(x,-3,x,14,c,2.)
		17:
			for r in [8,13,18]:
				draw_arc(Vector2(-10,0),r,PI*.5,PI*1.5,18,c,2.,true)
				draw_arc(Vector2(10,0),r,-PI*.5,PI*.5,18,c,2.,true)
				for y in [-r,r]:line_at(-10,y,10,y,c,2.)
		24:
			for j in [-1,1]:
				stroke([0,-11,10*j,-10,19*j,-13,26*j,-21,24*j,-10,15*j,-4,11*j,11],c)
				dot(Vector2(j*7,-2),2.4,c)
				dot(Vector2(j*4,12),1.7,c)
			stroke([-12,12,-8,7,8,7,12,12,9,18,-9,18,-12,12],c)
		25:
			stroke([-27,16,-27,-16,27,-16,27,16,-27,16],c)
			stroke([-25,12,-7,0,-7,-9,7,-9,7,0,25,12],c)
			for j in [-7,7]:line_at(j,1,j,16,c,2.)
		27:
			stroke([-21,-5,-21,16,21,16,21,-5],c)
			stroke([-25,-5,-20,-17,20,-17,25,-5,-25,-5],c)
			for j in [-14,-5,5,14]:line_at(j,-15,j,-5,c,2.)
			line_at(-21,7,21,7,c,2.8)
			stroke([-5,4,-4,-1,5,-1,6,4],c,2.)
		28:
			stroke([-18,17,-18,-18,7,-18,7,17,-21,17],c)
			stroke([-4,-13,-11,-3,0,-3,-7,10],c)
			stroke([7,-5,13,-4,13,9,17,13,22,10,22,-6],c,2.5)
			stroke([17,-13,17,-6,26,-6,26,-13],c,2.4)
		19:
			for j in [-1,1]:
				stroke([j*8,-5,j*16,-13,j*15,-23],c)
				stroke([j*16,-13,j*23,-15,j*25,-19],c,2.5)
				stroke([0,18,j*6,16,j*12,1,j*21,-3,j*13,-6,0,-5],c)
				dot(Vector2(j*5,5),1.8,c)
			dot(Vector2(0,12),2.7,c)

func seal_mark(id,p,scale_by,done,angle=0.):
	var c=INKS[id/6] if done else Color("82968d")
	draw_set_transform(p,angle,Vector2.ONE*scale_by)
	ring(Vector2.ZERO,48,c,2.6)
	ring(Vector2.ZERO,43,c,1.)
	for j in [-1,1]:
		dot(Vector2(j*35,0),2,c)
		line_at(j*15,28,j*22,28,c,1.5)
	txt("X N   •   %02d"%(id+1),0,-31,10,c,latin,1)
	design(id,c)
	txt(["初见","书院","青春","山林","日常"][id/6],0,30,12,c,brush,1)
	draw_set_transform(Vector2.ZERO,0,Vector2.ONE)

func book_screen():
	header("集章册","F I E L D    N O T E S")
	var count=game.journal.stamps.size()
	txt("我的校园足迹",48,149,23,INK,bold)
	txt("%02d / %d"%[count,SITES.size()],223,149,21,JADE,latin)
	box(Rect2(323,144,280,9),LINE,5)
	if count:box(Rect2(323,144,280.*count/SITES.size(),9),JADE,5)
	txt("已集齐全部印章" if count==SITES.size() else "点击任一印章，在地图上查看地点",w-49,149,19,SOFT,null,2)
	var dx=(w-74)/6.
	var dy=(h-239)/float(Places.SETS.size())
	for i in SITES.size():
		var x=43+dx*(i%6)
		var y=186+dy*(i/6)
		var label=SITES[i][0]
		var done=game.journal.stamps.has(label)
		var hot=hit("visit"+str(i),Rect2(x,y,dx-12,dy-11))
		var c=INKS[i/6]
		box(Rect2(x,y,dx-12,dy-11),Color("f1f5e9") if hot else LIGHT if done else Color("f0f0e7"),12,c if hot or done else LINE,2 if hot else 1)
		var mid=x+(dx-12)*.5
		var sy=y+(dy-11)*.42
		txt("%02d"%(i+1),x+14,y+18,14,c if done else SOFT,latin)
		if done:txt(game.journal.stamps[label].substr(5,5).replace("-","."),x+dx-25,y+18,14,c,latin,2)
		seal_mark(i,Vector2(mid,sy),minf(1.25,(dy-53)*.0093),done,.07*sin(i*3.72))
		txt(label,mid,y+dy-35,19,c if done else INK,bold,1)
	txt("在编号地点附近按 E 收集印章",44,h-32,17,SOFT)
	txt("累计步行   %.2f km"%(game.journal.meters/1000.),w-44,h-32,18,INK,bold,2)

func sealing():
	var i=game.seal
	var t=clampf((3.65-game.seal_time)*4.5,0,1)
	var y=154+(1.-t)*-60.
	var x=w*.5-212
	box(Rect2(x,y,424,155),PAPER,20,Color("ffffffbf"))
	seal_mark(i,Vector2(x+82,y+77),1.19+(1.-t)*.46,true,-.12)
	txt("校园印章    %02d / %d"%[game.journal.stamps.size(),SITES.size()],x+165,y+37,16,JADE,bold)
	txt(SITES[i][0],x+165,y+76,26,INK,bold)
	txt(game.journal.stamps[SITES[i][0]],x+165,y+118,17,SOFT,latin)

func flip(delta):
	var count=game.journal.files.size()
	if not count:return
	if game.state=="viewer":
		view_photo(posmod(index+delta,count))
	else:photo_page=posmod(photo_page+delta,ceili(count/6.))

func view_photo(i):
	if i<0 or i>=game.journal.files.size():return
	index=i
	photo_page=i/6
	photo=game.journal.picture(game.journal.files[i],false)
	game.page("viewer")

func album_screen():
	header("随身相册","P H O T O    A L B U M")
	var count=game.journal.files.size()
	txt("本机照片   /   %d 张"%count,46,154,22,INK,bold)
	button("folder","打开照片文件夹",w-407,131,197,49,1,18)
	button("photo","去拍照   P",w-195,131,152,49,0,18)
	if count==0:
		var x=w*.5
		var y=h*.46
		box(Rect2(x-69,y-50,138,95),Color.TRANSPARENT,18,JADE,5)
		ring(Vector2(x,y-4),28,JADE,5)
		dot(Vector2(x+47,y-28),5,CORAL)
		stroke([x-37,y-49,x-25,y-67,x+25,y-67,x+37,y-49],JADE,5.)
		txt("把校园里的第一眼风景留在这里",x,y+112,30,INK,bold,1)
		txt("按 P 进入取景模式，用鼠标左键拍照。",x,y+166,21,SOFT,null,1)
		return
	var dx=(w-68)/3.
	var dy=(h-275)/2.
	for j in 6:
		var i=photo_page*6+j
		if i>=count:break
		var file=game.journal.files[i]
		var x=43+dx*(j%3)
		var y=201+dy*(j/3)
		var hot=hit("pic"+str(i),Rect2(x,y,dx-18,dy-16))
		box(Rect2(x,y,dx-18,dy-16),LIGHT,14,JADE if hot else LINE,2 if hot else 1)
		var img=game.journal.picture(file)
		if img:cover(img,Rect2(x+10,y+10,dx-38,dy-79))
		else:txt("文件无法读取",x+26,y+66,20,SOFT)
		txt(file.substr(23).get_basename().replace("_","  ·  "),x+16,y+dy-43,18,INK,bold)
		txt(file.substr(3,10)+"  "+file.substr(14,5).replace("-",":"),x+dx-34,y+dy-43,16,SOFT,latin,2)
	if count>6:
		button("prev","上一页",w*.5-233,h-65,125,46,1,17)
		txt("%d   /   %d"%[photo_page+1,ceili(count/6.)],w*.5,h-42,19,INK,latin,1)
		button("next","下一页",w*.5+108,h-65,125,46,1,17)
	txt("照片保存于本机，画面内不含操作界面。",46,h-42,17,SOFT)

func viewer_screen():
	box(Rect2(0,0,w,h),DEEP)
	button("back","返回相册    Esc",37,29,186,50,2,18)
	txt(game.journal.files[index].substr(3).get_basename().replace("_","  ·  "),w*.5,52,21,WHITE,bold,1)
	button("folder","打开文件夹",w-206,29,169,50,2,18)
	if photo:
		var fit=photo.get_size()
		fit*=minf((w-162)/fit.x,(h-210)/fit.y)
		draw_texture_rect(photo,Rect2((Vector2(w,h)-fit)*.5,fit),false)
	else:txt("照片已移走或无法读取",w*.5,h*.5,23,WHITE,bold,1)
	var n=game.journal.files.size()
	txt("%d   /   %d"%[index+1,n],w*.5,h-51,19,WHITE,latin,1)
	if n>1:
		button("prev","上一张",w*.5-246,h-77,123,50,2,18)
		button("next","下一张",w*.5+123,h-77,123,50,2,18)

func pause_screen():
	box(Rect2(0,0,w,h),Color("062420a8"))
	var x=(w-1080)*.5
	var y=(h-704)*.5
	box(Rect2(x,y,1080,704),PAPER,26)
	box(Rect2(x+14,y+14,419,676),DEEP,18)
	txt("暂 歇",x+50,y+84,59,WHITE,brush)
	txt("X I A N N I N G   /   P A U S E",x+55,y+148,14,MINT,latin)
	for i in 5:
		button(["walk","map","book","album","help"][i],["继续漫游       Esc","校园地图        M","随身集章册     B","打开相册         L","操作说明        F1"][i],x+49,y+196+i*71,350,58,3 if i==0 else 2,21)
	button("save","保存进度",x+49,y+594,164,56,2,19)
	button("exit","保存并退出",x+225,y+594,174,56,2,19)
	var bx=x+476
	var p=game.prefs
	txt("漫游设置",bx,y+69,31,INK,bold)
	txt("自动存档已开启",x+1030,y+68,16,SOFT,null,2)
	for i in 6:
		var row=y+141+i*73
		txt(["天光     T","画面质量","全屏     F11","步行镜头起伏","鼠标灵敏度","环境与音效"][i],bx,row,20,INK)
		line_at(bx,row+36,x+1030,row+36)
		if i<4:
			var label=[game.rig.HOURS[p.hour],["流畅","均衡","精细"][p.quality],"开启" if p.fullscreen else "关闭","开启" if p.sway else "关闭"][i]
			button(["hour","quality","fs","sway"][i],label+"    ›",x+804,row-24,226,48,5,19)
		else:
			button("sens_less" if i==4 else "softer","－",x+804,row-23,49,46,1,22)
			txt("%d %%"%roundi((p.sensitivity if i==4 else p.volume)*100),x+915,row,20,INK,latin,1)
			button("sens_more" if i==4 else "louder","＋",x+981,row-23,49,46,1,22)
	button("reset","回到校门",bx,y+581,165,56,1,19)
	txt("位置会重置，印章与照片保留。",bx+185,y+609,17,SOFT)

func help_screen():
	box(Rect2(0,0,w,h),Color("082621d9"))
	var x=(w-1244)*.5
	var y=(h-727)*.5
	box(Rect2(x,y,1244,727),PAPER,27)
	txt("散步指南",x+54,y+61,33,INK,bold)
	txt("F I E L D   G U I D E",x+229,y+65,15,SOFT,latin)
	button("back","返回    Esc",x+1030,y+32,165,55,0,19)
	line_at(x+54,y+109,x+1190,y+109)
	var cols=[
		[["W A S D","前后、左右移动"],["鼠标 / 方向键","转动视角"],["Shift / 空格","跑步 / 轻跳"],["M","地图选点与路线"],["G / X","跟随或暂停 / 结束导航"],["E / 左键","到场盖章"],["B","集章册"]],
		[["P / 右键","切换取景模式"],["左键 / F12","取景拍照 / 快速拍照"],["滚轮 / G","调整焦距 / 网格"],["L","本机相册"],["T / H","更换光线 / 隐藏界面"],["F","航拍或返回地面"],["空格 / Ctrl","航拍升降"]],
		[["Esc","返回 / 暂停和设置"],["R","回到附近路面"],["F11","全屏 / 窗口"],["Tab / Enter","选择 / 确认菜单项"],["地图方向键","切换打卡地点"],["地图 Enter","自动步行"],["地图 N / V","开始导航 / 直接前往"]]]
	for j in 3:
		var left=x+54+j*388
		txt(["01    徒步与打卡","02    取景与航拍","03    菜单与地图"][j],left,y+157,21,JADE,bold)
		for k in 7:
			var row=y+216+k*53
			var entry=cols[j][k]
			box(Rect2(left,row-18,146,36),Color("e4ecdf"),7)
			txt(entry[0],left+73,row,17,JADE,bold,1)
			txt(entry[1],left+158,row,17,INK)
	line_at(x+54,y+581,x+1190,y+581)
	txt("在地图上点一下学生食堂，按 Enter 跟着路线走。到达后按 E，印章就会留在集章册里。",x+54,y+626,20,INK,bold)
	txt("进度与照片保存在本机。校园按已有模型复现，以室外和食堂门厅为主。导览路线仅供游戏使用。",x+54,y+674,17,SOFT)

func pointer_move(p):
	pointer=p
	keyboard=false
	if dragging and game.state=="map":
		if p.distance_to(drag_start)>5.:moving=true
		if moving:
			center=before-(p-drag_start)/zoom
			clamp_map()
	if not game.testing:
		var hover=false
		for id in buttons:
			if buttons[id].has_point(pointer):
				hover=true
				break
		Input.set_default_cursor_shape(Input.CURSOR_DRAG if moving else Input.CURSOR_POINTING_HAND if hover else Input.CURSOR_ARROW)

func activate(id):
	if id.begins_with("place"):id=id.replace("place","pin")
	game.act(id)

func pointer_click(e):
	pointer=e.position
	keyboard=false
	if e.button_index==MOUSE_BUTTON_RIGHT and e.pressed and game.state!="title":
		game.back()
		return
	var on_map=game.state=="map" and map_box.has_point(pointer)
	if on_map and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
		zoom_map(1.21 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./1.21,pointer)
		return
	if e.button_index!=MOUSE_BUTTON_LEFT:return
	if e.pressed:
		dragging=on_map
		moving=false
		drag_start=pointer
		before=center
		return
	dragging=false
	if moving or pointer.distance_to(drag_start)>7:
		moving=false
		return
	var ids=buttons.keys()
	ids.reverse()
	for id in ids:
		if buttons[id].has_point(pointer):
			activate(id)
			return
	if on_map:
		game.choose(-1,center+(pointer-map_center())/zoom)

func menu_key(k,reverse):
	if k==KEY_TAB:
		var ids=buttons.keys().filter(func(id):return not id.begins_with("place"))
		if not ids.is_empty():
			var pos=ids.find(active)
			active=ids[posmod(pos+(-1 if reverse else 1),ids.size())]
			keyboard=true
		return true
	if keyboard and buttons.has(active) and k in [KEY_ENTER,KEY_KP_ENTER,KEY_SPACE]:
		activate(active)
		return true
	return false
