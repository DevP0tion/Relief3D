/* 픽셀 윤곽을 가장 적은 수의 곧은 선분으로 나눈다. 가능한 분할 가운데 (선분 수 + 어긋난 정도)가 가장 작은 것을 고른다 */
#define _USE_MATH_DEFINES
#include <math.h>
#include <stdlib.h>
#include <string.h>
/* n: 점 수(닫힌 경로, 첫 점이 모서리), p: x,y (n개), tol: 허용 거리, cut: 결과 분할 위치(최대 n), 반환: 분할 수 */
#ifdef _WIN32
__declspec(dllexport)
#endif
int split(int n,const double*p,double tol,double w45,double we,int*cut,double*total){
    double*mx=malloc(sizeof(double)*n),*my=malloc(sizeof(double)*n); 
    for(int i=0;i<n;i++){ int j=(i+1)%n; mx[i]=(p[2*i]+p[2*j])/2; my[i]=(p[2*i+1]+p[2*j+1])/2; }
    double*best=malloc(sizeof(double)*(n+1)); int*prev=malloc(sizeof(int)*(n+1)); for(int i=0;i<=n;i++){ best[i]=1e18; prev[i]=-1; } best[0]=0;
    for(int i=0;i<n;i++){
        if(best[i]>1e17) continue;
        double sx=0,sy=0,sxx=0,syy=0,sxy=0; int fail=0;
        for(int j=i+1;j<=n;j++){
            double x=mx[j-1],y=my[j-1]; sx+=x; sy+=y; sxx+=x*x; syy+=y*y; sxy+=x*y; int k=j-i; double cx=sx/k,cy=sy/k; double a=sxx/k-cx*cx,b=sxy/k-cx*cy,c=syy/k-cy*cy;
            double t; if(k==1){ int q=j%n; t=atan2(p[2*q+1]-p[2*i+1],p[2*q]-p[2*i]); } else t=0.5*atan2(2*b,a-c);
            double dg=t*180/M_PI, r=dg-45*round(dg/45); double s=sin(t),co=cos(t);
            /* 45도 배수에 가까우면 그 방향으로 맞춰 본다 */
            double lim=atan2(0.8,k)*180/M_PI; if(lim>11) lim=11; int snap=0; if(fabs(r)<=lim){ double t2=round(dg/45)*M_PI/4; double s2=sin(t2),c2=cos(t2),m=0,off=0; for(int q=i;q<j;q++) off+=-s2*mx[q]+c2*my[q]; off/=k; for(int q=i;q<j;q++){ double e=fabs(-s2*mx[q]+c2*my[q]-off); if(e>m) m=e; } if(m<=tol){ snap=1; s=s2; co=c2; cx=0; cy=0; double ox=-s2*off, oy=c2*off; cx=ox; cy=oy; } }
            double m=0,se=0; for(int q=i;q<j;q++){ double e=fabs(-s*(mx[q]-cx)+co*(my[q]-cy)); if(e>m) m=e; se+=e*e; }
            if(m>tol){ if(++fail>6) break; continue; }
            double cost=best[i]+1+(snap?0:w45)+we*se; if(cost<best[j]-1e-9){ best[j]=cost; prev[j]=i; }
        }
    }
    *total=best[n]; int m=0,j=n; int*tmp=malloc(sizeof(int)*(n+1)); while(j>0){ tmp[m++]=prev[j]; j=prev[j]; } for(int i=0;i<m;i++) cut[i]=tmp[m-1-i];
    free(mx);free(my);free(best);free(prev);free(tmp); return m;
}
