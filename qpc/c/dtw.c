#include <float.h>
#include <math.h>
/* DTW between two sequences of k-dim features (row-major); writes path for each b index the matched a index (median). */
void dtw(const float *a, int n, const float *b, int m, int k, int *match, float *D, float band, float pen){
  for(int i=0;i<n;i++)for(int j=0;j<m;j++){
    float u=(float)i/(n-1)-(float)j/(m-1); if(u<0)u=-u; if(u>band){D[i*m+j]=1e30f;continue;}
    float c=0;for(int t=0;t<k;t++){float d=a[i*k+t]-b[j*k+t];c+=d*d;}c=sqrtf(c);
    float best;
    if(i==0&&j==0)best=0;else{best=FLT_MAX;
      if(i>0&&D[(i-1)*m+j]<best)best=D[(i-1)*m+j]+pen*c;
      if(j>0&&D[i*m+j-1]<best)best=D[i*m+j-1]+pen*c;
      if(i>0&&j>0&&D[(i-1)*m+j-1]<best)best=D[(i-1)*m+j-1];}
    D[i*m+j]=best+c;}
  int i=n-1,j=m-1; for(int x=0;x<m;x++)match[x]=-1;
  while(1){ if(match[j]<0||i<match[j])match[j]=i; if(i==0&&j==0)break;
    if(i==0){j--;continue;} if(j==0){i--;continue;}
    float a1=D[(i-1)*m+j-1],a2=D[(i-1)*m+j],a3=D[i*m+j-1];
    if(a1<=a2&&a1<=a3){i--;j--;}else if(a2<a3)i--;else j--; }
}
