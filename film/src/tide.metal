#include <metal_stdlib>
using namespace metal;
constant float A=1.77777778;
constant float2 center=float2(.5,.505);
constant float2 aspect=float2(A,1);
constant float2 size=float2(1920,1080);
constant float pi=3.141592654;
constexpr sampler edge(coord::normalized,address::clamp_to_edge,filter::linear);
constexpr sampler decal(coord::normalized,address::clamp_to_zero,filter::linear);
inline float sq(float x){return x*x;}
inline float gauss(float x){return exp(-x*x);}
inline float norm2(float2 p){return dot(p,p);}
inline float luminance(float3 p){return dot(p,float3(.2126,.7152,.0722));}
float hash(float2 p) {
    float3 q=fract(p.xyx*float3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float noise(float2 p){
    float2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);
    return mix(mix(hash(i),hash(i+float2(1,0)),u.x),mix(hash(i+float2(0,1)),hash(i+1),u.x),u.y);
}
float fbm(float2 p,int oct=5){
    const float2x2 rot=float2x2(1.56,1.21,-1.21,1.56);
    float a=0.54,value=0;
    for(int j=0;j<oct;j++){value+=noise(p)*a;p=rot*p+23.86;a*=0.474;}
    return value;
}
// Surface focus of two crossing trains of capillary ripples.
float caustic(float2 p,float t){
    float2 q=p;
    q+=float2(sin(p.y*1.57+t*2.4),cos(p.x*1.37-t*1.6))*.57;
    q+=float2(sin(q.y*2.26-t),cos(q.x*1.71+t*1.57))*.31;
    float a=sin(3.37*q.x+q.y+sin(q.y*2.2+t*.76));
    float b=cos(3.21*q.y-q.x+t*1.34);
    return pow(saturate(1.-.77*abs(a-b*.65)),7.);
}
float2 seafield(float2 q,float t){
    float2 r=q*float2(19,188);
    float2 a=float2(noise(r+float2(2.4,-4.3)*t),noise(r*.61+float2(-1.2,-1.8)*t));
    float2 b=float2(noise(2.1*r-float2(1.3,3.3)*t),noise(r*2.3+float2(-2.5,-2.1)*t));
    return (a-.5)*1.5+(b-.5)*.56;
}
float3 glare(float2 p,float3 color,float strength){
    float d=length(p);
    float b=.036/(.036+d*4.)+gauss(d/.077)*.174+gauss(d/.028)*.36+gauss(d/.0105)*.76;
    b+=gauss(p.x/.126)*gauss(p.y/.0026)*.31;
    return color*strength*b;
}
float3 relief(float2 p,float u){
    // A moving hand-coloured section of the island. Each stratum follows its own contour.
    float2 q=p*aspect;
    float2 grain=q*540;
    float g=hash(floor(grain*2))-.5;
    float fiber=noise(grain*float2(.15,.7))-.5;
    float2 b=float2(q.x*3+u*.18,q.y*9-.26*u);
    float depth=p.y-.505-.150*sq(2*p.x-1);
    float edge1=abs(depth);
    depth+=(fbm(b+9.5)-.51)*(.01+smoothstep(0.,.35,edge1)*.24);
    float z=depth*16.55;
    float3 c=float3(.939,.854,.69)+.075*float3(.73,.85,.83)*fbm(q*8.)+fiber*.034;
    float3 printColor=float3(.046,.126,.167);
    if(depth>0){
        float f=fbm(float2(q.x*4,z*2))*1.5;
        float h=fract(z);
        if(z<.18 || (z>.88 && z<1.12)) c=printColor;
        else if(z<.87)c=float3(.853,.26,.088);
        else if(z<2.1)c=mix(float3(.945,.682,.328),float3(.817,.31,.106),saturate(f-.25));
        else if(z<3.5)c=c*.88;
        else if(z<5.35)c=mix(printColor,float3(.142,.45,.426),saturate(f-.32));
        else c=mix(float3(.76,.228,.086),float3(.39,.119,.036),saturate(f-.27));
        float stroke=1-smoothstep(.013,.045,min(h,1-h));
        float hatch=1-smoothstep(.016,.092,abs(fract(q.x*99-z*.88)-.5));
        float speck=smoothstep(.81,.95,noise(floor(grain*.6)));
        c=mix(c,printColor,saturate(stroke+hatch*.49+speck*.74));
        c+=g*.099;
    }
    float wave=1.-smoothstep(.0015,.0055,abs(depth));
    c=mix(c,printColor,wave);
    return c+g*.062;
}
struct Vert { float4 pos,col,item; };
struct Vary { float4 position [[position]];float2 q;float4 col;float4 item; };
vertex Vary vertexMain(uint id [[vertex_id]],const device Vert *mesh [[buffer(0)]]){
    Vert a=mesh[id];Vary o;
    o.position=float4(a.pos.xy/size*float2(2,-2)+float2(-1,1),0,1);
    o.q=a.pos.zw;o.col=a.col;o.item=a.item;return o;
}
fragment float4 sprite(Vary in [[stage_in]]){
    int kind=int(in.item.x+.5);float2 p=in.q;
    float4 col=in.col;float r=length(p);
    if(kind==0)col.w*=gauss(r*1.97)*(1.-smoothstep(.75,1.,r));
    if(kind==1)col.w*=(1.-smoothstep(.23,1.,r))*(1.-.3*p.x);
    if(kind==2){
        float sh=1.-smoothstep(.55,1.,r);
        float gl=gauss(length(p-float2(.22,-.34))*3.7);
        float rim=gauss((r-.65)*4);
        col.w*=sh*(.43+.28*rim+.5*gl);
        col.rgb*=.79+.32*rim+.59*gl;
    }
    if(kind==4){
        // Perspective foreshortening of the outer primaries as the wing folds.
        float wing=in.item.y, span=in.item.z;
        float x=abs(p.x), y=p.y;
        bool flip=in.item.w>.5;
        if(flip)y=-y,wing=-wing;
        float width=(p.x<0 ? .97:span)*(1.-.155*wing*wing);
        float xw=x/width;
        float joint=-.295*sin(xw*2.99)+wing*(xw*.618);
        joint+=.11*smoothstep(.62,.92,xw);
        float distance=abs(y-joint);
        float wide=.13*(1.-xw)*.65+.035*(1.-xw*xw);
        float a=(1.-smoothstep(wide*.66,wide+.062,distance))*(1.-smoothstep(.85,1.,xw));
        float b=1.-smoothstep(.75,1.16,length(float2(x/.122,(y-.023)/.15)));
        col.a*=max(a,b);
    }
    return col;
}
// Image plates are rigid. Sea highlights and caustics follow a moving normal
// field. Specular, airborne and refracted layers have separate clocks.
float3 seaShade(float3 col,float2 q,float t,float w,float glow) {
    float2 n=seafield(q,t);
    float sh=n.x*.054+n.y*.045;
    float hit=pow(saturate((n.y*.735+n.x*.45)+.12),6.);
    float l=luminance(col);
    return col*(1.+sh*w)+float3(1.,.94,.79)*(w*(hit*.48+smoothstep(.61,.97,l)*sh*2.5)*glow);
}
float3 rdrop(float3 c,float2 p,float t,float2 origin,float opacity){
    float2 d=(p-origin)*float2(1,2.76);
    float r=length(d)+.0011*(noise(p*float2(19.,68.))-.5);
    float rad=0.113*t;
    float delta=r-rad;
    float wave=gauss(delta/(.017+.01*t))*sin(385.*delta-7*t);
    float amp=opacity*smoothstep(0.,.25,t)*(1.-smoothstep(.29,2.07,t));
    float lambert=dot(normalize(d+float2(.00001)),float2(-.73,-.68));
    return c+amp*wave*lambert*float3(.082,.065,.057);
}
float3 vapor(float3 c,float2 p,float t,float strength){
    float2 q=float2(p.x*9,p.y*4.)+float2(-.55,1.87)*t;
    float swirl=fbm(q+float2(-.76,.23)*t)-.5;
    float s=fbm(q*1.93+4.1*swirl)-.4;
    float alpha=smoothstep(-.04,.38,s)*strength;
    return mix(c,float3(.908,.902,.85),alpha);
}
// Backlit breakers in the shallow plane behind the rock. A thin sheet rises
// under the impact, stretches and breaks into wind-driven ligaments. The
// near droplets are integrated separately and pass in front of this layer.
float3 breaker(float3 c,float2 p,float t,float drop) {
    float y=.505+4*drop*sq(p.x-.5)-p.y;
    if(y<-.017 || t>.88 || y>.385)return c;
    float x=(p.x-.41-.049*t-.025*y)/(1.+1.37*y)+.41;
    x+=.011*(noise(float2(p.x*32,y*24.-4.2*t))-.5);
    float edge=smoothstep(-.016,-.002,y)*smoothstep(.019,.196,c.g-c.r);
    float focus=gauss((x-.396)/.258);
    float life=t-.039-.099*noise(float2(x*14.3,5.17))-.078*(x-.51);
    if(life<.0)return c;
    float2 wall=float2(x*15.,y*11.2-5.97*life);
    float swirl=fbm(wall*1.65);
    float turbulent=fbm(wall*float2(5.5,3.33)+float2(1.09,-.84)*life+swirl*3.);
    float velocity=.412+(.786+.49*swirl+.72*(turbulent-.51))*focus;
    float dy=y-(velocity*life-2.60*life*life-.023);
    if(dy>.052)return c;
    float n=fbm(wall*float2(10.,7.4)+6.*swirl+3.3*turbulent);
    float thin=.373+.233*saturate((y+.03)*6.6)+.079*smoothstep(.32,.63,t);
    float cover=smoothstep(thin-.12,thin+.11,n*.74+.45*turbulent);
    cover*=1.-smoothstep(-.025,.027,dy-.101*(n-.51));
    float glint=smoothstep(.586,.78,n+.042*swirl);
    float3 water=mix(float3(.322,.665,.661),float3(1.012,1.047,1.018),smoothstep(.28,.805,n));
    water+=float3(.32,.322,.39)*glint;
    return mix(c,water,.84*edge*cover);
}
// LENS_GEOMETRY
kernel void scene(texture2d<float,access::sample> plate [[texture(0)]],
                  texture2d<float,access::write> dest [[texture(1)]],
                  texture2d<float,access::sample> parish [[texture(2)]],
                  constant float4 *par [[buffer(0)]],uint2 gid [[thread_position_in_grid]]){
    const float2 p=(float2(gid)+.5)/float2(dest.get_width(),dest.get_height());
    float4 a=par[0],tm=par[1];
    int n=int(tm.x);float t=tm.y,u=tm.z;
    if(n==18){dest.write(float4(relief(p,u),1),gid);return;}
    float2 q=a.xy+(p-center)/a.w;
    float2 sampleUV=q;
    float2 shutter=0.;
    float crest=a.y+4*a.z*sq(q.x-a.x);
    // An independently tracking camera with a level sea line on surfacing.
    if(n==5){
        float coast=smoothstep(.783,.841,q.y);
        float2 track=float2((u-.46)*.089,.004*sin(u*4.5-.55));
        sampleUV+=track*(1.-coast);
        shutter=float2(.089/23.,.018*cos(u*4.5-.55)/23.)*(1.-coast)*.44;
    }
    if(n==7){
        float mask=(1.-smoothstep(crest-.067,crest-.004,q.y))*(1.-smoothstep(.643,.715,q.x));
        sampleUV+=mask*float2(.068,-.036)*(u-.5)*smoothstep(.0,.061,q.y);
        shutter=mask*float2(.068,-.036)*smoothstep(.0,.061,q.y)*(.42/11.);
    }
    if(n==8) {
        // The rim spreads under its own initial momentum.
        float r=(u-.5)*.062;
        sampleUV.x+=r*(.5-q.x);
    }
    if(n==14)sampleUV.y+=.011*(u*u-.4);
    if(n==20 || n==35){
        // Follow the receding swash. The shore's foremost edge stays registered.
        sampleUV.y+=(n==20?.007:.0075)*(u-.5);
    }
    if(n==24){
        sampleUV.x+=.080*(u-.5);
        shutter.x=.080/11.*.353;
    }
    if(n==36 && q.y>.603){
        // Reflection: the time derivative of the two short crossing wave trains
        // perturbs only rays leaving the surface of the rock pool.
        const float margin=.611+.065*sq((q.x-.55)*2);
        float w=smoothstep(margin+.003,margin+.043,q.y)*(1.-smoothstep(.815,.919,abs(q.x-.5)*.3+q.y));
        float2 b=seafield(q*float2(1.2,1.18),t*.51);
        float2 slope=float2(.0027*b.x,.0018*b.y);
        float2 d=(p-float2(.846,.718))*float2(1.,2.76);
        float dd=length(d)-(t-.595)*.113;
        slope+=float2(.002,.003)*sin(dd*385-7*t)*gauss(dd/.026)*smoothstep(.61,.80,t)*(1.-smoothstep(.93,2.26,t));
        sampleUV+=w*slope;
    }
    float3 c=plate.sample(edge,sampleUV).rgb;
    if(dot(shutter,shutter)>1e-9){
        for(int i=1;i<=4;i++){
            float2 d=shutter*(i/9.);
            c+=plate.sample(edge,sampleUV+d).rgb+plate.sample(edge,sampleUV-d).rgb;
        }
        c/=9.;
    }
    float l=luminance(c);
    if(n==1){
        // Rotating lighthouse lamp, a cone of scattered light and its on-axis flash.
        float2 rel=(q-float2(.3329,.4289))*aspect;
        float az=-1.34+1.87*t;
        float sweep=sin(az);
        float scatter=gauss(az/.213);
        float range=abs(rel.x);
        float rise=rel.y+.025*range;
        float fog=.55+.57*fbm(q*float2(11,34)+float2(-.35*t,0));
        float mask=gauss(rise/(.006+.068*range));
        float reach=smoothstep(-.002,.025,rel.x*sweep)*exp(-range/(abs(sweep)*.66+.026));
        float3 amber=float3(1.,.772,.409);
        c+=amber*(.33*mask*reach*fog);
        c+=glare(rel,amber,.20+scatter*1.94);
        c+=float3(.069,.079,.094)*gauss((q.y-.717)/.085)*fbm(q*float2(6,22)-float2(.48*t,0));
        if(q.y>.88)c=seaShade(c,q,t,smoothstep(.878,.918,q.y),.54);
    }else if(n==2){
        float f=fbm(q*float2(8.0,12)+float2(-.62,1.56)*t);
        float heat=saturate((c.r-c.g*.57-c.b*.55-.12)*2.);
        float path=.4+.6*gauss((q.x-.11-u*.82)/.31);
        c*=1.+heat*(.58*(f-.44)+.28*path);
        c+=float3(.86,.219,.023)*heat*(f-.26)*path;
        float smoky=gauss((q.y-crest+.041)/.125);
        c+=float3(.34,.092,.013)*smoky*(f*f*1.63)*path;
    }else if(n==3){
        c=breaker(c,p,t,a.z/a.w);
        float shine=gauss((p.x-.16-u*.84)/.30);
        c+=.29*float3(1,.85,.63)*smoothstep(.46,.91,l)*shine;
        float haze=smoothstep(.080,.251,t)*(1.-smoothstep(.32,.98,t));
        float wind=gauss((p.x-.394-.123*t)/.288);
        c=vapor(c,p,t*1.66,(.14+.61*wind)*haze*gauss((p.y-.414)/.167));
    }else if(n==4){
        float f=caustic(q*float2(4,4.5),t);
        float shaft=fbm(float2(p.x*14.-p.y*5.6+.46*t,p.y*.91-t*.14),4);
        float key=smoothstep(.11,.47,c.r-c.b*.48);
        c*=1.+.39*(shaft-.52)+key*(.29*f-.08);
        c+=float3(.24,.65,.76)*.25*pow(saturate(shaft),3.);
        // The wet-port plate is already exposed with a 81-degree shutter in Blender.
        float4 school=parish.sample(edge,p);
        float3 silver=school.rgb*float3(.83,.944,.97);
        silver*=.91+.34*shaft+.19*f;
        float trans=.782-.218*smoothstep(.5,.86,p.x);
        c=c*(1.-trans*school.a)+silver*trans;
    }else if(n==5){
        c=seaShade(c,q,t,smoothstep(.77,.85,q.y),1.);
        float h=gauss((p.x-.18-.385*u)/.198);
        c+=float3(.34,.22,.15)*smoothstep(.3,.79,l)*h*gauss((q.y-.52)/.126);
        float f=fbm(float2(q.x*41,q.y*8.-t*1.53),3);
        c+=float3(.14,.15,.16)*(f-.35)*gauss((q.y-.655)/.116)*smoothstep(.13,.48,l);
        float veil=gauss((p.x+.018-pow(max(.54-p.y,0.),1.24)*.31)/.109)*gauss((p.y-.366)/.23);
        c=vapor(c,p,t,.66*veil*(1.-.6*u));
    }else if(n==6){
        // Two-stage inking of the hand-pulled print, without deforming the paper.
        float z=.015+.077*q.x-.023*q.y+.113*(fbm(q*32)-.5)-.612*u;
        float dip=1.-smoothstep(-.06,.067,z);
        float red=saturate((c.r-c.g)*2.);
        float dark=(1.-smoothstep(.42,.76,l));
        c=mix(c,mix(c,float3(.99,.865,.69),red*.62+.18*(1.-red)),(1.-dip)*dark);
        c+=float3(.04,.019,.011)*gauss(z/.08);
    }else if(n==7){
        float water=(1.-smoothstep(crest-.08,crest,q.y))*(1.-smoothstep(.7,.8,q.x));
        c=seaShade(c,q,t,water,1.);
        c+=float3(.21,.19,.164)*smoothstep(.47,.9,l)*gauss((q.x-.67+.35*u)/.14);
    }else if(n==8){
        c=seaShade(c,q,t,1.-smoothstep(crest-.09,crest+.01,q.y),.93);
        c+=float3(.158,.081,.023)*gauss((q.y-crest)/.027)*gauss((q.x-.15-.74*u)/.19);
    }else if(n==9){
        float cloud=fbm(q*4.+float2(-.49*u,0.),3);
        c*=1.-.29*smoothstep(.5,.74,cloud);
    }else if(n==10){
        c=bellExposure(c,q,t);
    }else if(n==11){
        c+=glare((q-float2(.155,.108))*aspect,float3(1.,.71,.33),.12+.62*u);
        c*=1.+(fbm(q*8-float2(t*.94,.27*t),3)-.5)*.23;
    }else if(n==12){
        c=dew(parish,plate,c,q,a,u,t);
    }else if(n==14||n==15){
        float ramp=.56+.43*(n==14? u:1.-u);
        float m=gauss((p.x-.249-.16*u)/.207)+.68*gauss((p.x-.802)/.139);
        c=vapor(c,p,t+.16,.55*ramp*m*gauss((p.y-.334)/.287));
    }else if(n==16){
        c=seaShade(c,q,t,smoothstep(.893,.933,q.y),.922);
        c+=float3(1.,.87,.68)*.124*gauss((q.x-.224-.28*u)/.26)*smoothstep(.53,.96,l);
    }else if(n==17||n==19||n==21||n==22||n==25||n==29||n==31||n==34){
        float x=.2+.57*u;
        float g=.5+.55*sin(3.24*u);
        float f=gauss((q.x-x)/.165)*smoothstep(.23,.85,l);
        float w=n==31 ? .43:(n==22?.16:.19);
        if(n==22)c*=.965;
        c+=float3(1.0,.874,.648)*w*f*g;
        if(n==31)c+=glare((q-float2(.40+.14*u,.605))*aspect,float3(1.,.744,.326),1.43*g);
        if(n==34)c*=.85+.15*g;
    }else if(n==20||n==35){
        float dy=q.y-crest;
        float2 st=q*float2(67.,102.);
        float f=fbm(st+float2(-.42,5)*t);
        float wind=fbm(float2(q.x*24.,dy*29.+2.73*t));
        float foam=fbm(float2(q.x*108.,dy*124.+12.4*t)+3.*wind);
        float lace=smoothstep(.535,.686,foam)*smoothstep(.262,.68,wind);
        float water=smoothstep(-.022,.058,dy);
        float glint=caustic(q*float2(14,7),t);
        if(n==20){
            c*=1.+water*.121*(f-.47);
            c+=float3(.73,.93,.96)*.133*glint*water;
            c+=float3(.22,.24,.23)*smoothstep(.75,.96,c.b)*water*(.2+f);
            c=mix(c,float3(.964,1.,1.),lace*water*gauss((dy-.076)/.092)*.66);
        }else{
            float impulse=pow(saturate(1.37*f),4);
            c*=.65+.4*impulse+.41*gauss((u-.66)/.28);
            c+=float3(.034,.62,.95)*impulse*gauss(dy/.081)*(.69+.27*sin(p.x*9.-u*14.));
            c+=float3(.129,.62,.84)*lace*water*gauss((dy-.052)/.152);
            float star=pow(saturate(hash(floor(p*float2(812,467)))),177.);
            c+=float3(.4,.95,1.36)*star*impulse*gauss((dy-.01)/.13);
        }
    }else if(n==23){
        c=seaShade(c,q,t,smoothstep(.488,.555,q.y),.52);
        c+=float3(.82,.59,.33)*.09*gauss((q.x-.2-.14*u)/.31);
    }else if(n==24){
        float ca=caustic(q*5.,t*.92);
        float spec=gauss((p.x-.14-.756*u)/.176);
        c+=float3(.91,.99,1.)*smoothstep(.13,.78,l)*(.012+ca*.27+spec*.166);
    }else if(n==26){
        float b=(1.-smoothstep(.468,.508,p.y));
        c+=float3(.053,.099,.148)*b*(fbm(p*4+float2(t,0),3)-.42);
    }else if(n==30){
        float match=saturate(c.g-c.r+.02)*smoothstep(.4,.84,c.b);
        c+=float3(.24,.4,.48)*match*caustic(q*6,t);
    }else if(n==32){
        c+=float3(.088,.039,.013)*u;
    }else if(n==36){
        float m=smoothstep(.609+.07*sq((q.x-.552)*2),.657+.07*sq((q.x-.552)*2),q.y);
        float2 refr=seafield(q,t*.36);
        float d=gauss((q.x-.251)/.032);
        float light=.5+.5*sin(2.2*t);
        float3 sun=float3(1.,.684,.349);
        c+=glare((q-float2(.251,.511))*aspect,sun,.13+.17*light);
        c+=sun*(m*d*.28*(.45+refr.x)+.024*gauss((q.y-.55)/.21)*light);
        c=walkingFigure(c,q,sampleUV,t,par[3],parish);
        if(m>.1){
            c+=float3(.045,.051,.062)*(refr.x*.33+refr.y*.26)*m;
            c=rdrop(c,p,t-.595,float2(.846,.718),.78);
            c=rdrop(c,p,t-1.927,float2(.277,.83),.55);
            c=rdrop(c,p,t-2.27,float2(.277,.83),.18);
        }
        c=seaShade(c,q,t,smoothstep(.556,.575,q.y)*(1.-smoothstep(.574,.62,q.y))*(1.-smoothstep(.32,.46,q.x)),.33);
    }
    dest.write(float4(max(c,float3(0)),1),gid);
}
// Integrate the optical footprint of a pixel over an oversized vector glyph atlas.
float coverage(texture2d<float,access::sample> atlas,float2 px,float extent){
    float v=0;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
        v+=atlas.sample(decal,(px+float2(i,j)*extent*.316)/2048.).r;
    }
    return v/9.;
}
float word(texture2d<float,access::sample> atlas,float2 p,int row,float h,float offset,float bend,float height){
    int count=(row<2)?2:3;
    float tracking=1.115;
    float dx=(p.x-.5)*A;
    float maxval=0;
    for(int j=0;j<count;j++){
        float origin=(float(j)-.5*float(count-1))*tracking*h;
        float tilt=clamp(8*bend*origin/(A*A),-.18,.18);
        float2 r=float2(dx-origin,p.y-offset-4*bend*sq(origin/A));
        float2 samplePoint=float2(r.x+tilt*r.y,r.y-tilt*r.x)*rsqrt(1.+tilt*tilt)*(415./h);
        if(all(abs(samplePoint)<251)){
            float2 uv=float2(256+j*512,256+row*512)+samplePoint;
            maxval=max(maxval,coverage(atlas,uv,415./(h*height)));
        }
    }
    return maxval;
}
float english(texture2d<float,access::sample> atlas,float2 p,float h,float offset,float height){
    float dx=(p.x-.5)*A, dy=p.y-offset;
    if(abs(dy)>.7*h || abs(dx)>11*h)return 0;
    const float positions[]={-9.175,-7.502,-6.295,-5.096,-3.560,-1.963,-.430,1.105,2.368,3.475,4.779,6.227,7.790,9.363};
    float alpha=0.;
    for(int j=0;j<14;j++){
        float x=dx/h-positions[j];
        if(abs(x)<.785 && j!=7)
            alpha=max(alpha,coverage(atlas,float2(1792,82+j*144)+94*float2(x,dy/h),94./(h*height)));
    }
    return alpha;
}
kernel void finish(texture2d<float,access::sample> image [[texture(0)]],
                   texture2d<float,access::write> dest [[texture(1)]],
                   texture2d<float,access::sample> atlas [[texture(2)]],
                   texture2d<float,access::sample> title [[texture(3)]],
                   constant float4 *par [[buffer(0)]],uint2 gid [[thread_position_in_grid]]){
    float2 res=float2(dest.get_width(),dest.get_height());
    float2 p=(float2(gid)+.5)/res;
    float4 a=par[0],tm=par[1],flags=par[2];
    float drop=a.z/a.w;
    int n=int(tm.x);float u=tm.z;float k=tm.w;
    float3 c=image.sample(edge,p).rgb;
    // Gentle chroma compression and warm print highlights, fine blue grain in shadows.
    float l=luminance(c);
    c=mix(float3(l),c,.984);
    c=c*(1.-.26*sq(norm2((p-.5)*float2(1.03,1.075))));
    c=c+.019*(1.-c)*float3(.16,.39,.82);
    c+=.011*smoothstep(.48,.94,l)*float3(.68,.45,.23);
    c=min(c,.911)+.087*(1.-exp(-max(c-.911,0.)/.089));
    if(n>=16 && flags.y>.5) {
        float3 dark=float3(.057,.064,.088),light=float3(1.,.973,.904);
        float3 clr=flags.x>.0 ? light:dark;
        if(n<36){
            int row=k<312 ? 0 : k<360 ? 1:2;
            float e=saturate((k-264.)/215.);
            float h=.073+.042*e;
            float base=.505-.026-h*.5;
            float alpha=word(atlas,p,row,h,base,drop,res.y);
            float sh=word(atlas,p-float2(.0001,.0019),row,h,base,drop,res.y);
            float bg=exp(-norm2((p-float2(.5,base))*float2(5.9,9.0)));
            if(flags.x>0){
                float f=(n==35)?.46:((n==30)?.46:((n==34 || n==32 || n==25 || n==17)?.235:.085));
                c*=1.-bg*f;
                c*=1.-.42*sh;
            }else{
                c=mix(c,float3(1.,.931,.786),bg*((n==29 || n==27)?.275:.118));
            }
            c=mix(c,clr,alpha);
        }else{
            float3 ink=float3(.075,.059,.108);
            float alpha=0;
            if(flags.y>1.5){
                alpha=word(atlas,p,3,.126,.34,.0,res.y);
            }else{
                float w=.275;
                float2 uv=(p-float2(.4985,.325))/float2(w,w*A*.50)+.5;
                if(all(uv>0.)&&all(uv<1.)){
                    float m=0;
                    for(int i=0;i<4;i++){
                        float2 delta=(float2(i%2,i/2)-.5)*.54/res/float2(w,w*A*.5);
                        m+=title.sample(edge,uv+delta).r;
                    }
                    alpha=saturate((1.-.25*m)*1.07-.033);
                }
            }
            float e=english(atlas,p,.020,.458,res.y);
            c=mix(c,ink,max(alpha,.964*e));
        }
    }
    float grain=(hash(float2(gid)+fract(k*.161)*52.1)+hash(float2(gid.yx)*1.92+fract(k*.025)*64.8)-1.);
    c+=.008*grain*(.74+.25*flags.w);
    if(flags.z>.5){
        float ideal=.505+4*drop*sq(p.x-.5);
        if(abs(p.y-ideal)<.0016/flags.w)c=mix(c,float3(1.,.87,.0),.89);
        if(abs(p.y-.505)<.00085/flags.w)c=mix(c,float3(.02,.94,.98),.88);
        if(length((p-center)*aspect)<.006/flags.w)c=float3(1.,.08,.57);
    }
    dest.write(float4(saturate(c),1),gid);
}
