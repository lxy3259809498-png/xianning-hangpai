extends SceneTree
# 在独立视口里剪辑真实游戏画面与 Blender 序列，时间线全部由帧号驱动。
var base=OS.get_environment("PROMO").replace("\\","/")
var args=OS.get_cmdline_user_args()
var game="game" in args
var tall="tall" in args
var proof="proof" in args
var id=("game" if game else "campus")+("V" if tall else "")
var fps=30 if game else 24
var view=SubViewport.new()
var page=Screen.new()

class Screen extends Node2D:
	var base
	var game
	var tall
	var W
	var H
	var t
	var f
	var img
	var clay
	var marks
	var mini_map
	var read_error=false
	var logo
	var book
	var bold
	var thin
	var en
	var kai
	var shade
	var white=Color("fffdf5")
	var honey=Color("ffcf75")
	var ink=Color("0b3634")
	var sage=Color("80dab4")
	var paper=Color("f7f4e9")
	var title

	func font(path):
		var ft=FontFile.new()
		var err=ft.load_dynamic_font("C:/Windows/Fonts/"+path)
		assert(err==OK)
		ft.antialiasing=TextServer.FONT_ANTIALIASING_GRAY
		ft.hinting=TextServer.HINTING_LIGHT
		ft.subpixel_positioning=TextServer.SUBPIXEL_POSITIONING_ONE_HALF
		return ft

	func tex(path):
		var v=Image.load_from_file(base.path_join(path))
		if v==null or v.is_empty():
			push_error("读取失败 "+path)
			read_error=true
			return null
		return ImageTexture.create_from_image(v)

	func setup(dir,is_game,portrait):
		base=dir
		game=is_game
		tall=portrait
		W=1080.0 if tall else 1920.0
		H=1920.0 if tall else 1080.0
		texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR
		thin=font("msyh.ttc")
		bold=font("msyhbd.ttc")
		kai=font("simkai.ttf")
		book=font("NotoSerifSC-VF.ttf")
		en=font("segoeuib.ttf")
		logo=load("res://walk.svg")
		if not game:
			marks=JSON.parse_string(FileAccess.get_file_as_string(base.path_join("跟踪竖.json" if tall else "跟踪横.json")))
		shade=GradientTexture2D.new()
		shade.gradient=Gradient.new()
		shade.width=8
		shade.height=512
		shade.fill_from=Vector2(.5,0.)
		shade.fill_to=Vector2(.5,1.)
		shade.gradient.offsets=PackedFloat32Array([0,.15,.36,.62,.85,1.])
		shade.gradient.colors=PackedColorArray([Color("081e2600"),Color("081e2607"),Color("071f2435"),Color("06202491"),Color("051d22da"),Color("051720f9")])
		title="咸宁散步" if game else "湖北商贸学院咸宁校区"

	func set_frame(i,test):
		f=i
		t=float(f)/(30. if game else 24.)
		img=null
		clay=null
		mini_map=null
		if game and i>=120:
			var path=("gameV" if tall and ((570<=i and i<765) or i>=900) else "game")+"/%04d.jpg"%i
			img=tex(("qa/play" if test and not FileAccess.file_exists(base.path_join("shots/"+path)) else "shots/")+path)
		elif not game:
			if 948<=i and i<1104:
				var src="shots/" if FileAccess.file_exists(base.path_join("shots/lane/%04d.jpg"%i)) else "qa/play"
				img=tex(src+("laneV/" if tall else "lane/")+"%04d.jpg"%i)
				if tall:mini_map=tex(src+"lane/%04d.jpg"%i)
			else:
				if 210<=i and i<249:clay=campus_frame(i,test,true)
				if i<210 or i>=221:img=campus_frame(i,test,false)
		queue_redraw()

	func campus_frame(i,test,white_pass):
		var path=("shots/campusV/" if tall else "shots/campus/")+("w" if white_pass else "")+"%04d.jpg"%i
		# 仅在校样模式接受同一帧号的低分辨率试镜。正式合成缺帧即停。
		if test and not FileAccess.file_exists(base.path_join(path)):
			var folder="qa/testv" if tall else "qa/testw"
			for file in DirAccess.get_files_at(base.path_join(folder)):
				if file.begins_with("%04d-"%i) and white_pass==file.ends_with("-白模.jpg"):
					return tex(folder.path_join(file))
		return tex(path)

	func ramp(a,b):
		return smoothstep(float(a),float(b),t)
	func fade(a,b,x=.32):
		return ramp(a,a+x)*(1.-ramp(b-x,b))
	func alpha(c,value):
		return Color(c,clampf(value,0.,1.))
	func box(x,y,w,h,r,c,shadow=0.):
		var p=StyleBoxFlat.new()
		p.bg_color=c
		p.set_corner_radius_all(roundi(r))
		p.corner_detail=20
		if shadow>0.:
			p.shadow_color=Color(.016,.008,.071,.31*c.a)
			p.shadow_size=roundi(shadow)
			p.shadow_offset=Vector2(0,shadow*.44)
		draw_style_box(p,Rect2(x,y,w,h))
	func word(s,font_face,pt,x,y,c,center=.0,spacing=0.):
		if c.a<.004 or s.is_empty():return
		# 以 2 倍字号栅格化，横屏导出时保留中文笔画。
		var n=roundi(pt*2)
		var width=font_face.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x*.5+spacing*(s.length()-1)
		var by=.25*(font_face.get_ascent(n)-font_face.get_descent(n))
		draw_set_transform(Vector2(x-center*width,y+by),0.,Vector2(.5,.5))
		if spacing<=0.01:
			draw_string(font_face,Vector2.ZERO,s,HORIZONTAL_ALIGNMENT_LEFT,-1,n,c)
		else:
			var dx=0.
			for ch in s:
				draw_string(font_face,Vector2(dx,0),ch,HORIZONTAL_ALIGNMENT_LEFT,-1,n,c)
				dx+=font_face.get_string_size(ch,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x+spacing*2.
		draw_set_transform(Vector2.ZERO)
	func line(a,b,c,width=2.):
		draw_line(a,b,c,width,true)
	func fill(scene,opacity=1.,scale_in=1.,cx=.5,cy=.5):
		if scene==null:return
		var orig=scene.get_size()
		var sz=Vector2(W,H)
		var clip=sz/(maxf(W/orig.x,H/orig.y)*scale_in)
		draw_texture_rect_region(scene,Rect2(Vector2.ZERO,sz),Rect2((orig-clip)*Vector2(cx,cy),clip),alpha(Color.WHITE,opacity))
	func dim(h,opacity):
		draw_texture_rect(shade,Rect2(0,H-h,W,h),false,alpha(Color.WHITE,opacity))

	# 随实景三维定位点画出短引线。上限给手机状态区留白。
	func landmark():
		var m=marks.get(str(f))
		if not m:return
		var spec={
			"plan":["教学楼",151,206,-1],
			"lake":["临水亭",393,455,1],
			"axis":["教学楼",530,598,-1],
			"library":["图书馆",669,730,1],
			"dorm":["五号公寓",848,902,-1],
			"field":["田径场",1256,1312,1]
		}.get(m[0])
		if not spec:return
		var enter=smoothstep(float(spec[1]),float(spec[1]+10),float(f))
		var a=enter*(1.-smoothstep(float(spec[2]-8),float(spec[2]),float(f)))
		if a<.004:return
		var src=Vector2(m[1]*W,m[2]*H)
		var side=spec[3]
		var pad=82. if tall else 108.
		var size=45. if tall else 39.
		var l=spec[0].length()*(size+3.)+36
		var x=clampf(src.x+side*(94. if tall else 167.),pad+(l if side<0 else 0.),W-pad-(l if side>0 else 0.))
		var bend=Vector2(x,maxf(250. if tall else 115.,src.y-(171. if tall else 96.)))
		var p=src.lerp(bend,minf(1.,enter*1.45))
		var last=p+Vector2(side*l*maxf(0.,enter*3.-2.),0)
		for shadow in [true,false]:
			var color=alpha(Color("081824"),a*.68) if shadow else alpha(white,a)
			var delta=Vector2(1.3,2.3) if shadow else Vector2.ZERO
			var width=4.3 if shadow else 2.3
			line(src+delta,p+delta,color,width)
			line(p+delta,last+delta,color,width)
			draw_circle(src+delta,8. if shadow else 6.,color,true,-1,true)
			word(spec[0],bold,size,p.x+side*l*.5+delta.x,p.y-size*.81+delta.y,alpha(color,color.a*smoothstep(.55,1.,enter)),.5,3.)
		draw_circle(src,3.8,alpha(honey,a),true,-1,true)

	func run_campus():
		if clay:fill(clay)
		if clay and img:
			# 同一机位由白模扫向材质版。对角线段在画面左右边界裁切。
			var u=smoothstep(220.,249.,float(f))
			var x=-.18+1.18*u
			var edge=Vector2(x*W,H)
			var top=Vector2((x+.18)*W,0)
			var points=PackedVector2Array([Vector2.ZERO])
			if top.x>W:
				points.append(Vector2(W,0))
				points.append(top.lerp(edge,(top.x-W)/(.18*W)))
			else:points.append(top)
			if edge.x<0:points.append(top.lerp(edge,top.x/(.18*W)))
			else:
				points.append(edge)
				points.append(Vector2(0,H))
			var uv=PackedVector2Array()
			for p in points:uv.append(p/Vector2(W,H))
			draw_colored_polygon(points,Color.WHITE,uv,img)
			line(top,edge,alpha(white,.9),3.)
		elif img:fill(img)
		landmark()
		if f<247:
			var v=fade(4.65,10.21,.38)
			var x=79. if tall else 113.
			var y=1496. if tall else 935.
			dim(682 if tall else 278,v*.68)
			line(Vector2(x,y-38.),Vector2(x,y+38.),alpha(honey,v),5.)
			word("Blender",en,30,x+26,y-27,alpha(honey,v))
			word("地形与路网" if f<144 else "建筑落位" if f<210 else "材质与光照",bold,40.,x+25,y+20,alpha(white,v),0.,3.)
		if mini_map:
			dim(588,.8)
			var k=mini_map.get_width()/1600.
			draw_texture_rect_region(mini_map,Rect2(777,1437,235,209),Rect2(33*k,656*k,229*k,204*k))
			keycap("WASD",74,1575,145.,1.13,1.)
			word("五栋早餐街",bold,48,266,1574,white)
		if f<113:draw_rect(Rect2(0,0,W,H),alpha(white,1.-ramp(4.5,4.7)))
		if f>=1325:credits()

	func part(x,y,w,h,dx,dy,dw):
		var k=img.get_width()/1600.
		draw_texture_rect_region(img,Rect2(dx,dy,dw,dw*h/w),Rect2(x*k,y*k,w*k,h*k))
	func keycap(k,x,y,w,fac,opacity):
		var h=62.*fac
		box(x,y-h*.5+4,w*fac,h,14.*fac,alpha(Color("986127"),opacity))
		box(x,y-h*.5,w*fac,h,14.*fac,alpha(honey,opacity))
		word(k,en,31.*fac,x+w*fac*.5,y-1,alpha(ink,opacity),.5)
	func menu_top(key,label,tag):
		draw_rect(Rect2(0,0,W,H),paper)
		draw_rect(Rect2(0,0,1080,316),ink)
		for i in 12:
			draw_arc(Vector2(1044,-112),197+25*i,0.,PI,80,Color("a9f0c310"),2.,true)
		draw_texture_rect(logo,Rect2(77,79,64,64),false)
		word("咸宁散步",bold,32,162,111,alpha(white,.92),0,2.)
		keycap(key,78,221,64,1.08,1.)
		word(label,bold,65,177,220,white)
		word(tag,bold,33,991,229,sage,1.)
	func phone_ui():
		if f<330:
			menu_top("M","校园地图","选择目的地")
			box(52,377,976,635,26.,Color("e6e6d8"),18)
			part(42,128,1058,693,52,377,976)
			box(50,1048,980,674,33.,Color("fffdf7"),13)
			part(1132,138,421,95,104,1077,870)
			part(1153,248,380,198,123,1280,480)
			part(1144,569,399,190,620,1287,379)
			word("跟着箭头，走到下一站",bold,37,540,1623,ink,.5,1.5)
		elif f<570:
			menu_top("B","集章册","02   /   30")
			var v=1.-ramp(17.,17.53)
			for a in 30:
				var col=a%6
				var row=a/6
				var left=128.+(a%3)*282.
				var top=348.+(a/3)*(135.+v*1.4)
				part(42.0+col*254.3333,185.+row*132.2,244.333,123.,left,top,260.)
		else:
			menu_top("L","随身相册","本机照片")
			for a in 6:
				var row=a/2
				var s=46.+499.*(a%2)
				var p=435.+row*333.+10.*(3-row)*(1.-ramp(28.63,29.10))
				part(42.+(a%3)*510.667,200.+(a/3)*312.5,495.,300.,s,p,487.)
			word("3840 × 2160",en,63,540,1549,ink,.5,1.7)
			word("4K 照片已保存到本机",thin,37,540,1641,ink,.5,2.)
	func tag(label,key,opacity):
		if opacity<.01:return
		var ratio=1.24 if tall else 1.
		var x=(76. if tall else 124.)+(1.-opacity)*-14.
		var y=(1487. if tall else 897.)+14*(1-opacity)
		dim(734 if tall else 410,opacity*.79)
		if key!="":
			keycap(key,x,y,64.,ratio,opacity)
			x+=93.*ratio
		else:
			draw_circle(Vector2(x+15,y),14*ratio,alpha(honey,opacity),true,-1,true)
			draw_circle(Vector2(x+15,y),5.*ratio,alpha(ink,opacity),true,-1,true)
			x+=53.*ratio
		word(label,bold,51*ratio,x,y-1.,alpha(white,opacity),0.,2.)
	func phone_photo():
		# 按竖屏重排游戏的拍照界面，保持实录画面、变焦和原快门闪光。
		draw_rect(Rect2(0,0,W,H),ink)
		var c=1.-ramp(25.5,27.99)
		# 原生消息下缘在 129，底部操作说明从 805 开始。整段只取两者之间的画面。
		part(490.+c*18.,140.,624.,646.,0,324,1080.)
		draw_texture_rect(logo,Rect2(75,115,91,91),false)
		word("4K 取景",bold,58,200,157,white)
		word("金色时分",thin,37,982,159,honey,1.)
		for x in [54.,1026.]:
			for y in [357.,1410.]:
				line(Vector2(x,y),Vector2(x+(-68 if x>600 else 68),y),white,6.)
				line(Vector2(x,y),Vector2(x,y+(-68 if y>800 else 68)),white,6.)
		# 第 840 帧按下快门，841 帧闪光最亮，等闪光回落再提示保存。
		var y=1580.
		if f<844:
			draw_circle(Vector2(540,y),64.-9.*ramp(27.82,28.),white,true,-1,true)
			draw_arc(Vector2(540,y),78.,0.,TAU,100,white,4.,true)
			keycap("P",78,y,64.,1.16,1.)
			word("拍照",bold,43,184,y,white)
			word("滚轮变焦",thin,39,970,y,white,1.)
		else:
			word("已保存   3840 × 2160",bold,48,W/2.,y,white,.5)
	func phone_walk():
		draw_rect(Rect2(0,0,W,H),ink)
		# 原版路线浮标在 y=77 处结束，旋转时会移向侧面。整段统一避开，到盖章后再平滑展开。
		var top=84.*(1.-ramp(15.27,16.27)) if f>=330 else 0.
		var span=(841.-top)*.784
		part(800.-span*.5,top,span,841.-top,0,169,1080)
		# 顶栏和操作条留在画面安全区，避开竖屏软件底部按钮。
		draw_texture_rect(logo,Rect2(64,59,78,78),false)
		word("咸宁散步",bold,44.,164.,97.,white)
		word("集章册",thin,34.,686.,101.,white)
		word(("%02d / 30"%(2 if f>=458 else 1 if f>=183 else 0)),en,43.,1011.,97.,honey,1.)
		var key="WASD" if f<183 else "G" if f>=330 and f<422 else "E"
		var where="第一人称漫游" if f<183 else "自动跟随" if key=="G" else "到场盖章"
		keycap(key,70,1625,147. if key=="WASD" else 65.,1.18,1.)
		word(where,bold,50,271 if key=="WASD" else 179,1623,white)
		# 小地图的底板遮住横屏操作提示的边角，主画面保持居中。
		box(864,1490,248,225,24,ink)
		part(40,663,214,189,885,1512,172)
		line(Vector2(68,1695),Vector2(644,1695),alpha(sage,.26),4.)
		var a=(f-120)/120. if f<240 else (f-330)/180.
		line(Vector2(68,1695),Vector2(68+576*a,1695),honey,4.)
	func run_game():
		if f==119:
			draw_rect(Rect2(0,0,W,H),white)
			return
		if tall and ((240<=f and f<330) or (510<=f and f<570) or (859<=f and f<900)):
			phone_ui()
		elif tall and f>=765 and f<859:
			phone_photo()
		elif tall and f<510:
			phone_walk()
		else:
			fill(img)
		if f<139:draw_rect(Rect2(0,0,W,H),alpha(white,1.-ramp(4.,4.19)))
		if f>=570 and f<623:tag("五栋早餐街","",fade(19.,20.77,.21))
		if f>=623 and f<675:tag("临榆炸鸡腿","",fade(20.76,22.5,.21))
		if f>=675 and f<765:
			var k=(f-675)/30
			tag(["晴昼","金色时分","蓝调夜幕"][k],"T",fade(22.50,25.50,.14))
		if f>=900 and f<945:tag("卧龙山鹿苑","",fade(30.,31.5,.17))
		if f>=945 and f<990:tag("田径场","",fade(31.5,33.,.17))
		if f>=990 and f<1075:tag("自由航拍","F",fade(33.,35.85,.22))
		if f>=1065:credits()


	func credits():
		var u=ramp(35.66,36.42) if game else ramp(55.38,56.37)
		var a=1.-ramp(39.42,40.) if game else 1.-ramp(59.,60.)
		var v=(ramp(35.94,36.62) if game else ramp(55.62,56.53))*a
		var k=(ramp(36.46,37.27) if game else ramp(56.23,56.98))*a
		var x=W*.5
		var y=H*(.47 if tall else .46)+(1.-v)*30
		draw_rect(Rect2(0,0,W,H),alpha(Color("052a2d") if game else Color("09202a"),u*(.87 if game else .46)))
		if game:
			var w=199. if tall else 158.
			draw_texture_rect(logo,Rect2(x-w*.5,y-w-(134 if tall else 81),w,w),false,alpha(Color.WHITE,v))
			word(title,kai,171. if tall else 156.,x,y+31.,alpha(white,v),.5,10.+8.*(1.-v))
		else:
			word("湖北商贸学院",book,53. if tall else 46.,x,y-126.,alpha(white,v),.5,13.)
			word("咸宁校区",book,150. if tall else 144.,x,y+29.,alpha(white,v),.5,13.+10.*(1.-v))
		var ry=y+204. if tall else y+172.
		line(Vector2(x-112*k,ry),Vector2(x+112*k,ry),alpha(honey,k),2.)
		if tall:
			word("GPT-6.3 Astra Persistent",en,43,x,ry+116.,alpha(white,k),.5,1.)
			word("Blender    /    Godot    /    FFmpeg",en,38,x,ry+197.,alpha(white,k*.9),.5,.6)
		else:
			word("GPT-6.3 Astra Persistent     /     Blender     /     Godot     /     FFmpeg",en,34,x,ry+84.,alpha(white,k),.5,.45)
		if a<1.:draw_rect(Rect2(0,0,W,H),alpha(Color("031719") if game else Color("09121c"),1.-a))

	func _draw():
		if game:run_game()
		else:run_campus()


func _initialize():
	start.call_deferred()

func start():
	var preview="mini" in args
	var native=Vector2i(1080,1920) if tall else Vector2i(3840,2160)
	view.size=native/2 if preview else native
	view.disable_3d=true
	view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	view.msaa_2d=Viewport.MSAA_2X
	root.add_child(view)
	view.add_child(page)
	page.setup(base,game,tall)
	page.scale=Vector2.ONE*(view.size.x/page.W)
	var n=1200 if game else 1440
	var samples=[]
	for entry in args:
		if entry.is_valid_int():
			samples.append(int(entry))
	var start_frame=119 if game else 108
	if not samples:samples=range(start_frame,n)
	var out=base.path_join("qa/"+id)
	DirAccess.make_dir_recursive_absolute(out)
	var ff={}
	var dest=base.path_join(("qa/" if samples.size()!=n-start_frame else "shots/")+id+".mp4")
	if not proof:
		assert(not FileAccess.file_exists(dest))
		var a=PackedStringArray(["-hide_banner","-loglevel","error","-nostdin","-n","-f","rawvideo","-pix_fmt","rgba","-s",str(view.size.x)+"x"+str(view.size.y),"-r",str(fps),"-i","pipe:0","-map","0:v:0","-an","-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p","-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709","-c:v","libx264","-x264-params","colorprim=bt709:transfer=bt709:colormatrix=bt709","-threads","8","-preset","veryfast","-crf","16","-g",str(fps*2),"-movflags","+faststart","-metadata","title="+page.title,"-t","%.6f"%(float(samples.size())/fps),dest])
		ff=OS.execute_with_pipe(OS.get_environment("PROMO_FF"),a,true)
		if ff.is_empty():
			push_error("无法启动编码器")
			quit(3)
			return
	for i in samples:
		page.set_frame(i,proof)
		# 正式编码前拒绝缺图，防止空白帧被容器时长掩盖。
		if page.read_error:
			if not proof:ff.stdio.close()
			quit(2)
			return
		await process_frame
		await RenderingServer.frame_post_draw
		var im=view.get_texture().get_image()
		if proof:
			var err=im.save_jpg(out.path_join("%04d.jpg"%i),.975)
			assert(err==OK)
		else:
			if im.get_format()!=Image.FORMAT_RGBA8:im.convert(Image.FORMAT_RGBA8)
			if not ff.stdio.store_buffer(im.get_data()):
				push_error("编码器写入失败 "+str(i))
				quit(4)
				return
		if i%60==0:print("FRAME ",id," ",i)
	if not proof:
		ff.stdio.close()
		for i in 3000:
			if not OS.is_process_running(ff.pid):break
			OS.delay_msec(8)
		if OS.is_process_running(ff.pid) or not FileAccess.file_exists(dest) or FileAccess.get_size(dest)<4000:
			push_error("编码失败 "+ff.stderr.get_as_text())
			quit(5)
			return
	print("EDITED ",id," ",samples.size()," ",view.size)
	quit()
