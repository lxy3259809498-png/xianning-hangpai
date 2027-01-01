extends SceneTree

func 查字(path,text):
	var face=FontFile.new()
	assert(face.load_dynamic_font("C:/Windows/Fonts/"+path)==OK)
	var seen={}
	var missing=""
	for ch in text:
		var n=ch.unicode_at(0)
		if n>=0x3400 and n<=0x9fff and n not in seen:
			seen[n]=true
			if not face.has_char(n):missing+=ch
	print(path," 汉字 ",seen.size()," 缺失 ",missing.length()," ",missing)
	assert(seen.size()>0 and missing.is_empty())

func _initialize():
	var sources=["res://../model.py","res://../edit.gd","res://../分镜.py"]
	for p in DirAccess.get_files_at("res://"):
		if p.ends_with(".gd"):sources.append("res://"+p)
	var text="用blender建模 地址是湖北商贸学院咸宁校区 要求真实"
	for p in sources:
		var src=FileAccess.get_file_as_string(p)
		assert(not src.is_empty())
		text+=src
	for p in ["msyh.ttc","msyhbd.ttc"]:查字(p,text)
	查字("simkai.ttf","咸宁散步湖北商贸学院咸宁校区")
	查字("NotoSerifSC-VF.ttf","湖北商贸学院咸宁校区")
	print("中文字形通过")
	quit()
