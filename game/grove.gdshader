shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha, diffuse_lambert_wrap, specular_disabled;
uniform sampler2D side : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D crown : source_color, filter_linear_mipmap, repeat_disable;
varying flat float aerial;
varying flat float tone;
varying vec2 local;

void vertex(){
    vec3 center=MODEL_MATRIX[3].xyz;
    vec3 eye=normalize(INV_VIEW_MATRIX[3].xyz-center);
    vec3 across=normalize(INV_VIEW_MATRIX[0].xyz);
    vec3 up=normalize(INV_VIEW_MATRIX[1].xyz);
    vec2 size=vec2(length(MODEL_MATRIX[0].xyz),length(MODEL_MATRIX[1].xyz));
    aerial=step(.70,abs(eye.y));
    local=UV;
    tone=INSTANCE_CUSTOM.z;
    UV=(clamp(UV,.002,.998)+INSTANCE_CUSTOM.xy)/vec2(4.,3.);
    vec2 q=VERTEX.xy;
    q.x+=.004*sin(TIME*1.64+center.x*.7+center.z*.9)*(q.y+.52);
    vec3 point=center+across*q.x*size.x+up*q.y*mix(size.y,size.x,aerial);
    POSITION=PROJECTION_MATRIX*VIEW_MATRIX*vec4(point,1.);
    NORMAL=(vec4(0.,1.,0.,0.)*MODEL_MATRIX).xyz;
}
void fragment(){
    vec4 rgba=aerial>.5?texture(crown,UV):texture(side,UV);
    vec3 normal=mat3(VIEW_MATRIX)*vec3(0.,.9,0.)+vec3((local.x-.5)*.98,(.5-local.y)*.91,.35);
    NORMAL=normalize(normal);
    ALBEDO=rgba.rgb*tone;
    ROUGHNESS=.94;
    ALPHA=rgba.a;
    ALPHA_SCISSOR_THRESHOLD=.315;
}
