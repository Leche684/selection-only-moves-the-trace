#include "build/upper.h"
#include "common.h"
I tightMix(I a,I b,I w){I l=pt(w.l),h=pt(w.h);assert(w.l>=0&&w.h<=one);return hull((1-l)*a+l*b,(1-h)*a+h*b);}
// Reverse differentiation of E[c(last belief)] w.r.t. all 8 open rows.
// Inputs over the whole perturbation ball, no numerical differentiation.
I rad;
struct D{
 I v,p,a,b;
 D(I x=0,I y=0,I z=0,I zz=0):v(x),p(y),a(z),b(zz){}
};
D operator+(D a,D b){return {a.v+b.v,a.p+b.p,a.a+b.a,a.b+b.b};}
D operator-(D a,D b){return {a.v-b.v,a.p-b.p,a.a-b.a,a.b-b.b};}
D operator*(I k,D a){return {k*a.v,k*a.p,k*a.a,k*a.b};}
D operator*(D a,D b){return {a.v*b.v,a.p*b.v+a.v*b.p,a.a*b.v+a.v*b.a,a.b*b.v+a.v*b.b};}
D operator/(D a,D b){I i=1/b.v;return a*D(i,-sq(i)*b.p,-sq(i)*b.a,-sq(i)*b.b);}
D ent(D a){I k=hp(a.v);return {H(a.v),k*a.p,k*a.a,k*a.b};}
struct Out{D c;Mat l;};
D blend(D a,D b,D w){
 I h=b.v-a.v;
 return {tightMix(a.v,b.v,w.v),tightMix(a.p,b.p,w.v)+w.p*h,tightMix(a.a,b.a,w.v)+w.a*h,tightMix(a.b,b.b,w.v)+w.b*h};
}
// Mean value enclosure, keeping cancellations in the conditional mode information.
D modeInfo(D ax,D wx,I d){
 I a=ax.v,w=wx.v,c=mid(a),s=mid(w);
 I x=d*c*(1-c),dx=d*(1-2*c),l=c-s*x,b=c+(1-s)*x;
 I L=H(c)-tightMix(H(l),H(b),s);
 I A=hp(c)-tightMix(hp(l)*(1-s*dx),hp(b)*(1+(1-s)*dx),s);
 I W=H(l)-H(b)+x*tightMix(hp(l),hp(b),s);
 x=d*a*(1-a);dx=d*(1-2*a);l=a-w*x;b=a+(1-w)*x;
 I la=1-w*dx,ba=1+(1-w)*dx;
 I aa=hpp(a)-tightMix(hpp(l)*sq(la)+hp(l)*2*w*d,hpp(b)*sq(ba)-hp(b)*2*(1-w)*d,w);
 I aw=hp(l)*la-hp(b)*ba+dx*tightMix(hp(l),hp(b),w)+x*tightMix(hpp(l)*la,hpp(b)*ba,w);
 I ww=2*x*(hp(b)-hp(l))-sq(x)*tightMix(hpp(l),hpp(b),w);
 A=A+aa*(a-c)+aw*(w-s); W=W+aw*(a-c)+ww*(w-s);
 D result=A*ax+W*wx;result.v=L+A*(a-c)+W*(w-s);return result;
}
I worstRisk,late=.499495_q,lateR[2];
Out rec(B prior,int dep){
 assert(inv(prior));
 D p(prior.p,1),a(prior.a,0,1),b(prior.b,0,0,1),oneD(1);
 I rv=hull(solve(pt(p.v.l)),solve(pt(p.v.h)));
 D r(rv,(H(rv)-h1)/((1-r1-p.v)*hp(rv)+h2-h1));
 D w=(p-r)/(D(1-r1)-r), w0=r1*w/(oneD-p),w1=(1-r1)*w/p;
 D ca=da0*a*(oneD-a),cb=da1*b*(oneD-b);
 D a0=a-w0*ca,a1=a+(oneD-w0)*ca,b0=b+w1*cb,b1=b-(oneD-w1)*cb;
 for(I x:{w.v,w0.v,w1.v,a0.v,a1.v,b0.v,b1.v})assert(x.l>0&&x.h<one);
 I high=pt(rv.h), risk=.8_q*(r1+(high-r1)*(h2-h1)/(H(high)-h1))+.2_q*rg;
 assert(risk.h<(.26_q).l);if(risk.h>worstRisk.h)worstRisk=risk;
 if(dep==0){
  D c=ent(p)-D(h2)+(oneD-p)*modeInfo(a,w0,da0)+p*modeInfo(b,w1,-da1);
  return {c,{}};
 }
 auto step=[&](D R,D Q,D B1,int u)->Out{
  D Y=(oneD-R)*Q,Z=R*B1,n0=oneD-R-Y,n1=R-Z;
  D c=al0*(oneD-R)+da*Y,d=al1*R+db*Z;
  D pn=D(.208583424_q)+.391693568_q*R+.047547392_q*Y-.032698624_q*Z;
  D na=.028_q*c+.784_q*d,nb=.972_q*c+.216_q*d;
  // For each event E the weighted change in Pr(E) is within rad, derivatives use row-wise bounds.
  D mass[4]={n0,Y,n1,Z};
  D drift;
  for(auto v:mass)drift=drift+sym(rad)*v;
  drift.v=sym(rad);
  pn=pn+drift;
  D an=(na+drift)/(oneD-pn),bn=(nb+drift)/pn;
  B hull0=image(R.v,Q.v,B1.v);
  // conditional TV cap via numerator A-sB, range length one
  pn.v=clip(pn.v,hull0.p+sym(rad));
  an.v=clip(an.v,hull0.a+sym(rad/(1-pn.v)));
  bn.v=clip(bn.v,hull0.b+sym(rad/pn.v));
  B next={pn.v,an.v,bn.v};
  if(dep<0){
   show(next);assert(inv(next));I rh=pt(solve(pt(next.p.h)).h);
   lateR[u]=r1+(rh-r1)*(h2-h1)/(H(rh)-h1);
   return {};
  }
  Out o=rec(next,dep-1);
  I fp=o.c.p,fa=o.c.a,fb=o.c.b;
  D chain=fp*pn+fa*an+fb*bn;
  chain.v=o.c.v; o.c=chain;
  for(int j=0;j<4;j++)for(int k=0;k<4;k++){
   int x=k/2,z=k%2;
   I value=x?fp+fb*(z-bn.v)/pn.v:fa*(z-an.v)/(1-pn.v);
   o.l[4*u+j][k]=o.l[4*u+j][k]+mass[j].v*value;
  }
  return o;
 };
 Out t=step(r,a0,b0,0),s=step(D(r1),b1,a1,1);
 Out res={blend(t.c,s.c,w),{}};
 for(int i=0;i<8;i++)for(int k=0;k<4;k++)res.l[i][k]=tightMix(t.l[i][k],s.l[i][k],w.v);
 return res;
}
int main(int argc,char**argv){
 assert(argc==4); int N=atoi(argv[3]);assert(N>0&&N<=64);
 init();
 rad=dec(argv[1]);int dep=atoi(argv[2]);printI("rad",rad);
 h2=H(.2_q);rg=.49930_q;r1=.1822_q;h1=H(r1);da0=.07366_q;da1=.07088_q;
 assert(rad.h<(.5_q-rg).l);
 B lo=predict(.2_q,I(0),I(0),1),hi=predict(.2_q,.8_q,.2_q,1);
 I pp=hull(lo.p,hi.p)+sym(rad);
 B diag={pp,hull(lo.a,hi.a)+sym(rad/(1-pp)),hull(lo.b,hi.b)+sym(rad/pp)};
 show(diag);assert(inv(diag));assert((.8_q*.2_q+.2_q*rg).h<(.26_q).l);
 rec(K,-1);
 I wx=(K.p-hull(solve(pt(K.p.l)),solve(pt(K.p.h))))/(1-hull(solve(pt(K.p.l)),solve(pt(K.p.h)))-r1);
 I later=.8_q*tightMix(lateR[0],lateR[1],wx)+.2_q*late;
 assert(later.h<(.26_q).l&&rad.h<(.5_q-late).l);printI("lateRisk",later);
 I value=.8_q*tree(K,dep)+.2_q*(1-H(late));
 printI("nominalUpper",value);
 Mat avg{}; I full=rad;
 for(int j=1;j<=N;j++){
   rad=full*rat(j,N);
   Out o=rec(K,dep);
   for(int i=0;i<8;i++)for(int k=0;k<4;k++)avg[i][k]=avg[i][k]+o.l[i][k]/I(N);
 }
 rad=full;
 printI("risk",worstRisk);
 Mat m=avg;
 for(int i=0;i<8;i++){
  printf("row");for(int k=0;k<4;k++){I a=m[i][k];printf(" %.8g:%.8g",a.low(),a.high());}puts("");
  printf("raw");for(auto z:m[i])printf(" %lld %lld",(long long)z.l,(long long)z.h);puts("");
 }
 printI("gradMax",osc(m));
 printI("uniformUpper",value+.8_q*osc(m)*rad);
 for(auto& v:m)for(auto& z:v)z=z-mid(z);
 printI("gradRadius",osc(m));
}
