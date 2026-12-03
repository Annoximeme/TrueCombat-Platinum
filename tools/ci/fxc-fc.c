/* fc: compiles one HLSL file with D3DCompile from the d3dcompiler_47.dll next to it (shadercheck.py runs it under Wine).
   x86_64-w64-mingw32-gcc -O2 -o fc.exe fxc-fc.c */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
typedef HRESULT (WINAPI *C_t)(const void*,SIZE_T,const char*,const void*,void*,const char*,const char*,UINT,UINT,void**,void**);
typedef struct I { struct V *v; } I; struct V { void *q,*a; ULONG (WINAPI *r)(I*); void *(WINAPI *p)(I*); SIZE_T (WINAPI *s)(I*); };
int main(int c,char**v){ if(c<4){printf("usage: fc <source.hlsl> <entry> <target> [flags]\n");return 2;}
 FILE*f=fopen(v[1],"rb"); if(!f){printf("cannot open %s\n",v[1]);return 1;}fseek(f,0,2);long n=ftell(f);rewind(f);char*b=malloc(n+1);fread(b,1,n,f);b[n]=0;
 HMODULE h=LoadLibraryA("d3dcompiler_47.dll"); C_t C=h?(C_t)GetProcAddress(h,"D3DCompile"):0; I*o=0,*e=0;
 if(!C){printf("d3dcompiler_47.dll not loaded\n");return 1;}
 HRESULT r=C(b,n,"tcp_dx12",NULL,NULL,v[2],v[3],(c>4?(UINT)strtoul(v[4],0,0):0)|(1<<15),0,(void**)&o,(void**)&e);
 printf("%s %s -> %s size=%d\n",v[2],v[3],r>=0?"OK":"FAIL",o?(int)o->v->s(o):0);
 if(e){printf("%.*s\n",(int)e->v->s(e),(char*)e->v->p(e));} return r<0;}
