extends SceneTree
const Paths=preload("res://paths.gd")
const Spots=preload("res://places.gd")
var g=Paths.new()
var fail=0

func _initialize():
	var t=Time.get_ticks_msec()
	assert(g.prepare())
	print("Navigation ready in ",Time.get_ticks_msec()-t," ms")
	var checked=0
	for place in Spots.ALL:
		for pair in [[Paths.SPAWN,place[1]],[place[1],Paths.SPAWN]]:
			var route=g.route(pair[0],pair[1])
			for stride in [5.46/60.,8.25/60.]:
				var at=pair[0]
				for dest in route:
					for k in 1000:
						if at.distance_to(dest)<.008:break
						var next=g.slide(at,(dest-at).limit_length(stride))
						if next.distance_to(at)<.00001:break
						at=next
					if at.distance_to(dest)>.01:break
				if route.is_empty() or at.distance_to(pair[1])>.02:
					print("FAIL ",place[0]," goal ",pair[1]," stopped ",at," stride ",stride," points ",route.size())
					fail+=1
				checked+=1
	print("ROUTES ",checked-fail,"/",checked," (",Spots.ALL.size()," places, both directions and normal/sprint guidance)")
	quit(fail)
