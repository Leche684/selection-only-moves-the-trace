#include "interval.h"
using B=Law<I>;
I h2,h1,r1,da0,da1,rg;
const B K={hull(.27_q,.32_q),hull(.07_q,.10_q),hull(.54_q,.65_q)};
void show(B b){printf("p=[%.12g,%.12g] a=[%.12g,%.12g] b=[%.12g,%.12g]\n",b.p.low(),b.p.high(),b.a.low(),b.a.high(),b.b.low(),b.b.high());}
bool inside(I a,I b){return a.l>=b.l&&a.h<=b.h;}
bool inv(B b){return inside(b.p,K.p)&&inside(b.a,K.a)&&inside(b.b,K.b);}
I solve(I p){ // root of E H-H2, denominator removed. derivative >= (1-r1-p)*h'(.22) > .8
 L l=(.2_q).l,h=(.22_q).h;
 auto F=[&](I t){return (1-r1-p)*(H(t)-h2)+(p-t)*(h1-h2);};
 assert(F(pt(l)).h<0&&F(pt(h)).l>0);
 assert(((1-r1-p)*hp(pt(h))).l>(.8_q).h);
 while(h-l>1){
 L m=(l+h)/2;I f=F(pt(m));
 if(f.h<0)l=m;else if(f.l>0)h=m;
 else{return pt(m)+I(-2*f.h,-2*f.l);}
 }
 return I(l,h);
}
I mix(I a,I b,I w){ // extremal affine interpolation
 assert(w.l>=0&&w.h<=one);
 return hull(a+pt(w.l)*(b-a),a+pt(w.h)*(b-a));
}
B image(I r,I a,I b){ // hull of linear-fractional functions on a box
 B v;
 for(int i=0;i<8;i++){
 I R=pt((i&1)?r.h:r.l),A=pt((i&2)?a.h:a.l),C=pt((i&4)?b.h:b.l);
 B t=predict(R,(1-R)*A,R*C,1);
 if(!i)v=t;else v={hull(v.p,t.p),hull(v.a,t.a),hull(v.b,t.b)};
 }
 return v;
}
I maxRisk=0;
I tree(B q,int depth){
 assert(inv(q));I p=q.p,a=q.a,b=q.b;
 I r=hull(solve(pt(p.l)),solve(pt(p.h))); // increasing in p
 I w=(p-r)/(1-r-r1),w0=w*r1/(1-p),w1=w*(1-r1)/p;
 assert(w.l>0&&w.h<one&&w0.h<one&&w1.h<one&&w0.l>0&&w1.l>0);
 I ca=da0*a*(1-a),cb=da1*b*(1-b);
 I a0=a-w0*ca,a1=a+(1-w0)*ca,b0=b+w1*cb,b1=b-(1-w1)*cb;
 assert(a0.l>0&&a1.h<one&&b1.l>0&&b0.h<one);
 I high=pt(r.h);
 I risk=.8_q*(r1+(high-r1)*(h2-h1)/(H(high)-h1))+.2_q*rg;
 if(risk.h>maxRisk.h)maxRisk=risk;
 assert(risk.h<(.26_q).l);
 if(depth==0){
 I extra=da0.h==0?I(0):(1-p)*(H(a)-mix(H(a0),H(a1),w0))+p*(H(b)-mix(H(b0),H(b1),w1));
 return H(p)-h2+extra;
 }
 B t=image(r,a0,b0),s=image(r1,b1,a1);
 if(depth<0){show(t);show(s);assert(inv(t)&&inv(s));return 0;}
 return mix(tree(t,depth-1),tree(s,depth-1),w);
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr); checkconst();
 int depth=argc>1?atoi(argv[1]):12;
 h2=H(.2_q);rg=.49925_q;
 I all(0,one);
 // At initialization X and Z are independent and we use X only.
 // Previous Z|e=0 and Z|e=1 must agree. Check the two endpoints.
 B lo=predict(.2_q,I(0),I(0),1),hi=predict(.2_q,.8_q,.2_q,1);
 B diag={hull(lo.p,hi.p),hull(lo.a,hi.a),hull(lo.b,hi.b)};
 printf("independent start after one split ");show(diag);assert(inv(diag));
 printf("enlarged start after one and two splits\n");
 B s=image(.2_q,all,all);show(s);
 for(int i=1;i<=4&&!inv(s);i++){
 assert(s.p.l>(.2_q).h&&s.p.h<(.8_q).l);
 s=image(.2_q,hull(s.a,s.b),hull(s.a,s.b));show(s);
 }
 assert(inv(s));
 for(int j:{0,1}){
 printf("strategy %d prec %d depth %d\n",j,PREC,depth);
 r1=j?.1822_q:.18236_q;h1=H(r1);
 da0=j?.07366_q:I(0);da1=j?.07088_q:I(0);
 maxRisk=0;tree(K,-1);
 I value=.8_q*tree(K,depth)+.2_q*(1-H(rg));
 printf("max risk %.14g; cost [%lld,%lld] / 2^%d = [%.14f,%.14f]\n",maxRisk.high(),(long long)value.l,(long long)value.h,PREC,value.low(),value.high());
 }
}
