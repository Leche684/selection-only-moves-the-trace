#include "build/lower.h"
#include "common.h"
#include <cstring>
/* Joint perturbation of every row; dual certificate centered at the
   same matrix derivative as the upper bound. Only dyadic endpoints decide. */
Mat center,shadow;
I rad,graderr,baseU,scale,bLip,gateShift,offset;
bool uniformOnly;
I massD(int e){return e?-.032698624_q:.047547392_q;}
I prob(I r,I y,I z){return clip(.208583424_q+.391693568_q*r+.047547392_q*y-.032698624_q*z,hull(.208583424_q,.600276992_q));}
I price(int x,I y){
 I c=y-.068_q;
 I a=x?-.0018651478_q+.0313846571_q*sq(c):.0610285886_q-.0004219671_q*c;
 I b=x?.0254378443_q+.0314811217_q*sq(c):.0863302886_q;
 return a+scale*(b-a);
}
I dprice(int x,I y){
 I c=y-.068_q;
 I a=x?2*.0313846571_q*c:-.0004219671_q;
 I b=x?2*.0314811217_q*c:I(0);
 return a+scale*(b-a);
}
I A(I r,I y,I z,I p){return hp(p)+poly(g,r-.2_q,y-.068_q,z-.118_q);}
V psi(I r,I y,I z){
 auto prior=predict(r,y,z,1);I p=prob(r,y,z);
 I D=scale*hull(.025184_q,.028784_q);
 I d0=price(0,y)-D,d1=price(1,y)-D;
 I a=clip(prior.a,unitBox),b=clip(prior.b,unitBox);
 return {-d0*a,d0*(1-a),A(r,y,z,p)-d1*b,A(r,y,z,p)+d1*(1-b)};
}
Mat phirows(int u,I r,I y,I z){
 V m={clip(1-r-y,unitBox),y,clip(r-z,unitBox),z}; V s=psi(r,y,z);
 Mat M{};for(int j=0;j<4;j++)for(int k=0;k<4;k++)M[4*u+j][k]=m[j]*s[k];
 return M;
}
void design(){
 if(uniformOnly)return;
 // these points only set a free multiplier. No premise of an optimal stationary policy.
 I rr[]={.203_q,.1822_q},yy[]={.067_q,.468_q},zz[]={.120_q,.016_q};
 Mat m0=phirows(0,rr[0],yy[0],zz[0]),m1=phirows(1,rr[1],yy[1],zz[1]);
 I denom=prob(rr[0],yy[0],zz[0])-rr[0]-prob(rr[1],yy[1],zz[1])+1-rr[1];
 for(int i=0;i<8;i++)for(int j=0;j<4;j++)shadow[i][j]=mid((m1[i][j]-m0[i][j])/denom);
}
void lip(){
 I r=unitBox,y=unitBox,z=unitBox;
 I p=hull(.208583424_q,.600276992_q),x=r-.2_q,v=y-.068_q,w=z-.118_q;
 I base=osc(psi(r,y,z));
 I D=scale*hull(.025184_q,.028784_q);
 for(int e=0;e<=1;e++){
  I dp=massD(e);
  I dA=hpp(p)*dp+(e?g[1]+2*g[2]*w+g[4]*v+g[7]*x:g[3]+2*g[5]*v+g[4]*w+g[8]*x);
  I da0=((e?.784_q*db:.028_q*da)+unitBox*dp)/(1-p);
  I da1=((e?.216_q*db:.972_q*da)-unitBox*dp)/p;
  I d0=-(price(0,y)-D)*da0,d1=dA-(price(1,y)-D)*da1;
  V q;for(int k=0;k<4;k++)q[k]=(k<2?d0:d1)+(e?I(0):dprice(k/2,y))*((k%2)-unitBox);
  I B=2*base+osc(q)+norm1(dp)*(osc(shadow)+norm1(offset));
  if(B.h>bLip.h)bLip=B;
 }
 printI("weightedLip",bLip);
}
I tilted(I a,I v){
 // Taylor in v of logistic(logit(a)-k*v); |logistic''| <= 1/4.
 I t=ln2/(1-.0125_q*ln2)*v;
 return clip(a-t*a*(1-a)+sym(sq(t)*.125_q),unitBox);
}
// A sharper conditional curvature bound at fixed residual rate.
I jointCurv(I r){
 I k[4]={.786060288_q,.005356288_q,.022643712_q,.185939712_q};
 I l[4]={.737102592_q,.006766592_q,.021233408_q,.234897408_q};
 I m[4]={.146133504_q,.253589504_q,.530410496_q,.069866496_q};
 I n[4]={.133698816_q,.298722816_q,.485277184_q,.082301184_q};
 I invs[4],result;
 for(int j=0;j<4;j++){
  I low=hull(k[j],l[j]),high=hull(m[j],n[j]);
  I limit=hull(low+pt(r.l)*(high-low),low+pt(r.h)*(high-low));
  I exact=hull((1-pt(r.l))*low+pt(r.l)*high,(1-pt(r.h))*low+pt(r.h)*high);
  invs[j]=1/(clip(exact,limit)-rad);
 }
 for(int i=0;i<4;i++)for(int j=0;j<i;j++)result=pt(max(result.h,(invs[i]+invs[j]).h));
 return result/(2*ln2);
}
I loss(Box box){
 I R=box[0],y=(1-R)*box[1],z=R*box[2],r=box[3];
 I mu=U?1-r:r, ctr=.5_q;
 if(!G)return prevG?rad*(osc(shadow)*norm1(mu-ctr)+offset*(mu-ctr)):I(0);
 auto prior=predict(R,y,z,prevG);I a=clip(U?prior.b:prior.a,unitBox),b=clip(U?prior.a:prior.b,unitBox);
 I Y=(1-r)*a,Z=r*b,p=prob(r,Y,Z);
 I q[2];
 for(int e=0;e<2;e++){
  I sx=prevG?(e?.028784_q:.025184_q):(e?I(0, (.0036_q).h):I(-(.0036_q).h,0));
  I v=slope(r,Y,Z,p,e)-(prevG?price(e^U,y):I(0))+scale*sx;
  q[e]=tilted(e?b:a,v);
 }
 Y=(1-r)*q[0];Z=r*q[1];
 I pp=prob(r,Y,Z);
 Mat M=phirows(U,r,Y,Z);
 I D=pp-ctr-(prevG?mu-ctr:I(0));
 for(int i=0;i<8;i++)for(int k=0;k<4;k++)
  M[i][k]=M[i][k]-center[i][k]+D*shadow[i][k];
 return rad*(osc(M)-offset*D)+sq(rad)*jointCurv(r);
}
I debit[2]; // charge per CURRENT gate, independent of previous

long long countBoxes;
void check(Box box,int dep){
 if(dep>57||countBoxes>180000){
   printf("Unresolved %d%d%d dep=%d count=%lld ",prevG,G,U,dep,countBoxes);
   for(I v:box)printI("box",v);
   for(auto& x:box)x=mid(x);
   I d=fun(box)-(1-(G?beta:I(0)))*H(box[3]);printI("nominal",d);printI("loss",loss(box));
   printI("midpoint",d-loss(box)-gateShift*(G-prevG));exit(4);
  }
  int split=3;L best=-1;countBoxes++;
 try{
  array<J,4> args;for(int i=0;i<4;i++){args[i]=J(box[i]);args[i].d[i]=1;}
  J a=fun(args);I r=box[3],k=1-(G?beta:I(0));
  bool tangent=r.l==0||r.h==one;I c=mid(r),dh=hp(c),hc=H(c);
  if(!tangent)a.h[3]=a.h[3]-k*hpp(r);
  I err=0;
  for(int i=0;i<4;i++){
   I w=pt(box[i].h-box[i].l);I e=pt(max(L(0),a.h[i].h))*w*w*.125_q;
   err=err+e;L emax=e.h;if(tangent&&i==3)emax=max(emax,(k*w).h);
   if(emax>best){split=i;best=emax;}
  }
  if(err.h<one/4){
   I charge=loss(box)+gateShift*(G-prevG);
   L mn=INT64_MAX;
   for(int j=0;j<(prevG?16:4);j++){
    Box t=box;for(int i=0;i<4;i++){bool right=j&(1<<(prevG?i:(i==3?1:0)));t[i]=pt(right?box[i].h:box[i].l);}
    I rr=t[3],h=tangent?hc+dh*(rr-c):H(rr);
    I v=fun(t)-k*h;
    mn=min(mn,(v-charge).l);
    if(dep>60&&!tangent&&dep%5==0){
      I test=v-loss(t)-gateShift*(G-prevG);
      if(test.h< -debit[G].h){
       printf("FAIL %d%d%d upper %.13g target %.13g xyzr",prevG,G,U,test.high(),-debit[G].high());
       for(auto v:t)printf(" %.10g",v.low());puts("");exit(2);
      }
    }
    if(mn-err.h< -debit[G].l)break;
   }
   if(mn-err.h>=-debit[G].l){cells++;depth=max(depth,dep);worst=min(worst,mn-err.h);return;}
  }
 }catch(int){L w=0;for(int i=0;i<4;i++)if(box[i].h-box[i].l>w){w=box[i].h-box[i].l;split=i;}}
 I b=box[split];L m=mid(b).l;assert(b.l<m&&m<b.h);
 box[split]=I(b.l,m);check(box,dep+1);box[split]=I(m,b.h);check(box,dep+1);
}
void readUpper(const char* fname){
 FILE* fp=fopen(fname,"r");assert(fp);char ln[2000];int n=0;bool seen=false,match=false;
 while(fgets(ln,sizeof ln,fp)){
  long long l,h; int prec;
  if(sscanf(ln,"nominalUpper dyad [%lld,%lld]/2^%d",&l,&h,&prec)==3){
   assert(!seen&&prec==PREC);baseU=I(l,h);seen=true;
  }
  if(sscanf(ln,"rad dyad [%lld,%lld]/2^%d",&l,&h,&prec)==3){assert(prec==PREC&&l==rad.l&&h==rad.h);match=true;}
  if(!strncmp(ln,"raw ",4)){
   assert(n<8);char *p=ln+4;
   for(int k=0;k<4;k++){
    char *q;l=strtoll(p,&q,10);assert(q!=p);p=q;h=strtoll(p,&q,10);assert(q!=p);p=q;
    center[n][k]=I(l,h);
   }n++;
  }
 }
 fclose(fp);assert(n==8&&seen&&match);
 Mat dif=center;
 for(int i=0;i<8;i++)for(int k=0;k<4;k++){
   center[i][k]=uniformOnly?I(0):mid(center[i][k]);dif[i][k]=dif[i][k]-center[i][k];
 }
 graderr=.8_q*rad*osc(dif);
 for(int i=0;i<8;i++){
  printf("center_%d",i);for(auto a:center[i])printf(" %lld",(long long)a.l);puts("");
  printf("shadow_%d",i);for(auto a:shadow[i])printf(" %lld",(long long)a.l);puts("");
 }
 printI("baseUpper",baseU);printI("upperRemainder",graderr);
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);init();assert(argc==8);offset=dec(argv[7]);
 h2=H(.2_q);rad=dec(argv[1]);uniformOnly=atoi(argv[2])!=0;readUpper(argv[3]);
 debit[0]=dec(argv[4]);debit[1]=dec(argv[5]);gateShift=dec(argv[6]);
 mode=2;scale=1;
 auto b=co[2];auto cv=[](L t){return rat(t,10000000000LL);};
 for(int i=0;i<10;i++){f[i]=cv(b.f[i]);g[i]=cv(b.g[i]);}
 closed=cv(b.closed);lambda=cv(b.lambda);beta=cv(b.beta);t1=cv(b.t1);t0=cv(b.t0);
 design();lip();hessian();printI("oscShadow",osc(shadow));printI("oscCenter",osc(center));
 assert((ln2/(1-.0125_q*ln2)).h<(.69922_q).l);
 // Joint KL via Taylor: entries >= .005356288 (open), .108 (closed).
 // Sum of squared signed differences <= 2 rad^2.
 I k0=1/(ln2*(.108_q-rad));
 assert(rad.h<(.0007_q).l);
 I loss0=debit[0]+sq(rad)*k0;
 I loss1=debit[1]+sq(rad)*(osc(shadow)+norm1(offset)+.69922_q*sq(bLip)*.125_q);
 I sig=.3_q*lambda+beta*(1-h2)-t1+t0+loss1-loss0-rad*osc(center);
 assert(sig.l>0&&beta.l>=0&&lambda.l>=0&&beta.h<=one);
 I lo=.8_q*(t1-loss1)+.2_q*(t0-loss0);
 printI("nominalAdjustedLower",lo);
 I certgap=lo-baseU-graderr;
 printI("gap",certgap);printI("S",certgap/.0036_q);
 for(prevG=0;prevG<=1;prevG++)for(G=0;G<=1;G++)for(U=0;U<=1;U++){
  cells=0;depth=0;worst=INT64_MAX;
  I full(0,one);check({full,prevG?full:I(0),prevG?full:I(0),full},0);
  printf("%d%d%d cells=%lld depth=%d worst=%.14g\n",prevG,G,U,cells,depth,pt(worst).low());
 }
 printf("Checked %lld boxes. ",countBoxes);if(certgap.l<=0){puts("No gap");return 3;}
 puts("PASS"); return 0;
}
