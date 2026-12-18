// Each includer first imports exactly one of the original proof headers.
#ifdef NDEBUG
#error "Assertions must be enabled"
#endif
using V=std::array<I,4>;
using Mat=std::array<V,8>; // row=(4*u+2*e+z), column=(2*x'+z')
I unitBox(0,one);
I sym(I a){return I(-a.h,a.h);}
I norm1(I a){return pt(max(-a.l,a.h));}
I osc(V a){ // the TV support function. Never subtract two different copies of the same entry.
 L out=0;for(int i=0;i<4;++i)for(int j=0;j<4;++j)if(i!=j)out=max(out,(a[i]-a[j]).h);
 return pt(out);
}
I osc(Mat M){I r;for(auto v:M)r=r+osc(v);return r;}
void printI(const char* name,I x){
 printf("%s dyad [%lld,%lld]/2^%d [%.14g,%.14g]\n",name,(long long)x.l,(long long)x.h,PREC,x.low(),x.high());
}
void init(){
 checkconst();assert(shift(-1)==-1);
 // exact logarithmic tail for |z|<=1/3, 2 * 3^-35/(35*(1-1/9)) < 1 ulp
 W power=1; for(int i=0;i<35;i++)power*=3;assert(W(18)*one < W(35)*8*power);
 I b[4]={.28_q,.32_q,.38_q,.42_q};
 for(int i=0;i<4;i++){
  I v=b[i]*b[i]*(3-2*b[i]),n=i<2?.028_q:.216_q;
  I s=i<2?al0+(i%2)*da:al1+(i%2)*db; assert(clip(v,s).l>0);
  I p=n+(1-2*n)*v;
  if(i>=2)p=1-p;
  I pn=.208583424_q+(i/2)*.391693568_q+(i%2)*(i<2?.047547392_q:-.032698624_q);
  assert(clip(pn,p).l>0);
 }
}
