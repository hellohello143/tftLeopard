/* Exact integer region sufficient statistics for the existing marker features.
 * Portable C11 CPU implementation. Inputs are prevalidated by Python and
 * bounded again here; no threading, file/network operations or model changes. */
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef struct { int64_t sq; int32_t v[7]; } Cell;
static double rs(const Cell *s,size_t stride,int l,int t,int r,int b,int c){
  const Cell *a=&s[(size_t)b*stride+r],*d=&s[(size_t)t*stride+l],
             *x=&s[(size_t)b*stride+l],*y=&s[(size_t)t*stride+r];
  if(c==7)return (double)(a->sq-x->sq-y->sq+d->sq);
  return (double)((int64_t)a->v[c]-x->v[c]-y->v[c]+d->v[c]);
}
int region_stats_rgb8(const uint8_t *rgb,int h,int w,const int32_t *boxes,int n,float *out){
  if(!rgb||!boxes||!out||h<1||w<1||h>8192||w>8192||n<0||n>1000000||
        (int64_t)h*w>2500000)return -1;
  const size_t stride=(size_t)w+1,N=stride*((size_t)h+1);
  Cell *s=(Cell *)malloc(sizeof(Cell)*N);if(!s)return -2;
  memset(s,0,sizeof(Cell)*stride);memset(out,0,sizeof(float)*8*(size_t)n);
  for(int y=0;y<h;y++){
    const uint8_t *src=rgb+(size_t)y*w*3;
    Cell *dst=s+((size_t)y+1)*stride;const Cell *up=dst-stride;
    memset(dst,0,sizeof(Cell));int32_t acc[7]={0};int64_t sq=0;
    for(int x=0;x<w;x++){
      const uint8_t *p=src+(size_t)x*3;int r=p[0],g=p[1],b=p[2],raw=r+g+b;
      int max=r>g?r:g;if(b>max)max=b;int min=r<g?r:g;if(b<min)min=b;
      acc[0]+=r;acc[1]+=g;acc[2]+=b;acc[3]+=raw<=145;acc[4]+=max-min>=67;
      if(x+1<w)acc[5]+=abs(raw-((int)p[3]+p[4]+p[5]));
      if(y+1<h){const uint8_t*q=p+(size_t)w*3;acc[6]+=abs(raw-((int)q[0]+q[1]+q[2]));}
      sq+=(int64_t)raw*raw;Cell *d=dst+x+1;const Cell*u=up+x+1;
      d->sq=sq+u->sq;for(int k=0;k<7;k++)d->v[k]=acc[k]+u->v[k];
    }
  }
  for(int i=0;i<n;i++){
    int l=boxes[4*i],t=boxes[4*i+1],r=boxes[4*i+2],b=boxes[4*i+3];
    if(l<0||l>w||r<0||r>w||t<0||t>h||b<0||b>h){free(s);return -3;}
    int bw=r-l,bh=b-t;if(bw<=0||bh<=0)continue;double area=(double)bw*bh;
    float *o=out+8*i;double sum=0;
    for(int k=0;k<3;k++){double v=rs(s,stride,l,t,r,b,k);sum+=v;o[k]=(float)(v/area/255.0);}
    double m=sum/area,var=rs(s,stride,l,t,r,b,7)/area-m*m;
    o[3]=(float)(sqrt(var>0?var:0)/765.0);
    o[4]=(float)(rs(s,stride,l,t,r,b,3)/area);
    o[5]=(float)(rs(s,stride,l,t,r,b,4)/area);
    if(bw>1)o[6]=(float)(rs(s,stride,l,t,r-1,b,5)/((bw-1.)*bh)/765.);
    if(bh>1)o[7]=(float)(rs(s,stride,l,t,r,b-1,6)/(bw*(bh-1.))/765.);
  }
  free(s);return 0;
}
