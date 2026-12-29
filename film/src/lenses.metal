// Analytic geometry inserts. The bell, moving parts and droplet occupy a common
// camera space in units of frame height. Brass is evaluated in its own local frame.
float3 bronze(float3 n,float2 uv,float cylinder,float edgeLight) {
    float oxide=fbm(uv*113.+14.36,4);
    float hammer=noise(uv*498.+float2(43.51,19.44));
    float scratch=noise(uv*float2(312,2042)+.98)-.5;
    float2 dent=float2(noise(uv*245.+5.17),noise(uv*278.-6.74))-.5;
    n=normalize(n+float3(dent*(.086+.063*hammer),0.));
    float verdigris=smoothstep(.56,.748,oxide+.141*(hammer-.55));
    float3 base=mix(float3(.474,.274,.088),float3(.112,.292,.248),verdigris);
    float3 warm=float3(1.,.713,.336);
    float3 ray=reflect(float3(0,0,-1),n);
    float lower=smoothstep(-.035,.56,ray.y);
    float horizon=gauss((ray.y-.557)*6.7);
    float window=gauss((ray.x-.774)*6.1)*gauss((ray.y+.16)*1.29)*smoothstep(-.26,.22,ray.z);
    float key=.88*pow(saturate(dot(normalize(float3(.56,.22,.796)),n)),37.);
    float glint=1.32*pow(saturate(dot(normalize(float3(.56,.22,.796)),n)),249.);
    float fill=pow(saturate(dot(normalize(float3(-.51,-.437,.74)),n)),21.);
    float3 result=base*(.32+.36*edgeLight+(.62*lower+.36*horizon+.63*window)*(.98-.38*verdigris));
    result+=warm*(.18*horizon+.418*key+.49*window+glint)*(.96-.89*verdigris);
    result+=float3(.39,.573,.511)*(.28*fill+.25*sq(sq(1.-n.z)));
    result+=float3(.046,.072,.069)*oxide;
    result*=.74+.42*hammer+scratch*.21;
    return result*(1.-.27*cylinder);
}
float3 clapper(float3 c,float2 uv,float t) {
    // A 0.98 m pendulum with a small post-impact impulse about a fixed hinge.
    float angle=.395*cos(3.165*t+.038)*exp(-.095*t);
    float2 axis=float2(sin(angle),cos(angle));
    float2 tangent=float2(axis.y,-axis.x);
    float2 pivot=float2(.503*A,-.534);
    float2 xy=uv*aspect-pivot-axis*1.101;
    float2 local=float2(dot(xy,tangent),dot(xy,axis));
    float r=length(local),h=-local.y;
    const float radius=.080;
    float rim=.544+.379*sq(uv.x-.493);
    float inside=1.-smoothstep(rim-.029,rim+.005,uv.y);
    float ao=gauss(r/.129)*.85+gauss(local.x/.030)*.47*smoothstep(.075,.115,h);
    c*=1.-inside*ao*(.91-.36*smoothstep(.02,.194,t));
    float contact=gauss((uv.y-rim)/.019)*gauss((uv.x-.74)/.049)*exp(-27*t);
    c+=float3(1.,.681,.28)*(.51*contact);
    if(r<radius){
        float2 nxy=xy/radius;
        float3 N=float3(nxy,sqrt(saturate(1.-dot(nxy,nxy))));
        float2 metalUV=local+float2(0.,.376);
        float3 col=bronze(N,metalUV,0.,1.-inside*.68)*(.89-.27*gauss((h-.08)/.013));
        return col+float3(.86,.53,.145)*(.082*gauss((uv.y-rim)/.012)+contact*.43);
    }
    if(h<.055 || abs(local.x)>.043)return c;
    float collar=(1.-smoothstep(.097,.138,h));
    float core=.0131+.014*collar+.0034*gauss((h-.102)/.004)+.0058*gauss((h-.082)/.015);
    if(abs(local.x)>core)return c;
    float lateral=local.x/core;
    float3 normal=normalize(float3(tangent*lateral+axis*(-.33*collar),sqrt(saturate(1.-lateral*lateral))));
    float3 metal=bronze(normal,local,1.,.19+collar*.3);
    metal*=.68+.24*collar+.084*smoothstep(.0,.47,uv.y);
    metal*=1.-.38*gauss((h-.110)/.0027);
    return metal+float3(.14,.078,.019)*gauss((h-.101)/.002);
}
float3 bellExposure(float3 c,float2 q,float t) {
    if(q.x<.396 || q.x>.836 || q.y>.67)return c;
    float3 sum=0;
    // The variable is the shutter, not the pendulum amplitude.
    for(int i=-5;i<=5;i++)sum+=clapper(c,q,abs(t+float(i)*.00167));
    c=sum/11.;
    return c+glare((q-float2(.743,.562))*aspect,float3(1.,.69,.24),.34*exp(-17.*t));
}
// The grove and chapel seen in the previous shot reappear upside down in a
// bead of water. Trace air -> water -> air, including both interfaces.
float3 dew(texture2d<float,access::sample> parish,texture2d<float,access::sample> plate,
           float3 c,float2 q,float4 a,float u,float t) {
    float x=.424-.014*u-.044*u*u;
    float radius=.098;
    float leaf=a.y+.59*sq(q.x-a.x);
    float base=a.y+.59*sq(x-a.x);
    float2 ctr=float2(x,base-radius*.719);
    float2 delta=(q-ctr)*aspect;
    float2 local=delta/radius;
    local.y*=1.028;
    float r=length(local);
    float limb=1.-smoothstep(leaf-.002,leaf+.005,q.y);
    if(r<1. && limb>.001){
        float3 N=float3(local,sqrt(saturate(1.-r*r)));
        float3 eye=float3(0.,0.,-1.);
        float3 T=refract(eye,N,1./1.333);
        float3 F=N-2.*dot(N,T)*T;
        float3 d=refract(T,-F,1.333);
        float3 ray=reflect(eye,N);
        float2 field=d.xy/float2(.967,.878);
        // Softly compress extreme ray angles into the periphery of the lens.
        float2 k=abs(field);
        field=sign(field)*select(k,.335+.139*(1.-exp(-max(k-.335,0.)/.139)),k>.335);
        float2 sceneUV=float2(.511+.085*u,.506)+field;
        float3 real=0.;
        for(int j=0;j<4;j++){
            float2 tap=(float2(j%2,j/2)-.5)*float2(.00102,.00181);
            real+=parish.sample(edge,sceneUV+tap).rgb*.25;
        }
        real*=float3(.94,1.,.87);
        float3 ground=mix(float3(.043,.178,.022),float3(.626,.773,.102),fbm(N.xy*4.5));
        real=mix(real,ground,.97*smoothstep(.643,.935,r));
        float3 refl=plate.sample(edge,clamp(float2(.49,.379)+ray.xy*float2(.45,.35),.012,.973)).rgb;
        float f=.023+.864*pow(1.-N.z,3.58);
        float rim=gauss((r-.975)/.019);
        float3 bead=mix(real,refl,f+.067);
        bead*=.83+.15*N.z;
        bead+=float3(.83,.92,.922)*(.35*rim+.18*sq(1.-N.z));
        float highlight=gauss(length(local-float2(.164-.179*u,-.84))/.049);
        float edge=gauss((r-.947)/.022)*gauss((local.x-.04)/.32)*(1.-smoothstep(-.18,.1,local.y));
        bead+=float3(1.,.97,.739)*(highlight*1.29+.77*edge);
        c=mix(c,bead,limb);
    }
    float3 sun=float3(.968,1.,.571);
    float caustic=gauss(local.x/.404)*gauss((q.y-leaf-.001)/.008);
    c+=sun*caustic*(.62+.84*gauss((u-.72)/.18));
    c+=glare((q-float2(x,base+.001))*aspect,sun,.104+.481*gauss((u-.71)/.186));
    c+=glare((q-float2(x+.003,ctr.y-.087))*aspect,float3(.93,1.,1.),.34*gauss((u-.245)/.20));
    return c;
}
// Orthographic secondary camera sees the tide picker from pool height. The mirrored
// ray is clipped by the thickness of the rock sill and bent by the pool normals.
float3 walkingFigure(float3 scene,float2 q,float2 wetUV,float t,float4 placement,
                      texture2d<float,access::sample> actor){
    float2 foot=placement.xy;
    float span=2.26*placement.z;
    if(span<.08 || abs(q.x-foot.x)>.063 || abs(q.y-foot.y)>.172)return scene;
    float waterline=.607+.271*sq(q.x-.575);
    float shadow=gauss((q.y-foot.y)/.0047)*gauss((q.x-foot.x-.006)/.022);
    scene*=1.-shadow*.492;
    bool inverted=q.y>foot.y+.004;
    float2 coord=(inverted ? wetUV:q);
    if(inverted) {
        float2 n=seafield(q*float2(2.3,2.1),t*.712);
        coord+=float2(.00116*n.x,.0014*n.y);
        coord.y=2.*foot.y-coord.y+.010;
    }
    float2 uv=float2(.5,.5+.94/2.26)+(coord-foot)*aspect/span;
    float4 a=actor.sample(decal,uv);
    float dx=placement.w*A/span;
    float radius=inverted ? .0042:.00127;
    float2 step=float2(radius+.175*abs(dx),radius);
    a+=actor.sample(decal,uv+step)+actor.sample(decal,uv-step);
    a+=actor.sample(decal,uv+step*float2(-1.,1.))+actor.sample(decal,uv+step*float2(1.,-1.));
    a*=.20;
    // Cool fill from the water, hair light from the low sun.
    a.rgb=a.rgb*float3(.96,.793,.846)+a.a*float3(.021,.005,.041);
    if(inverted){
        float wet=smoothstep(waterline-.002,waterline+.004,q.y);
        a.rgb*=float3(.834,.765,.794);
        a*=wet*.912;
    }
    return scene*(1.-a.a)+a.rgb;
}
