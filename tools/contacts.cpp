#include <cmath>
#include <algorithm>
#include <vector>
using std::min;using std::max;
struct V { double x,y,z; V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};} V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};} V operator*(double b)const{return {x*b,y*b,z*b};}};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct T {V p[3];};
struct Bound{double l,r,f,b,d,u;Bound(T a){
 V x=a.p[0],y=a.p[1],z=a.p[2];l=min(x.x,min(y.x,z.x));r=max(x.x,max(y.x,z.x));f=min(x.y,min(y.y,z.y));b=max(x.y,max(y.y,z.y));d=min(x.z,min(y.z,z.z));u=max(x.z,max(y.z,z.z)); }
 bool hits(Bound o)const{return l<=o.r&&o.l<=r&&f<=o.b&&o.f<=b&&d<=o.u&&o.d<=u;}};
// Solve against one triangle. Parallel or coplanar edges are ignored.
double mt(V o,V d,const T& t) {
 auto a=t.p[0],e=t.p[1]-a,f=t.p[2]-a;
 auto p=cross(d,f);double det=dot(e,p);
 if(std::abs(det)<=1e-12)return -1.;
 auto h=o-a;double u=dot(h,p)/det;if(u<0||u>1)return -1.;
 auto q=cross(h,e);double v=dot(d,q)/det;if(v<0||u+v>1)return -1.;
 return dot(f,q)/det;
}
int intersection(T a,T b,V* points) {
 int n=0;
 for(int i=0;i<3;i++) {
 V x=a.p[i],d=a.p[(i+1)%3]-x;
 double t=mt(x,d,b);
 if(t>=0&&t<=1)points[n++]=x+d*t;
 }
 return n;
}
// Orthographic depth buffer per view. Both sides participate, including
// silhouette surfaces without their transparent material or outline pass.
void vis(const T* arr,int n,V* basis,double*buf,int size) {
 for(int i=0;i<n;i++){
   V s[3];
   for(int j=0;j<3;j++) {
    auto a=arr[i].p[j];
    s[j]={dot(a,basis[0])+size*.5,dot(a,basis[1])+size*.5,dot(a,basis[2])};
   }
   auto a=s[0],b=s[1],c=s[2];
   int L=max(0,(int)ceil(min(a.x,min(b.x,c.x)))),R=min(size-1,(int)floor(max(a.x,max(b.x,c.x))));
   int D=max(0,(int)ceil(min(a.y,min(b.y,c.y)))),U=min(size-1,(int)floor(max(a.y,max(b.y,c.y))));
   if(L>R||D>U)continue;
   auto v=b-a,w=c-a;
   double denom=v.x*w.y-v.y*w.x;
   if(std::abs(denom)<1e-10)continue;
   for(int y=D;y<=U;y++)for(int x=L;x<=R;x++){
     double alpha=((x-a.x)*w.y-(y-a.y)*w.x)/denom, beta=(v.x*(y-a.y)-v.y*(x-a.x))/denom;
     if(alpha<0||beta<0||alpha+beta>1)continue;
     auto &z=buf[y*size+x];z=max(z,a.z+alpha*v.z+beta*w.z);
   }
 }
}
// Segment midpoint, length and approximate exposed-view count per triangle pair.
// The Python caller allocates one row of seven doubles per potential hit.
extern "C" int scan(const T* cap,int n,const T* hero,int m,double* out,int capacity,V* dirs,int vcount,int size,double tol) {
 std::vector<Bound> cb,hb;
 for(int i=0;i<n;i++)cb.emplace_back(cap[i]);for(int j=0;j<m;j++)hb.emplace_back(hero[j]);
 int cnt=0;
 for(int i=0;i<n;i++)for(int j=0;j<m;j++) {
    if(!cb[i].hits(hb[j]))continue;
    V pts[6];
    int k=intersection(cap[i],hero[j],pts);k+=intersection(hero[j],cap[i],pts+k);
    if(k<2)continue;
    double d=0;V avg;
    for(int x=0;x<k;x++)for(int y=x+1;y<k;y++){
      V v=pts[x]-pts[y];double ds=dot(v,v);
      if(ds>d){d=ds;avg=(pts[x]+pts[y])*.5;}
    }
    if(d<1e-16)continue;
    if(cnt>=capacity)return -1;
    double* r=out+(cnt++)*7;r[0]=i;r[1]=j;r[2]=avg.x;r[3]=avg.y;r[4]=avg.z;r[5]=sqrt(d);r[6]=0;
 }
 std::vector<double> z(size*size);
 for(int k=0;k<vcount;k++) {
    std::fill(z.begin(),z.end(),-1e7);V* basis=dirs+3*k;
    vis(cap,n,basis,z.data(),size);vis(hero,m,basis,z.data(),size);
    for(int i=0;i<cnt;i++){
      double* r=out+i*7;V a={r[2],r[3],r[4]};
      int x=std::round(dot(a,basis[0])+size*.5), y=std::round(dot(a,basis[1])+size*.5);
      if(x<0||y<0||x>=size||y>=size)continue;
      double off=z[y*size+x]-dot(a,basis[2]);if(std::abs(off)<tol)r[6]+=1;
    }
 }
 return cnt;
}
