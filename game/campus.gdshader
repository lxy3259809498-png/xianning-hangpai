shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

global uniform float twilight;
uniform sampler2D tile : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform vec3 tone;
uniform vec3 tint = vec3(1.0);
uniform float weight;
uniform float rough;
uniform float metal;
uniform float glow;
uniform float depth;
uniform int kind; // 1 树叶，2 镀膜窗，3 湖面，4 瀑布，5 草
varying vec3 pos;

float rand(vec2 p) {
    vec3 a = fract(p.xyx * vec3(.1031,.11369,.13787));
    a += dot(a, a.yzx + 19.19);
    return fract((a.x + a.y) * a.z);
}
void vertex() {
    pos = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
    if (kind == 1) {
        float gust = sin(TIME*1.56 + pos.x*.7 + pos.z*.93);
        VERTEX.x += .0045*gust + .0028*sin(pos.y*4.7+TIME*3.);
        VERTEX.z += .003*sin(pos.x+TIME*1.45);
    }
}
void fragment() {
    vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL);
    vec3 c = tone;
    if (weight > 0.) {
        vec3 albedo = texture(tile,UV).rgb * tint;
        if(kind==5) {
            vec2 large=UV*.197;
            albedo = mix(albedo,texture(tile,mat2(vec2(.8,.6),vec2(-.6,.8))*large).rgb*tint,.20);
            albedo *= .96+.065*sin(pos.x*.41+sin(pos.z*.85))+.045*cos(pos.z*.2);
        }
        c = mix(c,clamp(albedo,0.,1.),weight);
        float h = dot(albedo,vec3(.27,.6,.13))*depth;
        vec3 x=dFdx(VERTEX),y=dFdy(VERTEX),a=cross(y,n),b=cross(n,x);
        float d=dot(x,a);
        vec3 gradient=(dFdx(h)*a+dFdy(h)*b)*sign(d);
        n=normalize(n-gradient/max(abs(d),.000001)*exp(-.04*length(VERTEX)));
    }
    vec3 e = c * glow * (.55 + twilight*.65);
    if(kind==1) {
        n=normalize(n+mat3(VIEW_MATRIX)*vec3(0,.77,0));
        c*=.83+.35*rand(floor(MODEL_MATRIX[3].xz*2.));
        e+=c*.106;
    }
    if (kind==2) {
        vec3 wn=mat3(INV_VIEW_MATRIX)*n;
        vec2 pane = floor(vec2((abs(wn.x)>abs(wn.z)?pos.z:pos.x)/3.43, pos.y/3.69));
        float lit=rand(pane);
        c*=.73+lit*.33;
        e+=vec3(1.,.56,.242)*twilight*smoothstep(.637,.681,lit)*(.55+1.1*rand(pane.yx));
    }
    if (kind==3 || kind==4) {
        vec2 p=kind==3?pos.xz:vec2(pos.z,pos.y+TIME*3.2);
        float r=sin(p.y*14.+TIME*1.9+sin(p.x*3.));
        float s=cos(p.x*5.-p.y*22.-TIME*2.2);
        float low=sin(2.*p.x+TIME)*cos(3.*p.y-TIME*.78);
        vec3 delta=vec3(.025*(r+s)+.04*low,0.,.055*r+.045*s);
        if(kind==4)delta=delta.yzx;
        n=normalize(n+mat3(VIEW_MATRIX)*delta);
        c*=.98+.17*low+.095*r;
        e+=c*.12;
    }
    NORMAL=n;
    METALLIC=metal;
    ROUGHNESS=rough;
    ALBEDO=c;
    EMISSION=e;
}
