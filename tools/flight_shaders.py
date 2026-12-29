# SPDX-License-Identifier: MIT
"""Aerial surface and light passes for the optional OpenGL preview renderer."""

COMMON = """
#version 330
in vec3 point;
uniform sampler2D matrices;
uniform int startAt;
uniform mat4 camera;
vec3 instance(out mat3 basis) {
    int n = startAt + gl_InstanceID;
    ivec2 ij = ivec2((n % 128)*3, n/128);
    vec4 a = texelFetch(matrices, ij, 0);
    vec4 b = texelFetchOffset(matrices, ij, 0, ivec2(1,0));
    vec4 c = texelFetchOffset(matrices, ij, 0, ivec2(2,0));
    basis = transpose(mat3(a.xyz,b.xyz,c.xyz));
    return basis * point + vec3(a.w,b.w,c.w);
}
"""

SHADOW = COMMON + """
void main() {
    mat3 basis;
    vec3 p=instance(basis);
    gl_Position=camera*vec4(p,1.);
}
"""

DEPTH = """#version 330
void main(){}
"""

VERTEX = COMMON + """
in vec4 paint;
in vec4 direction;
out vec3 site;
out vec3 normal;
flat out vec4 finish;
void main(){
    mat3 basis;
    site=instance(basis);
    gl_Position=camera*vec4(site,1.);
    vec3 d = direction.xyz * 255.-128.;
    vec3 inv = 1./max(vec3(.00001),vec3(dot(basis[0],basis[0]),dot(basis[1],basis[1]),dot(basis[2],basis[2])));
    normal=normalize(basis*(d*inv));
    finish=paint;
}
"""

MIRROR = """#version 330
in vec3 site;
in vec3 normal;
flat in vec4 finish;
uniform vec3 eye;
uniform vec3 sun;
out vec4 outColor;
void main(){
    int tag=int(255.*finish.a+.5);
    if(site.z<.048||tag==1) discard;
    vec3 n=normalize(normal);
    float key=.47+.54*max(0.,dot(n,sun));
    float d=distance(eye*vec3(1.,1.,-1.),site);
    vec3 c=finish.rgb*sqrt(key);
    if(tag==5)c*=vec3(.73,.83,.84);
    outColor=vec4(mix(c,vec3(.68,.797,.904),smoothstep(20.,720.,d)),1.);
}
"""

SURFACE = """#version 330
uniform mat4 sunlight;
uniform mat4 overhead;
uniform sampler2DShadow sunMap;
uniform sampler2D heights;
uniform sampler2D grain;
uniform sampler2D mirrorMap;
uniform vec2 pixel;
uniform vec3 sun;
uniform vec3 eye;
uniform float moment;
uniform float farMist;
in vec3 site;
in vec3 normal;
flat in vec4 finish;
out vec4 outColor;

vec3 air(vec3 d){
    vec3 haze = mix(vec3(.754,.837,.924),vec3(.23,.512,.785),smoothstep(.0,.58,d.z));
    float lobe = pow(max(.0,dot(sun,d)),5.);
    return haze+vec3(.293,.192,.108)*lobe;
}

float cloud(vec2 xy){
    return texture(grain,xy*.000451).r*.6+texture(grain,xy*.001135).g*.4;
}

float keylight(vec3 p,vec3 n,float nl){
    vec3 uv=(sunlight*vec4(p+n*.114+sun*(.064+.08*(1.-nl)),1.)).xyz*.5+.5;
    vec2 size=1./vec2(textureSize(sunMap,0));
    float k=texture(sunMap,uv+vec3(size*vec2(-.64,.24),0.))+
            texture(sunMap,uv+vec3(size*vec2(.53,-.39),0.))+
            texture(sunMap,uv+vec3(size*vec2(-.36,-.66),0.))+
            texture(sunMap,uv+vec3(size*vec2(.32,.71),0.));
    return .25*k;
}

float contact(vec3 q){
    vec2 st=(overhead*vec4(q,1.)).xy*.5+.5;
    float a=112.-128.*textureLod(heights,st,1.35).x-q.z;
    float b=112.-128.*textureLod(heights,st,3.27).x-q.z;
    float c=112.-128.*textureLod(heights,st,5.).x-q.z;
    return 1.-.18*smoothstep(.06,.98,a)-.23*smoothstep(.23,3.77,b)-.19*smoothstep(.58,7.8,c);
}

vec3 display(vec3 x){
    x=max(x,vec3(0.));
    vec3 y = (x*(2.15*x+.065))/(x*(2.04*x+.61)+.103);
    return pow(clamp(y,0.,1.),vec3(.454545));
}

void main(){
    vec3 view=eye-site;
    float dist=length(view);
    view/=dist;
    vec3 n=normalize(normal);
    if(dot(n,view)<0.) n=-n;
    int k=int(finish.a*255.+.5);
    vec3 albedo=finish.rgb*finish.rgb;
    vec2 uv=site.xy+vec2(.25,.61)*site.z;
    vec3 detail=texture(grain,uv*.041).rgb-.5;
    if(k==3 || k==4){
        float h=texture(grain,uv*.00367).r-.5;
        if(k==4)albedo=mix(vec3(.028,.082,.047),vec3(.187,.248,.091),clamp(.445+h*1.52+(cloud(uv)-.5)*1.7,.0,1.));
        albedo*=vec3(.765,.813,.823);
        albedo*=1.+detail.r*.35+detail.g*.284+detail.b*.26;
    }
    if(k==6||k==8) albedo*=1.+dot(detail,vec3(.05,.074,.176));
    if(k==5){
        albedo*=mix(vec3(.598,.68,.69),vec3(.84,.788,.766),smoothstep(.24,.71,cloud(uv)));
        albedo*=1.+dot(detail,vec3(.36,.65,.91));
        n=normalize(n*.78+vec3(0.,0.,.48)+detail*.91);
    }
    float nl=max(.0,dot(n,sun));
    float sh=keylight(site,n,nl);
    float ao=contact(site+n*.27);
    float broad=clamp(1.+.84*(cloud(site.xy)-.52),.62,1.19);
    vec3 bounce = mix(vec3(.228,.207,.161),vec3(.299,.395,.554),.5+.5*n.z);
    vec3 beam=vec3(1.49,1.287,.965)*broad;
    vec3 halfV=normalize(sun+view);
    float spec=pow(max(dot(n,halfV),0.),31.);
    float rim=pow(1.-max(dot(n,view),0.),4.);
    vec3 color=albedo*(bounce*ao+beam*(sh*nl)) + .018*beam*spec*sh;
    vec3 reflected=vec3(0.);
    float coverage=0.;
    vec2 frame=gl_FragCoord.xy*pixel;
    if(k==5){
        float back=clamp(.38-dot(view,sun)*.34,0.,1.);
        color=albedo*(bounce*ao+beam*(sh*(nl*.72+.219)+.055*back)) + rim*.026*beam*sh;
    }else if(k==2){
        float cloudReflection=texture(grain,uv*.001+view.xy*.023).r;
        vec3 refl=vec3(.164,.30,.421)*(.46+.36*cloudReflection+rim);
        color=.33*color+albedo*.39+refl*(.072+.12*sh+rim*.54)*ao+beam*sh*pow(max(dot(halfV,n),0.),108.)*.43;
    }else if(k==1){
        vec3 wave=texture(grain,site.xy*vec2(.013,.037)+vec2(moment*.0011,0.)).rgb-.5;
        vec3 wr=normalize(vec3(wave.rg*.097+detail.rg*.052,1.));
        vec3 ray=reflect(-view,wr);
        float glint=pow(max(.0,dot(ray,sun)),280.);
        color=mix(vec3(.013,.081,.082),vec3(.053,.205,.194),rim+wave.r*.43+.21);
        color*=(.62+.43*sh)*(.35+.65*ao);
        color+=beam*glint*sh*1.28;
        vec2 distortion=(wave.rg+detail.rg*.64)*vec2(.006,.024)*min(1.,205./dist);
        reflected=texture(mirrorMap,frame+distortion).rgb*vec3(.765,.86,.94);
        coverage=clamp(.212+rim*.63+.18*(1.-view.z)-glint,.0,.864);
    }else if(k==9){
        color+=.183*spec*sh+rim*.13;
    }else if(k==10){
        color+=.79*albedo;
    }
    float golden=smoothstep(74.,100.,moment);
    color*=vec3(1.008,.99,.975)+golden*vec3(.084,.017,-.049);
    float fog=1.-exp(-pow(max(.0,dist-32.)/farMist,1.62));
    vec3 haze=air(-view)+golden*vec3(.074,.026,-.037);
    vec3 outc=mix(display(color*.771),reflected,coverage);
    outc=mix(outc,haze,fog);
    outc*=1.-.17*dot(frame-.5,frame-.5);
    outColor=vec4(outc,1.);
}
"""

TRIANGLE = """#version 330
out vec2 uv;
void main(){
    vec2 v=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
    gl_Position=vec4(v,.999999,1.);
    uv=.5+.5*v;
}
"""

SKY = """#version 330
in vec2 uv;
uniform mat3 screenRay;
uniform vec3 sun;
uniform float moment;
out vec4 color;
void main(){
    vec3 d=normalize(screenRay*vec3(2.*uv-1.,1.));
    vec3 haze=mix(vec3(.754,.837,.924),vec3(.23,.512,.785),smoothstep(.0,.58,d.z));
    float lobe=pow(max(.0,dot(sun,d)),5.);
    color=vec4(haze+vec3(.293,.192,.108)*lobe+smoothstep(74.,100.,moment)*vec3(.074,.026,-.037),1.);
    color.rgb*=1.-.17*dot(uv-.5,uv-.5);
}
"""
