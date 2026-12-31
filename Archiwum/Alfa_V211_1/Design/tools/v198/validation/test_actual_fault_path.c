/* Actual production function bodies are included by the runner. Only A64
 * system-register, instruction-fetch, fail-stop and hardware I/O boundaries
 * are substituted; context admission and state updates are unmodified. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <setjmp.h>
#include "p4000_emu_boundary.h"
#include "p4000_tas_trap.h"
#include "A64.h"
#include "upstream_tas_emit.inc"
void kprintf(const char *f,...) {(void)f;abort();}
static struct {unsigned P4000_kind;uint32_t P4000_pc;} guest,*__m68k_state=&guest;
static struct p4000_emu_context active_context;
static struct p4000_transport transport;
static bool active_fault,boot_phase,exception_context;
static int cache_context;
static unsigned move_slow_to_chip,block_c0,rom_mapped,overlay;
static uint64_t mock_sr,mock_next;static uint32_t mock_words[5];
static unsigned calls,fetches,enters,leaves,invalidates,critical;
static uint32_t call_address;static uint8_t call_fc,return_byte;static int backend_error;
static jmp_buf stopped;static unsigned long checks,scenarios;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAULT_PATH_FAIL line=%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static void __attribute__((noreturn)) p4000_unsupported(const char *s){(void)s;longjmp(stopped,1);}
static uint32_t mock_fetch(unsigned i){fetches++;return mock_words[i];}
static void check_core(void){}
static uint64_t p4000_bcm2837_critical_enter(void){enters++;critical=1;return 0xab;}
static void p4000_bcm2837_critical_leave(uint64_t f){CHECK(f==0xab&&critical);leaves++;critical=0;}
#define ICACHE 1
static void cache_invalidate_range(int kind,uint32_t address,unsigned n){CHECK(kind==ICACHE&&address==call_address&&n==1&&critical);invalidates++;}
int p4000_tas(struct p4000_transport *t,uint32_t address,uint8_t fc,unsigned polls,uint8_t *old){CHECK(t==&transport&&critical&&polls==1000);calls++;call_address=address;call_fc=fc;if(!backend_error)*old=return_byte;return backend_error;}
#include "integration_actual.inc"
static void reset_case(void){
 active_fault=boot_phase=exception_context=false;cache_context=0;move_slow_to_chip=block_c0=rom_mapped=overlay=0;
 guest.P4000_kind=P4000_JIT_TAS;guest.P4000_pc=0x123456;__m68k_state=&guest;
 calls=fetches=enters=leaves=invalidates=critical=0;mock_next=0;mock_sr=0;backend_error=0;
 emit(mock_words,13,2,3,4);
}
static const uint64_t jit=UINT64_C(0xfffffff000000000);
int main(void){uint64_t r[32],saved[32];
 for(unsigned sup=0;sup<2;sup++)for(unsigned v=0;v<256;v++){
  reset_case();mock_sr=sup?0x2000:0;return_byte=v;
  for(unsigned i=0;i<32;i++){r[i]=UINT64_C(0xaabbccdd98760000)+i;}
  r[13]=0x12345679;memcpy(saved,r,sizeof r);
  CHECK(setjmp(stopped)==0);CHECK(p4000_try_tas_fault(r,jit,5,0x96000005,r[13])==1);
  CHECK(calls==1&&call_address==0x12345679&&call_fc==(sup?5:1));CHECK(fetches==5&&enters==1&&leaves==1&&!critical);
  CHECK(mock_next==jit+12&&invalidates==1);CHECK(r[2]==v&&r[3]==(v|0x80u)&&r[4]==0);
  for(unsigned i=0;i<32;i++){if(i!=2&&i!=3&&i!=4)CHECK(r[i]==saved[i]);}
  scenarios++;
 }
 reset_case();for(unsigned i=0;i<32;i++)r[i]=i;r[13]=0x12345679;
 // Whole integration rejects unsuitable faults before even fetching JIT words.
 for(unsigned dfsc=0;dfsc<64;dfsc++)if(dfsc<5||dfsc>7){
  reset_case();if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000000|dfsc,r[13]);CHECK(0);}
  CHECK(!calls&&!fetches&&!enters&&!mock_next);scenarios++;
 }
 for(unsigned mode=0;mode<32;mode++)if(mode!=5){reset_case();CHECK(p4000_try_tas_fault(r,jit,mode,0x96000005,r[13])==0);CHECK(!calls&&!fetches);scenarios++;}
 for(unsigned bit=0;bit<160;bit++){
  reset_case();mock_words[bit/32]^=1u<<(bit%32);
  if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000005,r[13]);CHECK(0);}
  CHECK(!calls&&!enters&&!mock_next);scenarios++;
 }
 // Error after a single potentially side-effecting TAS is fail-stop, with no
 // register commit, instruction advancement, ordinary fallback or retry.
 reset_case();backend_error=P4000_ERR_IO;memcpy(saved,r,sizeof r);
 if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000005,r[13]);CHECK(0);}
 CHECK(calls==1&&enters==1&&leaves==0&&critical&&!mock_next&&!invalidates&&!memcmp(saved,r,sizeof r));scenarios++;
 // Every deliberately shadowed/virtual route is denied before transport.
 const uint32_t deny[]={0xe80000,0xe8ffff,0xbfd000,0xbfffff,0xdff000,0xdfffff,0xdeadbeef};
 for(unsigned i=0;i<sizeof deny/sizeof *deny;i++){
  reset_case();r[13]=deny[i];if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000005,r[13]);CHECK(0);}CHECK(!calls&&!enters);scenarios++;
 }
 reset_case();move_slow_to_chip=1;r[13]=0x10000;if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000005,r[13]);CHECK(0);}CHECK(!calls);scenarios++;
 reset_case();block_c0=1;r[13]=0xc00000;if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000005,r[13]);CHECK(0);}CHECK(!calls);scenarios++;
 reset_case();rom_mapped=overlay=1;r[13]=0x7ffff;if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000005,r[13]);CHECK(0);}CHECK(!calls);scenarios++;
 reset_case();active_fault=1;r[13]=0x10000;if(!setjmp(stopped)){p4000_try_tas_fault(r,jit,5,0x96000005,r[13]);CHECK(0);}CHECK(!calls&&!fetches);scenarios++;
 // Actual ordinary fault context must recognize EL1h JIT, preserve canonical
 // SR/FC, and never inherit that tag for a C/kernel address or other EL.
 for(unsigned sup=0;sup<2;sup++)for(unsigned kind=0;kind<=4;kind++){
  reset_case();mock_sr=(sup?0x2000:0)|1;guest.P4000_kind=kind;p4000_fault_enter(5,jit);
  CHECK(active_fault&&active_context.fc==(sup?5:1)&&active_context.guest_sr==((sup?0x2000:0)|2));
  CHECK(active_context.cycle==(kind==1?P4000_EMU_CYCLE_ORDINARY:kind==2?P4000_EMU_CYCLE_ATOMIC:P4000_EMU_CYCLE_UNKNOWN));scenarios++;
 }
 reset_case();guest.P4000_kind=P4000_JIT_ORDINARY;p4000_fault_enter(5,0xfffffe0000001000ULL);CHECK(active_context.cycle==P4000_EMU_CYCLE_UNKNOWN);scenarios++;
 reset_case();guest.P4000_kind=P4000_JIT_ORDINARY;p4000_fault_enter(0,jit);CHECK(active_context.cycle==P4000_EMU_CYCLE_UNKNOWN);scenarios++;
 printf("ACTUAL_FAULT_PATH_PASS|scenarios=%lu|checks=%lu\n",scenarios,checks);return 0;
}
