/* render a YM2612 write log ("mclk port value" lines; R = reset, E = end) through Nuked-OPN2 (YM2612 mode) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ym3438.h"
int main(int argc,char**argv){
  if(argc<3){fprintf(stderr,"log out.f32\n");return 1;}
  FILE*in=fopen(argv[1],"r"),*out=fopen(argv[2],"wb");
  static ym3438_t chip; OPN2_SetChipType(ym3438_mode_ym2612); OPN2_Reset(&chip);
  unsigned long long cyc=0,t; char kind[8]; unsigned v; int sub=0; long acc[2]={0,0};
  long n=0;
  while(fscanf(in,"%llu %7s %u",&t,kind,&v)==3){
    unsigned long long target=t/42;
    while(cyc<target){ Bit16s b[2]; OPN2_Clock(&chip,b); acc[0]+=b[0]; acc[1]+=b[1]; cyc++;
      if(++sub==24){ float f[2]={acc[0]/(24.f*256.f), acc[1]/(24.f*256.f)}; fwrite(f,4,2,out); acc[0]=acc[1]=0; sub=0; n++; } }
    if(kind[0]=='R') OPN2_Reset(&chip);
    else if(kind[0]=='E') break;
    else OPN2_Write(&chip,(unsigned)atoi(kind),(Bit8u)v);
  }
  fclose(out); fprintf(stderr,"%ld samples at 53267 Hz\n",n); return 0; }
