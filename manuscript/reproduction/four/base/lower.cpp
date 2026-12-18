#include "interval.h"
// interval second-order jets with only pure derivatives
struct J{
 I v,d[4],h[4];
 J(I a=0):v(a){}
 J(int a):v(a){}
};
J operator+(const J&a,const J&b){J c(a.v+b.v);for(int i=0;i<4;i++){c.d[i]=a.d[i]+b.d[i];c.h[i]=a.h[i]+b.h[i];}return c;}
J operator-(const J&a){J c(-a.v);for(int i=0;i<4;i++){c.d[i]=-a.d[i];c.h[i]=-a.h[i];}return c;}
J operator-(const J&a,const J&b){return a+(-b);}
J operator*(const J&a,const J&b){J c(a.v*b.v);for(int i=0;i<4;i++){c.d[i]=a.d[i]*b.v+b.d[i]*a.v;c.h[i]=a.h[i]*b.v+b.h[i]*a.v+2*a.d[i]*b.d[i];}return c;}
J fn(J a,I v,I d,I h){J c(v);for(int i=0;i<4;i++){c.d[i]=d*a.d[i];c.h[i]=h*sq(a.d[i])+d*a.h[i];}return c;}
J operator/(J a,J b){I d=1/b.v;return a*fn(b,d,-sq(d),2*sq(d)*d);}
J H(J x){return fn(x,H(x.v),hp(x.v),hpp(x.v));}
J hp(J x){return fn(x,hp(x.v),hpp(x.v),(1-2*x.v)/(ln2*sq(x.v)*sq(1-x.v)));}
I val(J x){return x.v;} I val(I x){return x;}
void clampv(J&x,I v){x.v=clip(x.v,v);}void clampv(I&x,I v){x=clip(x,v);}
struct Co{L f[10],g[10],closed,lambda,beta,t1,t0;};
Co co[]={
 {{-133387639,25429145,-43268484,3127468,-19609014,-2987873,175828914,57838910,11950565,-195362082},
 {473665896,45882653,10067554,62140861,0,-11190218,-1500150612,0,276696,0},-169869699,28201982,7594253951,1460677688,-7057},
 {{-133988325,25486052,-49014069,3189701,-22339110,-3407156,174769585,67058222,13573543,-194033030},
 {468953451,45998158,0,62454036,-5216173,-7042037,-1509070394,0,-398626,0},-182464477,28767958,7593294025,1460001015,-7356},
 {{-134329914,25478973,-49348156,3183951,-22433983,-3416162,174841841,67255702,13422483,-194778243},
 {469275669,45999824,0,62426535,-5223590,-7190601,-1508743930,0,0,0},-196638084,28386049,7593398475,1460047901,-7176}};
I f[10],g[10],closed,lambda,beta,t1,t0,h2,eps;int mode,prevG,G,U;
using Box=array<I,4>;
template<class T>T poly(I*b,T x,T y,T z){
 return b[0]+z*(b[1]+b[2]*z)+y*(b[3]+b[4]*z+b[5]*y)+x*(b[6]+b[7]*z+b[8]*y+b[9]*x);
}
template<class T>T phi(int gate,T r,T Y,T Z,T p){
 if(!gate)return closed*(2*r-1)*(2*r-1)-(mode==3?.00003_q:I(0));
 T x=r-.2_q,y=Y-.068_q,z=Z-.118_q;
 return poly(f,x,y,z)+(p-.29_q)*poly(g,x,y,z);
}
// Bound H(p')+phi with mass-coordinate Hessian norm verified separately
template<class T>T slope(T r,T Y,T Z,T p,int e){
 if(!G)return T(0);
 T x=r-.2_q,y=Y-.068_q,z=Z-.118_q;
 auto partial=[&](I*b){if(e)return b[1]+2*b[2]*z+b[4]*y+b[7]*x;return b[3]+b[4]*z+2*b[5]*y+b[8]*x;};
 return partial(f)+(p-.29_q)*partial(g)+(e?-.032698624_q:.047547392_q)*(hp(p)+poly(g,x,y,z));
}
template<class T>T pen(T a,T v){
 // upper bound ln2/(1-.05 ln2/4) by .69922; exp(.25*.69922)<1.22
 if(max(-val(v).l,val(v).h)>one/4)throw 1;
 return .34961_q*a*(1-a)*v*v*(1-rat(69922,300000)*(1-2*a)*v+.051_q*v*v);
}
template<class T>T fun(array<T,4> d){
 T R=d[0],y=(1-R)*d[1],z=R*d[2],r=d[3];
 auto pr=predict(R,y,z,prevG);
 clampv(pr.a,I(0,one));clampv(pr.b,I(0,one));
 T a=U?pr.b:pr.a,b=U?pr.a:pr.b,Y=(1-r)*a,Z=r*b;
 T p=G?.208583424_q+.391693568_q*r+.047547392_q*Y-.032698624_q*Z:T(.5_q);
 clampv(p,hull(.208583424_q,.600276992_q));
 T v=H(p)+phi(G,r,Y,Z,p)-phi(prevG,R,y,z,U?1-r:r)
 +lambda*(r-(G?.2_q:.5_q))-(G?beta*h2+t1:t0);
 if(!mode)return v;
 T P[2]={T(0),T(0)};
 if(prevG){
 if(mode==1){P[0]=.0610285886_q-.0004219671_q*(y-.068_q); P[1]=-.0018651478_q+.0313846571_q*(y-.068_q)*(y-.068_q);}
 else{P[0]=.0863302886_q;P[1]=.0254378443_q+.0314811217_q*(y-.068_q)*(y-.068_q);}}
 if(mode==3&&prevG){P[0]=1.25_q*(.0610285886_q-.0004219671_q*(y-.068_q))-.25_q*P[0];P[1]=1.25_q*(-.0018651478_q+.0313846571_q*(y-.068_q)*(y-.068_q))-.25_q*P[1];}
 auto penalty=[&](T q,int e){
 T V=slope(r,Y,Z,p,e)-P[e^U]; I lo=0,hi=0;
 if(mode==2||mode==3){
 if(prevG&&G)lo=hi=e?.028784_q:.025184_q;
 if(prevG&&!G){lo=.025184_q;hi=.028784_q;}
 if(!prevG&&G){lo=e?I(0):-.0036_q;hi=e?.0036_q:I(0);}
 }
 if(mode==3){lo=-lo*.25_q;hi=-hi*.25_q;
 }
 if(lo.l==hi.l&&lo.h==hi.h)return pen(q,V+lo);
 // Enclose slope in the full interval (same slope for every vertex is not required)
 return pen(q,V+hull(lo,hi));
 };
 return v-(1-r)*penalty(a,0)-r*penalty(b,1);
}
void hessian(){ // pure and mixed y,z at fixed r
 I u[2]={.047547392_q,-.032698624_q},p=hull(.208583424_q,.600276992_q);
 I x=hull(-.2_q,.8_q),y=hull(-.068_q,.932_q),z=hull(-.118_q,.882_q);
 I grad[]={g[3]+g[4]*z+2*g[5]*y+g[8]*x,g[1]+2*g[2]*z+g[4]*y+g[7]*x};
 for(int i=0;i<2;i++){I sum=0;for(int j=0;j<2;j++){
 int k=i!=j?4:(i?2:5);
 I q=(i==j?2:1)*(f[k]+(p-.29_q)*g[k])+grad[i]*u[j]+grad[j]*u[i]+hpp(p)*u[i]*u[j];
 sum=sum+pt(max(-q.l,q.h));}
 printf("Hessian row %d <= %.12g\n",i,sum.high());assert(sum.h<(.05_q).l);}
}
long long cells;int depth;L worst;
void visit(Box box,int dep){
 if(dep>95){puts("depth failure");abort();}
 int split=3;L best=-1;
 try{
 array<J,4> args;for(int i=0;i<4;i++){args[i]=J(box[i]);args[i].d[i]=1;}
 J a=fun(args); I r=box[3],k=1-(G?beta:I(0));
 bool tangent=r.l==0||r.h==one;I c=mid(r),dh=hp(c),hc=H(c);
 if(!tangent)a.h[3]=a.h[3]-k*hpp(r);
 I err=0;for(int i=0;i<4;i++){
 I w=pt(box[i].h-box[i].l); I e=pt(max(L(0),a.h[i].h))*w*w*.125_q;
 err=err+e;
 L emax=e.h;if(tangent&&i==3)emax=max(emax,(k*w).h);
 if(emax>best){split=i;best=emax;}
 }
 if(err.h<one/4){
 L mn=INT64_MAX;
 for(int j=0;j<(prevG?16:4);j++){
 Box t=box;for(int i=0;i<4;i++){bool right=j&(1<<(prevG?i:(i==3?1:0)));t[i]=pt(right?box[i].h:box[i].l);}
 I rr=t[3],h=tangent?hc+dh*(rr-c):H(rr);
 I v=fun(t)-k*h;mn=min(mn,v.l);
 if(v.h< -eps.h&&!tangent&&dep>=70){printf("below budget %.14g, box",v.low());for(I x:box)printf(" [%.9g,%.9g]",x.low(),x.high());puts("");abort();}
 if(mn-err.h< -eps.l)break;
 }
 if(mn-err.h>=-eps.l){cells++;depth=max(depth,dep);worst=min(worst,mn-err.h);return;}
 }
 }catch(int){L w=0;for(int i=0;i<4;i++)if(box[i].h-box[i].l>w){w=box[i].h-box[i].l;split=i;}}
 I b=box[split];L m=mid(b).l;
 if(b.l==m){printf("resolution failed %d %d %d %d, box",mode,prevG,G,U);for(I x:box)printf(" [%.12g,%.12g]",x.low(),x.high());puts("");abort();}
 box[split]=I(b.l,m);visit(box,dep+1);box[split]=I(m,b.h);visit(box,dep+1);
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);checkconst();h2=H(.2_q);assert(argc>=2);mode=atoi(argv[1]);assert(mode>=0&&mode<=3);auto b=co[mode==3?1:mode];
 auto cv=[](L t){return rat(t,10000000000LL);};
 for(int i=0;i<10;i++){f[i]=cv(b.f[i]);g[i]=cv(b.g[i]);}
 closed=cv(b.closed);lambda=cv(b.lambda);beta=cv(b.beta);t1=cv(b.t1);t0=cv(b.t0);
 if(mode==3){for(int i=0;i<10;i++){f[i]=1.25_q*f[i]-.25_q*cv(co[2].f[i]);g[i]=1.25_q*g[i]-.25_q*cv(co[2].g[i]);}
 closed=1.25_q*closed-.25_q*cv(co[2].closed);lambda=1.25_q*lambda-.25_q*cv(co[2].lambda);beta=1.25_q*beta-.25_q*cv(co[2].beta);
 t1=1.25_q*t1-.25_q*cv(co[2].t1);t0=1.25_q*t0-.25_q*cv(co[2].t0);}
 eps=argc>2?dec(argv[2]):(mode?.0000008_q:.00000006_q);
 I sig=.3_q*lambda+beta*(1-h2)-t1+t0;
 assert(sig.l>0&&beta.l>=0&&lambda.l>=0&&beta.h<=one);
 assert((ln2/(1-.0125_q*ln2)).h<(.69922_q).l);
 printf("mode %d, precision %d, sigma %.9g\n",mode,PREC,sig.low());hessian();
 for(prevG=0;prevG<=1;prevG++)for(G=0;G<=1;G++)for(U=0;U<=1;U++){
 cells=0;depth=0;worst=INT64_MAX;
 I full(0,one),a=prevG?full:I(0);
 visit({full,a,a,full},0);
 printf("%d%d%d cells=%lld depth=%d residual >= %.14g\n",prevG,G,U,cells,depth,pt(worst).low());
 }
 I result=.8_q*t1+.2_q*t0-eps;printf("lower dyad %lld / 2^%d, %.14f\n",(long long)result.l,PREC,result.low());
}

