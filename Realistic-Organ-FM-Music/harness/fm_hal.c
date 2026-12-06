/* harness HAL: relay wired, YM writes logged with their master-clock time */
#include <stdint.h>
#include <stdio.h>
#include "hal.h"
#include "z80.h"
static uint16_t sr = 0x2700;
uint64_t frame_base, t68k;
FILE *ymlog;
#define BUS_ACCESS 56
static void relay_now(void){ uint64_t now=frame_base+t68k; if(now>z80.now) z80_relay_run((uint32_t)(now-z80.now)); }
uint8_t vdp_hv8(void){return 0;} uint16_t vdp_hv16(void){return 0;} uint16_t vdp_status(void){return 0;} uint16_t vdp_read(void){return 0;}
void hal_wait_vblank(void){}
void vdp_ctrl(uint32_t v){(void)v;} void vdp_ctrl16(uint16_t v){(void)v;} void vdp_data(uint16_t v){(void)v;} void vdp_data32(uint32_t v){(void)v;}
void psg_write(uint8_t v){(void)v;}
void z80_busreq(uint16_t v){ t68k+=BUS_ACCESS; relay_now(); z80_relay_busreq(v);}
uint8_t z80_busack(void){ t68k+=BUS_ACCESS; relay_now(); return 0;}
void z80_reset(uint16_t v){ t68k+=BUS_ACCESS; relay_now(); z80_relay_reset(v);}
uint8_t z80_ram_read8(uint16_t off){ t68k+=BUS_ACCESS; relay_now(); return z80_ram[off&0x1FFF];}
void z80_ram_write8(uint16_t off,uint8_t v){ t68k+=BUS_ACCESS; relay_now(); z80_ram[off&0x1FFF]=v;}
uint8_t sram_read8(uint32_t off){(void)off;return 0;} void sram_write16(uint32_t off,uint16_t v){(void)off;(void)v;}
uint8_t pad_read(uint32_t port){(void)port;return 0x7F;}
uint8_t test_pad_extra[4]; uint8_t pad_extra(int pad){(void)pad;return 0;}
void pad_write(uint32_t port,uint8_t v){(void)port;(void)v;}
uint16_t cpu_get_sr(void){return sr;} void cpu_set_sr(uint16_t v){sr=v;}
uint32_t io_read32(uint32_t a){(void)a;return 0;} uint16_t io_read16(uint32_t a){(void)a;return 0;}
void tmss_write(uint32_t v){(void)v;}
void z80_ym_port(int port,uint8_t value){ if(ymlog) fprintf(ymlog,"%llu %d %u\n",(unsigned long long)z80.zc,port,value);}
void z80_ym_reset(void){ if(ymlog) fprintf(ymlog,"%llu R 0\n",(unsigned long long)z80.now);}
