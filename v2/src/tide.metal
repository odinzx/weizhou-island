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
// LENS_GEOMETRY
// Image sequence and rushes share a camera. For all Musein frames motion is
// photographic. Only the beacon light and the final tonal transform are added.
kernel void scene(texture2d<float,access::sample> plate [[texture(0)]],
                  texture2d<float,access::write> dest [[texture(1)]],
                  texture2d<float,access::sample> parish [[texture(2)]],
                  constant float4 *par [[buffer(0)]],uint2 gid [[thread_position_in_grid]]){
    const float2 p=(float2(gid)+.5)/float2(dest.get_width(),dest.get_height());
    float4 a=par[0],tm=par[1];
    int n=int(tm.x);float t=tm.y,u=tm.z;
    if(n==18){dest.write(float4(relief(p,u),1),gid);return;}
    float2 q=a.xy+(p-center)/a.w;
    float3 c=plate.sample(edge,q).rgb;
    float l=luminance(c);
    if(par[3].x>.5){
        if(n==15){
            // The real steam pass continues across the cut, time contiguous with #14.
            // The macro crab plate has its own lens. Light scatters in the plume behind it.
            float2 vapour=float2(.190,.047)+p*float2(.573,.702);
            float3 vapor=plate.sample(edge,vapour).rgb;
            float density=smoothstep(.062,.943,luminance(vapor));
            c=parish.sample(edge,q).rgb;
            float sp=smoothstep(.026,.186,c.r-c.g);
            float ground=1.-smoothstep(.356,.503,q.y);
            float outline=1.-smoothstep(.42,.466,c.r-c.g);
            float glow=smoothstep(.47,.815,luminance(c));
            float veil=ground*outline*(1.-.89*glow)*(1.-.47*sp);
            veil*=.68+.27*gauss((p.x-.28)/.31);
            c=mix(c,vapor,veil);
            c+=float3(.98,.814,.584)*(.057+.12*density)*glow*gauss((p.x-.152-.47*u)/.254);
            float fog=1.-smoothstep(.28,.65,p.y);
            c=mix(c,float3(.992,.825,.681),fog*density*.18);
        }else if(n==16){
            // The delivered movie is a punched-in crop. Solve the window on
            // the source plate from rock/bridge correspondences. Source and
            // film are both 16:9. Hold a single registration for all 20 frames.
            float2 uv=(q-float2(.1632,.3852))/float2(.6337,.6218);
            uv.y-=uv.x*.00115;
            float3 bg=parish.sample(edge,q).rgb;
            bg=seaShade(bg,q,t,smoothstep(.932,.964,q.y),.82);
            float3 moving=plate.sample(edge,uv).rgb;
            float coverage=smoothstep(.001,.069,min(uv.x,1.-uv.x));
            coverage*=smoothstep(.14,.278,uv.y)*(1.-smoothstep(.971,.999,uv.y));
            c=mix(bg,moving,coverage);
        }else if(n==1){
            float2 d=(q-float2(.457,.421))*aspect;
            float flash=gauss((t-.802)/.102);
            c+=glare(d,float3(1.,.78,.37),flash*.954);
        }
        dest.write(float4(max(c,float3(0)),1),gid);
        return;
    }
    if(n==4){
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
    }else if(n==6){
        // Two-stage inking of the hand-pulled print, without deforming the paper.
        float z=.015+.077*q.x-.023*q.y+.113*(fbm(q*32)-.5)-.612*u;
        float dip=1.-smoothstep(-.06,.067,z);
        float red=saturate((c.r-c.g)*2.);
        float dark=(1.-smoothstep(.42,.76,l));
        c=mix(c,mix(c,float3(.99,.865,.69),red*.62+.18*(1.-red)),(1.-dip)*dark);
        c+=float3(.04,.019,.011)*gauss(z/.08);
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
    }else if(n==13){
        float shade=fbm(float2(q.x*3.4-1.28*t,q.y*4.0+q.x*1.6),4);
        c*=1.-.285*smoothstep(.46,.79,shade);
    }else if(n==16){
        c=seaShade(c,q,t,smoothstep(.897,.929,q.y),.877);
    }else if(n==17||n==19||n==21||n==22||n==25||n==29||n==31){
        float x=.2+.57*u;
        float g=.5+.55*sin(3.24*u);
        float f=gauss((q.x-x)/.165)*smoothstep(.23,.85,l);
        float w=n==31 ? .43:(n==22?.16:.19);
        if(n==22)c*=.965;
        c+=float3(1.0,.874,.648)*w*f*g;
        if(n==31)c+=glare((q-float2(.40+.14*u,.605))*aspect,float3(1.,.744,.326),.97*g);
        if(n==22){
            float4 neighbors=float4(plate.sample(edge,q+float2(.0024,0)).g,plate.sample(edge,q-float2(.0024,0)).g,
                plate.sample(edge,q+float2(0,.0038)).g,plate.sample(edge,q-float2(0,.0038)).g);
            float rot=neighbors.x-neighbors.y+.57*(neighbors.z-neighbors.w);
            float key=gauss((q.x-.012-.89*u-.09*rot)/.131);
            c+=max(0.,rot+.07)*float3(.51,1.,1.52)*key*smoothstep(.15,.75,l)*.43;
        }
    }else if(n==23){
        c=seaShade(c,q,t,smoothstep(.488,.555,q.y),.52);
        c+=float3(.82,.59,.33)*.09*gauss((q.x-.2-.14*u)/.31);
    }else if(n==24){
        float2 p0=q;
        for(int i=-3;i<=3;i++){
            float2 sp=p0+float2(.072*(u-.5+float(i)/156.),0);
            if(i==-3)c=0.;
            c+=plate.sample(edge,sp).rgb/7.;
        }
        float ca=caustic(q*5.,t*.92);
        float spec=gauss((p.x-.14-.756*u)/.176);
        c+=float3(.91,.99,1.)*smoothstep(.13,.78,l)*(.012+ca*.24+spec*.161);
    }else if(n==26){
        float b=(1.-smoothstep(.468,.508,p.y));
        c+=float3(.053,.099,.148)*b*(fbm(p*4+float2(t,0),3)-.42);
    }else if(n==30){
        float ray=gauss((q.x-q.y*.39-.10-.09*u)/.138);
        c+=float3(.15,.111,.069)*ray*(.29+.71*u);
        c*=1.+.149*u*smoothstep(.45,.74,l);
    }else if(n==32){
        c+=float3(.072,.038,.013)*u;
    }else if(n==34){
        float dy=q.y-a.y-4.*a.z*sq(q.x-a.x);
        float f=fbm(q*float2(67.,102.)+float2(-.42,5)*t);
        float wind=fbm(float2(q.x*24.,dy*29.+2.73*t));
        float foam=fbm(float2(q.x*108.,dy*124.+12.4*t)+3.*wind);
        float lace=smoothstep(.535,.686,foam)*smoothstep(.262,.68,wind);
        float water=smoothstep(-.022,.058,dy);
        float impulse=pow(saturate(1.37*f),4);
        c*=.76+.31*impulse+.37*gauss((u-.44)/.38);
        c+=float3(.034,.62,.95)*impulse*gauss(dy/.081)*(.64+.24*sin(p.x*9.-u*14.));
        c+=float3(.129,.62,.84)*lace*water*gauss((dy-.052)/.152);
        float star=pow(saturate(hash(floor(p*float2(812,467)))),177.);
        c+=float3(.4,.95,1.36)*star*impulse*gauss((dy-.01)/.13);
    }else if(n==35){
        float dy=q.y-a.y-4.*a.z*sq(q.x-a.x);
        float2 gradient=seafield(q*1.75,t*.62);
        float reflect=smoothstep(.05,.19,dy);
        float point=hash(floor(q*float2(218.,102.)));
        float lights=.095*sin(point*22.+t*8.);
        c*=1.+(lights+reflect*(.27*gradient.x+.32*gradient.y))*smoothstep(.08,.48,l);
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
kernel void finish(texture2d<float,access::sample> image [[texture(0)]],
                   texture2d<float,access::write> dest [[texture(1)]],
                   texture2d<float,access::sample> atlas [[texture(2)]],
                   texture2d<float,access::sample> title [[texture(3)]],
                   constant float4 *par [[buffer(0)]],uint2 gid [[thread_position_in_grid]]){
    float2 res=float2(dest.get_width(),dest.get_height());
    float2 p=(float2(gid)+.5)/res;
    float4 a=par[0],tm=par[1],flags=par[2];
    float drop=min(.306,a.z/a.w);
    int n=int(tm.x);float u=tm.z;float k=tm.w;
    float3 c=image.sample(edge,p).rgb;
    // A gentle toe, a neutral white and separate saturation weights by setup.
    // Composited captions bypass this transform, but share the print grain.
    if(par[3].w<.5){
        const float saturation[]={
          .893,.895,.723,.751,.817,.845, .793,.906,.728,.846,.716,.746,
          .778,.783,.761,.856,.873,.895, .783,.993,.824,.862,.734,.852,
          .814,.824,.818,.793,.808,.828, .822,.795,.792,.876,.946,.598};
        const float exposure[]={
          .99,1.03,1.,1.,1.,1., 1.,1.04,.983,.951,1.,1., 1.,1.,.986,1.,.998,.946,
          .981,1.,1.,1.,1.,1.025, 1.,1.,1.,1.,1.,1., 1.,1.,1.,1.03,1.04,1.};
        float l=luminance(c);
        float rim=smoothstep(.41,.89,max(c.r,max(c.g,c.b)));
        float skin=smoothstep(.12,.46,c.r-c.b);
        float density=saturation[n-1]+.054*rim*skin;
        c=mix(float3(l),c,density);
        float black=1.-smoothstep(.04,.40,l);
        c+=(1.-saturate(c))*(black*float3(.000,.008,.019)+.0085*float3(.34,.47,.59));
        c*=float3(1.008,1.,.987);
        c+=.013*(1.-sqrt(saturate(l)))*float3(-.6,.09,.26);
        if(n==1 || n==2 || n==6)c+=rim*float3(.021,.001,-.011);
        if(n==36){
            c=mix(c,c*float3(1.014,1.013,.986),smoothstep(.27,.88,l));
            c+=float3(.024,.041,.047)*smoothstep(.17,.70,l);
        }
        if(n==20)c+=float3(.026,.004,-.008);
        c*=exposure[n-1];
        c*=1.-.144*sq(norm2((p-.5)*float2(1.18,1.17)));
        c=(c-.295)*1.032+.295;
        c=max(.010+c*.155,c);
        c=min(c,.896)+.100*(1.-exp(-max(c-.896,0.)/.108));
    }
    bool overlay=par[3].w>1.5;
    float transparency=1.;
    if(overlay)c=0.;
    if(n>=16 && flags.y>.5) {
        float3 dark=float3(.057,.064,.088),light=float3(1.,.973,.904);
        float3 clr=flags.x>.0 ? light:dark;
        if(n<36){
            int row=n<20 ? 0 : n<23 ? 1:2;
            float e=saturate((k-par[3].y)/(par[3].z-par[3].y));
            float h=.077+.041*e;
            float base=.505-.022-h*.5;
            float alpha=word(atlas,p,row,h,base,drop,res.y);
            float sh=word(atlas,p-float2(.0001,.0019),row,h,base,drop,res.y);
            float bg=exp(-norm2((p-float2(.5,base))*float2(5.9,9.0)));
            if(flags.x>0){
                float f=(n==34)?.396:((n==30)?.293:((n==35 || n==32 || n==25 || n==17)?.218:.081));
                c*=1.-bg*f;
                c*=1.-.42*sh;
                transparency*=(1.-bg*f)*(1.-.42*sh);
            }else{
                float wash=bg*((n==29 || n==27 || n==20)?.303:.067);
                c=mix(c,float3(1.,.931,.786),wash);
                transparency*=1.-wash;
            }
            c=mix(c,clr,alpha);
            transparency*=1.-alpha;
        }else{
            float3 ink=float3(.075,.059,.108);
            float alpha=0;
            if(flags.y>1.5){
                alpha=word(atlas,p,3,.101,.398,.0,res.y);
            }else{
                float w=.185;
                float2 uv=(p-float2(.4985,.390))/float2(w,w*A*.50)+.5;
                if(all(uv>0.)&&all(uv<1.)){
                    float m=0;
                    for(int i=0;i<4;i++){
                        float2 delta=(float2(i%2,i/2)-.5)*.54/res/float2(w,w*A*.5);
                        m+=title.sample(edge,uv+delta).r;
                    }
                    alpha=saturate((1.-.25*m)*1.07-.033);
                }
            }
            c=mix(c,ink,alpha);
            transparency*=1.-alpha;
        }
    }
    if(overlay){
        float opacity=saturate(1.-transparency);
        dest.write(float4(saturate(c/max(.000001,opacity)),opacity),gid);
        return;
    }
    float grain=(hash(float2(gid)+fract(k*.161)*52.1)+hash(float2(gid.yx)*1.92+fract(k*.025)*64.8)-1.);
    c+=.014*grain*(.74+.25*flags.w);
    if(flags.z>.5){
        float ideal=.505+4*(a.z/a.w)*sq(p.x-.5);
        if(abs(p.y-ideal)<.0016/flags.w)c=mix(c,float3(1.,.87,.0),.89);
        if(abs(p.y-.505)<.00085/flags.w)c=mix(c,float3(.02,.94,.98),.88);
        if(length((p-center)*aspect)<.006/flags.w)c=float3(1.,.08,.57);
    }
    dest.write(float4(saturate(c),1),gid);
}
