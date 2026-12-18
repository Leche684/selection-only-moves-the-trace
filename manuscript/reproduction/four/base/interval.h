// Integer interval arithmetic. All endpoints in units 2^-F.
// No floating point comparisons in proof, signed 64 checked, products exact 128.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <array>
#include <cstdint>
#include <cassert>
using namespace std;
#ifndef PREC
#define PREC 47
#endif
using L=int64_t;
using W=__int128;
constexpr L one=L(1)<<PREC;
L checked(W x){if(x>INT64_MAX || x< -INT64_MAX){fprintf(stderr,"overflow\n");abort();}return L(x);}
L flo(W a,L b){assert(b>0);return checked(a>=0?a/b:-((-a+b-1)/b));}
L shift(W a){return checked(a>>PREC);}
struct I{
 L l,h;
 I(L a=0):l(checked(W(a)*one)),h(l){}
 I(L a,L b):l(a),h(b){assert(a<=b && a>=-INT64_MAX);}
 double low()const{return double(l)/one;} double high()const{return double(h)/one;}
};
I rat(L a,L b){return I(flo(W(a)*one,b),-flo(-W(a)*one,b));}
I dec(const char*s){
 bool neg=*s=='-'; if(neg)++s; L a=0,b=1; bool point=false;
 for(;*s;++s) if(*s=='.')point=true;else{assert(*s>='0'&&*s<='9');a=checked(10*W(a)+(*s-'0'));if(point)b=checked(W(10)*b);}
 return rat(neg?-a:a,b);
}
I operator""_q(const char*s){return dec(s);}
I hull(I a,I b){return I(min(a.l,b.l),max(a.h,b.h));}
I clip(I a,I b){return I(max(a.l,b.l),min(a.h,b.h));}
I operator+(I a,I b){return I(checked(W(a.l)+b.l),checked(W(a.h)+b.h));}
I operator-(I a){return I(-a.h,-a.l);}
I operator-(I a,I b){return a+(-b);}
I operator*(I a,I b){
 W p=W(a.l)*b.l,q=W(a.h)*b.h,u=W(a.l)*b.h,v=W(a.h)*b.l;
 return I(shift(min(min(p,q),min(u,v))),-shift(-max(max(p,q),max(u,v))));
}
I sq(I a){I b=a*a;return I(max(L(0),b.l),b.h);}
I operator/(I a,I b){assert(b.l>0);
 return I(flo(W(a.l)*one,a.l>=0?b.h:b.l),-flo(-W(a.h)*one,a.h>=0?b.l:b.h));}
I pt(L a){return I(a,a);}
I mid(I a){return pt(checked((W(a.l)+a.h)/2));}
I ln2=hull(.69314718055994530_q,.69314718055994532_q);
I atanh2(I z){ // |z|<=1/3. 2*z^35/(35*(1-z^2)) < 2^-55
 assert(max(-z.l,z.h)<=rat(1,3).h);
 I v=0; I zz=sq(z);
 static I c[17];static bool init=false;
 if(!init){for(int k=0;k<17;k++)c[k]=rat(2,2*k+1);init=true;}
 for(int k=16;k>=0;k--)v=c[k]+zz*v;
 return z*v+I(-1,1);
}
I lg1(L x){
 assert(x>0); int k=0;
 while(x<one){x*=2;--k;} while(x>=2*one){assert(x%2==0); x/=2;++k;}
 return k+atanh2(rat(x-one,x+one))/ln2;
}
I lg(I x){return I(lg1(x.l).l,lg1(x.h).h);}
I hpoint(L x){if(x==0||x==one)return 0;return -pt(x)*lg1(x)-pt(one-x)*lg1(one-x);}
I H(I x){I v=hull(hpoint(x.l),hpoint(x.h));if(x.l<=one/2&&x.h>=one/2)v.h=one;return v;}
I hp(I x){return lg(1-x)-lg(x);}
I hpp(I x){return -I(1)/(ln2*(.25_q-sq(x-.5_q)));}
const I al0=.191296_q,al1=.323456_q,da=.050368_q,db=.057568_q;
template<class T> struct Law{ T p,a,b; };
template<class T> Law<T> predict(T r,T y,T z,int gate){
 // y,z are joint masses for e=0,Z=1 and e=1,Z=1.
 if(!gate){T a=.216_q+.568_q*r;return {T(.5_q),a,1-a};}
 T c=al0*(1-r)+da*y, d=al1*r+db*z;
 T p=.208583424_q+.391693568_q*r+.047547392_q*y-.032698624_q*z;
 return {p,(.028_q*c+.784_q*d)/(1-p),(.972_q*c+.216_q*d)/p};
}
void checkconst(){
 static_assert(PREC<=53);I l=atanh2(rat(1,3));assert(l.l<=ln2.l&&l.h>=ln2.h);
 // use the proven enclosure throughout, including rounding
 ln2=l;
 assert((1-al0).l>0);
}

