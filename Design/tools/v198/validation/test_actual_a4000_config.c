#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#include "p4000_a4000_profile.h"
#include "boards.h"
#include "A64.h"
#include "actual_devicetree_rom.h"
#define PISTORM4000 1
#define D(x)
#define kprintf(...) ((void)0)
enum {INTENA=0xdff09a,INTREQ=0xdff09c,INTENAR=0xdff01c,INTREQR=0xdff01e,CIAAPRA=0xbfe001,CIABPRB=0xbfd100};
typedef struct {uint64_t hi,lo;} uint128_t;
struct M68KState {struct {unsigned ARM;} INT;};
static struct M68KState mock_m68k;
static struct {uint16_t INTENA,INTREQ;unsigned ARMPending;} INT_shadow;
int fast_page0,block_c0,rom_mapped,overlay,swap_df0_with_dfx,spoof_df0_id,move_slow_to_chip,zorro_disable;
static unsigned board_idx,reads,writes,maps,checks,scenarios,last_size;
static uint64_t last_address,last_value;
static struct ExpansionBoard *board[4];
static jmp_buf env;static bool expected_stop;
#define CHECK(c) do{checks++;if(!(c)){fprintf(stderr,"FAIL line %u: %s\n",__LINE__,#c);exit(1);}}while(0)
_Noreturn void p4000_unsupported(const char *why){if(expected_stop)longjmp(env,1);fprintf(stderr,"unexpected stop: %s\n",why);exit(2);}
void mmu_map(uintptr_t p,uintptr_t v,uintptr_t n,uint32_t l,uint32_t h){CHECK(false);}
#define BUS(N) static uint##N##_t ps_read_##N(uint64_t a){reads++;last_address=a;last_size=N/8;return (uint##N##_t)0x123456789abcdef0ULL;} static void ps_write_##N(uint64_t a,uint64_t v){writes++;last_address=a;last_value=v;last_size=N/8;}
BUS(8) BUS(16) BUS(32) BUS(64)
static uint128_t ps_read_128(uint64_t a){reads++;last_address=a;last_size=16;return (uint128_t){1,2};}
static void ps_write_128(uint64_t a,uint128_t v){writes++;last_address=a;last_value=v.hi;last_size=16;}
#include "actual_config.inc"
static void map_board(struct ExpansionBoard *b){CHECK(p4000_a4000_virtual_map(b->map_base,0x20000));maps++;}
static struct ExpansionBoard disabled={.enabled=0};
static struct ExpansionBoard first={.rom_file=devicetree_bin,.rom_size=sizeof devicetree_bin,.is_z3=1,.enabled=1,.map=map_board};
static struct ExpansionBoard second={.rom_file=devicetree_bin,.rom_size=sizeof devicetree_bin,.is_z3=1,.enabled=1,.map=map_board};
static void reset(void){p4000_config_reset();board[0]=&disabled;board[1]=&first;board[2]=&second;board[3]=NULL;board_idx=0;reads=writes=maps=0;zorro_disable=0;}
int main(void){uint64_t v,w;
 reset();scenarios++;
 for(unsigned reg=0;reg<0x40;reg+=4){unsigned before=reads;CHECK(SYSReadValFromAddr(&v,NULL,1,0xff000000+reg));CHECK(SYSReadValFromAddr(&w,NULL,1,0xff000100+reg));CHECK(((v&0xf0)|(w>>4))==((devicetree_bin[reg]&0xf0)|(devicetree_bin[reg+2]>>4)));CHECK(reads==before);}
 CHECK(board_idx==1);
 for(unsigned bytes=1;bytes<=16;bytes*=2)for(unsigned off=0;off<0x200;off++){
  scenarios++;unsigned before=reads;v=w=0;CHECK(SYSReadValFromAddr(&v,&w,bytes,0xff000000+off));uint64_t hi=0,lo=0;
  for(unsigned i=0;i<bytes;i++){unsigned lane=off+i;unsigned idx=lane<=0x7c&&!(lane&3)?lane:lane>=0x100&&lane<=0x17c&&!(lane&3)?lane-0xfe:UINT32_MAX;uint8_t x=idx<sizeof devicetree_bin?devicetree_bin[idx]:0xff;if(i<8)hi=(hi<<8)|x;else lo=(lo<<8)|x;}
  CHECK(v==hi);if(bytes==16)CHECK(w==lo);CHECK(reads==before);
 }
 const uint32_t physical[]={0,0x1fffff,0x200000,0x9fffff,0xbfe001,0xdff006,0xe80000,0xe80044,0xe8ffff,0xf00000,0xff010000,0x01000000,0x07ffffff,0x10000000,0x40000000,0x7fffffff};
 for(unsigned i=0;i<sizeof physical/sizeof physical[0];i++)for(unsigned size=1;size<=16;size*=2){
  scenarios++;unsigned r=reads,t=writes;CHECK(SYSReadValFromAddr(&v,&w,size,physical[i]));CHECK(reads==r+1&&last_address==physical[i]&&last_size==size);CHECK(SYSWriteValToAddr(0x1234,0x5678,size,physical[i]));CHECK(writes==t+1&&last_address==physical[i]&&last_size==size);
 }
 scenarios++;unsigned t=writes;CHECK(SYSWriteValToAddr(0x12,0,1,0xff000048));CHECK(board_idx==1&&maps==0);CHECK(SYSWriteValToAddr(0x40,0,1,0xff000044));CHECK(first.map_base==0x40120000&&board_idx==2&&maps==1&&writes==t);
 CHECK(SYSWriteValToAddr(0x5000,0,2,0xff000044));CHECK(second.map_base==0x50000000&&board_idx==3&&maps==2&&writes==t);
 for(unsigned size=1;size<=16;size*=2){scenarios++;unsigned r=reads;CHECK(SYSReadValFromAddr(&v,&w,size,0xff000000));CHECK(reads==r+1&&last_address==0xff000000);CHECK(SYSWriteValToAddr(0x2000,0,size,0xff000044));CHECK(writes==++t&&last_address==0xff000044);}
 reset();scenarios++;CHECK(SYSWriteValToAddr(0,0,1,0xff00004c));CHECK(board_idx==2&&!maps);CHECK(SYSWriteValToAddr(0,0,1,0xff00004c));CHECK(board_idx==3&&!maps);
 reset();scenarios++;expected_stop=true;if(!setjmp(env)){SYSWriteValToAddr(0x4000,0,4,0xff000044);CHECK(false);}expected_stop=false;CHECK(!maps&&!writes);
 reset();zorro_disable=1;scenarios++;CHECK(SYSReadValFromAddr(&v,&w,1,0xff000000));CHECK(reads==1);CHECK(SYSWriteValToAddr(0x4000,0,2,0xff000044));CHECK(writes==1&&!maps);
 reset();for(unsigned i=0;i<2;i++){scenarios++;expected_stop=true;if(!setjmp(env)){if(i)SYSWriteValToAddr(0,0,1,0x200000000ULL);else SYSReadValFromAddr(&v,&w,1,0x200000000ULL);CHECK(false);}expected_stop=false;CHECK(!reads&&!writes);}
 printf("ACTUAL_A4000_CONFIG_PASS|scenarios=%u|checks=%u\n",scenarios,checks);return 0;
}
