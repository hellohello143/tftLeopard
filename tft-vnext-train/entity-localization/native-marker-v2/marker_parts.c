/* Source-local C11 primitives: frozen marker shape features and dark stripes.
   Comparisons and bounds duplicate existing v2; no learned model here. */
#include <math.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
static int bright(const uint8_t *rgb,int w,int x,int y0,int y1,int mode){
  if(mode){int y=mode==1?y0:y1-1;const uint8_t*p=rgb+((size_t)y*w+x)*3;return (int)p[0]+p[1]+p[2]>264;}
  double s=0;
  for(int y=y0;y<y1;y++){
    const uint8_t*p=rgb+((size_t)y*w+x)*3;s+=((int)p[0]+p[1]+p[2])/3.0;
  }
  return s/(y1-y0)>88.;
}
int mask_and_raw(const uint8_t *rgb,int h,int w,uint8_t *mask,int16_t *raw){
  if(!rgb||!mask||!raw||h<1||w<1||h>8192||w>8192)return -1;
  size_t n=(size_t)h*w;
  for(size_t i=0;i<n;i++){
    int r=rgb[i*3],g=rgb[i*3+1],b=rgb[i*3+2];
    mask[i]=(g>75&&g-r>23&&g-b>9)||(r>100&&r-g>26&&r-b>23);raw[i]=(int16_t)(r+g+b);
  }
  return 0;
}
int component_parts(const uint8_t *rgb,const int32_t *labels,int h,int w,const int32_t *data,int n,float *base,float *dark){
  if(!rgb||!labels||!data||!base||!dark||h<1||w<1||h>8192||w>8192||n<0||n>1000000)return -1;
  for(int i=0;i<n;i++){
    const int32_t *d=data+5*i;int id=d[0],x=d[1],y=d[2],u=d[3],v=d[4],bw=u-x,bh=v-y;
    if(bw<6||bw>100||bh<1||bh>16||x<0||y<0||u>w||v>h||id<1)return -2;
    int counts_x[100]={0},counts_y[16]={0},sum=0;
    for(int yy=y;yy<v;yy++)for(int xx=x;xx<u;xx++)if(labels[(size_t)yy*w+xx]==id){counts_x[xx-x]++;counts_y[yy-y]++;sum++;}
    double mx=(double)sum/bw,my=(double)sum/bh,vx=0,vy=0;
    for(int k=0;k<bh;k++){double off=counts_y[k]-my;vy+=off*off;}
    for(int k=0;k<bw;k++){double off=counts_x[k]-mx;vx+=off*off;}
    float *b=base+8*i;b[0]=(float)bw;b[1]=(float)bh;b[2]=(float)((double)bw/bh);b[3]=(float)((double)sum/(bw*bh));
    b[4]=(float)(sqrt(vy/bh)/(my+1e-6));b[5]=(float)(sqrt(vx/bw)/(mx+1e-6));b[6]=(float)((x+u)/2./w);b[7]=(float)((y+v)/2./h);
    int ya=y>2?y-2:0,yb=v+2<h?v+2:h,lo=x>60?x-60:0,hi=u+60<w?u+60:w;
    for(int mode=0;mode<3;mode++){
      int left=0,right=0;
      for(int xx=x-1;xx>=lo;xx--){if(bright(rgb,w,xx,ya,yb,mode))break;left++;}
      for(int xx=u;xx<hi;xx++){if(bright(rgb,w,xx,ya,yb,mode))break;right++;}
      dark[6*i+2*mode]=(float)((double)left/bw);dark[6*i+2*mode+1]=(float)((double)right/bw);
    }
  }
  return 0;
}
