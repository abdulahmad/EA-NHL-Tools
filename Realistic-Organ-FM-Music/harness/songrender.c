#include <stdio.h>
#include <stdlib.h>
#include "game.h"
#include "rom.h"
#include "z80.h"
extern uint64_t frame_base, t68k; extern FILE *ymlog;
void p_initialZ80(void); void play_sfx_or_music_track(uint16_t n); void p_music_vblank(void); int song_playing(void);
#define FRAME 896040ull
static void endframe(void){ uint64_t end=frame_base+FRAME; if(end>z80.now) z80_relay_run((uint32_t)(end-z80.now)); frame_base=end; t68k=0; z80_relay_frame(); }
int main(int argc,char**argv){
  if(argc<5){fprintf(stderr,"rom song frames out\n");return 1;}
  if(!rom_load(argv[1])){fprintf(stderr,"rom\n");return 2;}
  int song=strtol(argv[2],0,0), frames=atoi(argv[3]);
  ymlog=fopen(argv[4],"w");
  if(argc>5){ uint8_t*p=(uint8_t*)rom_ptr(0x2C248+11*32); for(int i=0;i<30;i++){unsigned b; sscanf(argv[5]+2*i,"%2x",&b); p[i]=(uint8_t)b;} }
  z80_relay_power_on();
  p_initialZ80(); endframe(); endframe();
  play_sfx_or_music_track((uint16_t)song);
  int ended=-1;
  for(int f=0;f<frames;f++){ p_music_vblank(); endframe(); if(ended<0 && !song_playing()) ended=f; }
  fprintf(ymlog,"%llu E 0\n",(unsigned long long)frame_base);
  fprintf(stderr,"song %x ended at frame %d\n",song,ended);
  fclose(ymlog); return 0; }
