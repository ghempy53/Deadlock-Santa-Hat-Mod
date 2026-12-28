#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#define cl(x) fminf(fmaxf((x),0.f),1.f)
#define step(a,b,x) cl(((x)-(a))/((b)-(a)))
static inline int min3(float a,float b,float c){return (int)fmaxf(0,floorf(fminf(a,fminf(b,c))));}
static inline int max3(float a,float b,float c,int s){return (int)fminf(s-1,ceilf(fmaxf(a,fmaxf(b,c))));}
typedef struct {float x,y,z,nx,ny,nz,r,g,b,kind;} V;
typedef struct {int i,j,k;} F;
typedef unsigned char U;
void draw(int s, V *v,F *f,int nf,U*dst,float *depth,U*id){
 int sz=s*s;
 V *G=calloc(sz,sizeof(V));
 for(int i=0;i<sz;i++)depth[i]=-1.e7f;
 for(int n=0;n<nf;n++){
  V a=v[f[n].i],b=v[f[n].j],c=v[f[n].k];
  float bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y,det=bx*cy-by*cx;
  if(fabsf(det)<1.e-7f)continue;
  int l=min3(a.x,b.x,c.x),u=max3(a.x,b.x,c.x,s),t=min3(a.y,b.y,c.y),bot=max3(a.y,b.y,c.y,s);
  bx/=det;by/=det;cx/=det;cy/=det;
  for(int y=t;y<=bot;y++)for(int x=l;x<=u;x++){
    float dx=x-a.x,dy=y-a.y,m=cy*dx-cx*dy,h=bx*dy-by*dx,j=1-m-h;
    if(m<-.00001f||h<-.00001f||j<-.00001f)continue;
    int i=y*s+x;
#define get(k) (j*a.k+m*b.k+h*c.k)
    float z=get(z);if(z<=depth[i])continue;
    depth[i]=z;id[i]=(int)a.kind;
    G[i]=(V){x,y,z,get(nx), get(ny), get(nz),get(r),get(g),get(b),a.kind};
  }
 }
 int ox[22],oy[22];float inv[22];
 for(int n=0;n<22;n++){float k=(float)(n+3)/25.,r=s*(.005f+.09f*k*k);ox[n]=roundf(r*cosf(n*2.39996f));oy[n]=roundf(r*sinf(n*2.39996f));inv[n]=1/r;}
 for(int i=0;i<sz;i++){
   int y=i/s,x=i-y*s;float z=depth[i],rr=(x-s*.5f)/s,dd=(y-s*.48f)/s;
   U *p=dst+i*3;
   if(z<-1e6){float b=1-1.65f*(rr*rr+dd*dd);p[0]=17+17*b;p[1]=27+21*b;p[2]=33+20*b;continue;}
   V g=G[i];float q=1/sqrtf(g.nx*g.nx+g.ny*g.ny+g.nz*g.nz+1e-8f),nx=g.nx*q,ny=g.ny*q,nz=g.nz*q;
   float occ=0;
   for(int k=0;k<22;k++){
      int xx=x+ox[k],yy=y+oy[k];if(xx<0||xx>=s||yy<0||yy>=s)continue;
      float dz=depth[xx+yy*s]-z;if(fabsf(dz)>.15f*s)continue;
      float dt=dz*inv[k],ao=(nx*ox[k]+ny*oy[k]+dz*nz)*inv[k]/sqrtf(1+dt*dt);
      occ+=cl(ao-.08f)*cl(1-fabsf(dz)*5.6f/s);
   }
   float key=cl(.14f-.46f*nx-.72f*ny+.51f*nz),fill=cl(.67f*nx+.48f*nz-.32f*ny);
   float rim=powf(cl(.72f*nx-.73f*ny-.12f*nz),3.5f)+.42f*powf(cl(-.98f*nx+.07f*ny),3);
   float base=(.38f+.57f*key+.13f*fill+.055f*nz)*(1-.72f*cl(occ*.132f));
   float hi=powf(cl(-.28f*nx-.44f*ny+.85f*nz),18.f)*(id[i]==1?11:5);
   float r=g.r*base*(.96f+key*.10f)+rim*32+hi;float gr=g.g*base+rim*34+hi;
   float b=g.b*base*(1.05f-key*.09f)+rim*32+hi;
   p[0]=fminf(r,255);p[1]=fminf(gr,255);p[2]=fminf(b,255);
 }
 free(G);
}
