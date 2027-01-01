extends RefCounted
# Blender 的 (x,y) 在游戏平面上为 (x,-y)，长度单位为米。
const ORIGIN=Vector2(-400,-300)
const SIZE=Vector2i(1200,930)
const N=1200*930
const SPAWN=Vector2(-345,343)
var ground:PackedByteArray
var graph=AStarGrid2D.new()

func prepare():
	var packed=FileAccess.get_file_as_bytes("res://ground.bin")
	if packed.is_empty():return false
	ground=packed.decompress(33*N,FileAccess.COMPRESSION_ZSTD)
	if ground.size()!=33*N:return false
	graph.region=Rect2i(Vector2i.ZERO,SIZE)
	graph.offset=ORIGIN+Vector2(.5,.5)
	graph.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	graph.default_compute_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	graph.default_estimate_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	graph.update()
	for j in N:
		var weight=ground[N*32+j]
		if weight==0:
			graph.set_point_solid(Vector2i(j%1200,j/1200))
		elif weight>10:
			graph.set_point_weight_scale(Vector2i(j%1200,j/1200),weight*.1)
	ground.resize(32*N)
	return sample(SPAWN)!=0

func sample(p:Vector2)->int:
	var q=(p-ORIGIN)*4.
	if q.x<0 or q.y<0 or q.x>=4800 or q.y>=3720:return 0
	return ground.decode_u16((int(q.y)*4800+int(q.x))*2)

func height(p:Vector2)->float:
	return ((sample(p)&4095)-500)*.01

func step(a:Vector2,b:Vector2)->bool:
	var v=sample(b)
	if v==0 or absi((sample(a)&4095)-(v&4095))>41:return false
	if int((a.x+400)*4)!=int((b.x+400)*4) and int((a.y+300)*4)!=int((b.y+300)*4):
		if sample(Vector2(a.x,b.y))==0 or sample(Vector2(b.x,a.y))==0:return false
	return true

func slide(at:Vector2,delta:Vector2)->Vector2:
	var n=maxi(1,ceili(delta.length()/.10))
	var d=delta/float(n)
	for k in n:
		if step(at,at+d):
			at+=d
		elif d.x!=0 and step(at,at+Vector2(d.x,0)):
			at.x+=d.x
		elif d.y!=0 and step(at,at+Vector2(0,d.y)):
			at.y+=d.y
	return at

func clear(a:Vector2,b:Vector2,roads=false)->bool:
	var n=maxi(1,ceili(a.distance_to(b)/.108))
	var p=a
	for k in range(1,n+1):
		var q=a.lerp(b,float(k)/n)
		if not step(p,q) or roads and sample(q)>>12==1:return false
		p=q
	return true

func snap(p:Vector2,limit=9,must_walk=false)->Vector2:
	var base=Vector2i((p-ORIGIN).floor())
	var best=Vector2.INF
	var distance=INF
	for r in limit+1:
		for y in range(-r,r+1):
			for x in range(-r,r+1):
				if maxi(absi(x),absi(y))!=r:continue
				var id=base+Vector2i(x,y)
				if not graph.is_in_boundsv(id) or graph.is_point_solid(id):continue
				var dest=graph.get_point_position(id)
				var d=p.distance_to(dest)
				if d<distance and (not must_walk or clear(p,dest)):
					best=dest
					distance=d
		if distance<r+.5:break
	return best

func route(start:Vector2,goal:Vector2)->PackedVector2Array:
	var empty=PackedVector2Array()
	if not sample(start) or not sample(goal):return empty
	if start.distance_to(goal)<7 and clear(start,goal):
		return PackedVector2Array([goal])
	var a=snap(start,5,true)
	var b=snap(goal,5,true)
	if not a.is_finite() or not b.is_finite():return empty
	var raw=graph.get_point_path(Vector2i(a-ORIGIN),Vector2i(b-ORIGIN))
	if raw.is_empty():return empty
	raw.append(goal)
	var at=start
	var path=PackedVector2Array()
	var i=0
	while i<raw.size():
		var k=i
		var paved=sample(at)>>12!=1
		while k+1<raw.size() and k-i<18 and clear(at,raw[k+1],paved):
			k+=1
		if not clear(at,raw[k]):return empty
		at=raw[k]
		path.append(at)
		i=k+1
	return path
