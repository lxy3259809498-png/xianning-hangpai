extends RefCounted

const PHOTOS="user://Photos/"
const SLOTS=["user://walk-12-a.json","user://walk-12-b.json"]
const PREVIOUS=["user://walk-11-a.json","user://walk-11-b.json"]
const LEGACY=["user://walk-a.json","user://walk-b.json"]
var stamps={}
var files=PackedStringArray()
var seq=0
var recovered=false
var settings={"hour":0,"quality":1,"volume":.56,"sensitivity":1.0,"sway":true,"fullscreen":false}
var pose=[]
var meters=0.0
var folder=ProjectSettings.globalize_path(PHOTOS)
var thumbnails={}

func _init():
	DirAccess.make_dir_recursive_absolute(folder)
	# 优先读本版双槽，其次读 1.1 和 1.0。仅写 1.2 新槽，旧版及照片保持可用。
	for slot in SLOTS+PREVIOUS+LEGACY:
		if seq>0 and (slot==PREVIOUS[0] or slot==LEGACY[0]):break
		if not FileAccess.file_exists(slot):continue
		var json=JSON.new()
		if json.parse(FileAccess.get_file_as_string(slot))!=OK or not valid(json.data):
			recovered=true
			continue
		var v=json.data
		if int(v.seq)<=seq:continue
		seq=int(v.seq)
		meters=float(v.meters)
		stamps=v.stamps
		settings=v.settings
		settings.hour=int(settings.hour)
		settings.quality=int(settings.quality)
		pose=v.pose
	if DirAccess.dir_exists_absolute(folder):
		for f in DirAccess.get_files_at(PHOTOS):
			if f.begins_with("XN_") and f.ends_with(".png"):files.append(f)
	files.sort()
	files.reverse()

func number(v):
	return (v is float or v is int) and is_finite(v)

func valid(v):
	if not v is Dictionary or v.get("v")!=1 or not number(v.get("seq")) or v.seq<1 or v.seq>1e12 or v.seq!=int(v.seq):return false
	if not v.get("pose") is Array or v.pose.size()!=4 or not v.pose.all(number):return false
	if absf(v.pose[0])>1000 or absf(v.pose[1])>1000 or absf(v.pose[3])>PI/2:return false
	if not number(v.get("meters")) or v.meters<0 or not v.get("stamps") is Dictionary:return false
	for label in v.stamps:
		if not preload("res://places.gd").ALL.any(func(s):return s[0]==label):return false
		if not v.stamps[label] is String or v.stamps[label].length()>20:return false
	var s=v.get("settings")
	if not s is Dictionary or not s.get("sway") is bool or not s.get("fullscreen") is bool:return false
	# JSON 读回的整数是浮点数，Array.has 严格区分数值类型。
	for value in [s.get("hour"),s.get("quality")]:
		if not number(value) or value<0 or value>2 or int(value)!=value:return false
	if not number(s.get("volume")) or s.volume<0 or s.volume>1:return false
	return number(s.get("sensitivity")) and s.sensitivity>=.25 and s.sensitivity<=2.5

func write(point:Vector2,yaw:float,pitch:float)->bool:
	var record={"v":1,"seq":seq+1,"meters":meters,"stamps":stamps,"settings":settings,"pose":[point.x,point.y,yaw,pitch]}
	if not valid(record):return false
	# 交替写两份。即使写入中断，也保留上一次完整记录。
	var slot=SLOTS[(seq+1)%2]
	var f=FileAccess.open(slot,FileAccess.WRITE)
	if not f:return false
	var s=JSON.stringify(record,"",true,true)
	var ok=f.store_string(s)
	f.flush()
	f.close()
	if not ok or FileAccess.get_file_as_string(slot)!=s:return false
	seq+=1
	pose=record.pose
	return true

func capture(image:Image,spot:String,hour:String)->String:
	var date=Time.get_datetime_string_from_system(false,true).replace(":","-").replace(" ","_")
	var root="XN_%s_%s_%s"%[date,spot.validate_filename(),hour.validate_filename()]
	var file=root+".png"
	var i=1
	while FileAccess.file_exists(PHOTOS+file):
		file=root+"_%02d.png"%i
		i+=1
	if image==null or image.is_empty():return ""
	var temp=folder.path_join(file+".part")
	var bytes=image.save_png_to_buffer()
	if bytes.is_empty():return ""
	var f=FileAccess.open(temp,FileAccess.WRITE)
	if not f:return ""
	var ok=f.store_buffer(bytes)
	f.flush()
	f.close()
	if not ok or DirAccess.rename_absolute(temp,folder.path_join(file))!=OK:return ""
	files.insert(0,file)
	return file

func picture(file:String,thumb=true):
	if not files.has(file):return null
	if thumb and thumbnails.has(file):return thumbnails[file]
	var img=Image.new()
	if img.load(folder.path_join(file))!=OK:return null
	if thumb:
		img.resize(420,maxi(1,roundi(420.*img.get_height()/img.get_width())),Image.INTERPOLATE_BILINEAR)
	img.convert(Image.FORMAT_RGBA8)
	var texture=ImageTexture.create_from_image(img)
	if thumb:
		if thumbnails.size()>=18:thumbnails.erase(thumbnails.keys()[0])
		thumbnails[file]=texture
	return texture
