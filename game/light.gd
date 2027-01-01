extends Node3D

const HOURS=["晴昼","金色时分","蓝调夜幕"]
var sun=DirectionalLight3D.new()
var air=Environment.new()
var hour=0
var quality=1
var lanterns=[]

func _ready():
	var env=WorldEnvironment.new()
	env.environment=air
	var panorama=PanoramaSkyMaterial.new()
	panorama.panorama=load("res://assets/kloofendal_48d_partly_cloudy_puresky_4k.hdr")
	air.background_mode=Environment.BG_SKY
	air.sky=Sky.new()
	air.sky.sky_material=panorama
	air.sky.radiance_size=Sky.RADIANCE_SIZE_256
	air.sky_rotation=Vector3(0,1.05,0)
	air.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	air.ambient_light_sky_contribution=0
	air.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	air.tonemap_mode=Environment.TONE_MAPPER_ACES
	air.tonemap_white=5.0
	air.fog_enabled=true
	air.fog_sky_affect=.14
	air.fog_sun_scatter=.125
	air.ssao_radius=2.1
	air.ssao_intensity=3.4
	air.ssao_power=1.58
	air.ssao_detail=.64
	air.adjustment_enabled=true
	air.adjustment_saturation=1.09
	air.adjustment_contrast=1.035
	air.glow_enabled=true
	air.glow_intensity=.39
	air.glow_hdr_threshold=1.31
	add_child(env)
	sun.shadow_enabled=true
	sun.directional_shadow_blend_splits=true
	sun.directional_shadow_split_1=.08
	sun.directional_shadow_split_2=.235
	sun.directional_shadow_split_3=.50
	sun.shadow_bias=.032
	sun.shadow_normal_bias=1.28
	sun.shadow_blur=1.28
	add_child(sun)
	for p in [Vector3(80,12,120.9),Vector3(89,12.5,120.9),Vector3(99,12,116),Vector3(99,12,126),Vector3(106.7,12.4,85),Vector3(95,12.5,85),Vector3(127,12,84),Vector3(136,12,84),Vector3(-320,6,338),Vector3(-286,5,343),Vector3(-180,15,151),Vector3(-2,13,348),Vector3(85,16,-6),
		Vector3(-178,13.9,341),Vector3(-183.5,13.7,339),Vector3(123,16.6,44),Vector3(165,16,-7),
		Vector3(99,19,-123),Vector3(144,15.5,-90),Vector3(153,15.6,-92),Vector3(162,15.5,-90),Vector3(139,15.4,-81),
		Vector3(144,18.8,-164),Vector3(153,18.8,-164),Vector3(162,18.8,-164),Vector3(210,16,-98),Vector3(325,17,-99)]:
		var light=OmniLight3D.new()
		light.position=p
		light.light_color=Color("ffdb9c")
		light.omni_range=10.0
		light.omni_attenuation=1.24
		light.distance_fade_enabled=true
		light.distance_fade_begin=120.
		light.distance_fade_length=55.
		add_child(light)
		lanterns.append(light)
	set_hour(hour)
	detail(quality)

func set_hour(value):
	hour=value
	var b=[0.,.18,1.][hour]
	sun.rotation_degrees=[Vector3(-46,-58,0),Vector3(-16,-109,0),Vector3(-29,42,0)][hour]
	sun.light_color=[Color("fff1d9"),Color("ffb56c"),Color("93bcff")][hour]
	sun.light_energy=[2.06,2.8,.45][hour]
	air.ambient_light_color=[Color("d6e7ff"),Color("e1d8ef"),Color("9cb7ee")][hour]
	air.ambient_light_energy=[.61,.48,.29][hour]
	air.background_energy_multiplier=[.66,.34,.063][hour]
	air.fog_light_color=[Color("c0d5e7"),Color("e2ad8d"),Color("395276")][hour]
	air.fog_density=[.00065,.00120,.00275][hour]
	air.tonemap_exposure=[.91,1.06,1.16][hour]
	RenderingServer.global_shader_parameter_set("twilight",b)
	for i in lanterns.size():
		lanterns[i].light_energy=(.9 if i<4 else 0.)+b*4.45

func detail(value):
	quality=value
	get_viewport().scaling_3d_scale=[.78,1.,1.][value]
	get_viewport().msaa_3d=Viewport.MSAA_2X if value==2 else Viewport.MSAA_DISABLED
	air.ssao_enabled=value>0
	air.glow_enabled=value>0
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS if value==0 else DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance=[75.,151.,220.][value]
