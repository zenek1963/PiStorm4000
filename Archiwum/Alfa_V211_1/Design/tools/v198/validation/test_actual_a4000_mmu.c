#define _GNU_SOURCE
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#include <sys/mman.h>
#include "p4000_a4000_profile.h"
#include "A64.h"
#include "devicetree.h"
#include "mmu.h"
#define PISTORM4000 1
#define PISTORM 1
#undef BE32
#define BE32(x) (x) /* Native storage represents the actual big-endian build's cells. */
#define TRUE 1
struct MemoryBlock {uintptr_t mb_Base,mb_Size;};
extern struct MemoryBlock *sys_memory;
static unsigned checks,scenarios,flushes;
static unsigned ac=1,sc=1;
static uint32_t cells[8];
static of_node_t node;
static of_property_t prop;
static size_t allocated;
static void *tlsf;
uint32_t vid_memory;
uintptr_t vid_base;
static bool cpu_ram_mapped,expect_stop;
static jmp_buf stop_env;
#define CHECK(c) do {checks++;if(!(c)){fprintf(stderr,"FAIL line %u: %s\n",__LINE__,#c);exit(1);}}while(0)
_Noreturn void p4000_unsupported(const char *why){if(expect_stop)longjmp(stop_env,1);fprintf(stderr,"unexpected stop: %s\n",why);exit(2);}
of_node_t *dt_find_node(char *key){return !strcmp(key,"/memory")?&node:NULL;}
of_property_t *dt_find_property(void *key,char *name){return &prop;}
uint32_t dt_get_property_value_u32(void *key,char *name,uint32_t def,int parent){return !strcmp(name,"#size-cells")?sc:ac;}
static void *tlsf_malloc(void *pool,size_t bytes){allocated=bytes;return calloc(1,bytes);}
static void arm_flush_cache(intptr_t p,size_t bytes){flushes++;}
static void mock_tlb_flush(void){flushes++;}
uint64_t p4000_take_mmu_pool(struct MemoryBlock *block);
#include "actual_mmu.inc"
#include "actual_ram_wrappers.inc"
static void reset(unsigned address_cells,unsigned size_cells,uint32_t bytes){
 ac=address_cells;sc=size_cells;memset(cells,0,sizeof cells);cells[ac+sc-1]=bytes;prop.op_value=cells;prop.op_length=4*(ac+sc);vid_memory=0;vid_base=0;
 free(sys_memory);sys_memory=NULL;mmu_free_pages=NULL;cpu_ram_mapped=false;
 memset(&mmu_user_L1,0,sizeof mmu_user_L1);memset(&mmu_kernel_L1,0,sizeof mmu_kernel_L1);memset(&mmu_kernel_L2,0,sizeof mmu_kernel_L2);mmu_init();
 CHECK(allocated==2*sizeof(*sys_memory));CHECK(sys_memory[0].mb_Base==0x01000000);CHECK(sys_memory[0].mb_Size==bytes-0x01000000);CHECK(!sys_memory[1].mb_Base&&!sys_memory[1].mb_Size);
}
int main(void){
 void *mapped=mmap((void*)0x10000000,0x10000000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);CHECK(mapped==(void*)0x10000000);
 for(unsigned aa=1;aa<=2;aa++)for(unsigned ss=1;ss<=2;ss++){
  scenarios++;reset(aa,ss,0x20000000);uintptr_t kernel_new_loc=0x20000000-(48u<<21);sys_memory[0].mb_Size-=48u<<21;
  p4000_map_cpu_ram(&sys_memory[0]);p4000_require_cpu_ram();CHECK(sys_memory[0].mb_Base==0x10000000);CHECK(sys_memory[0].mb_Base+sys_memory[0].mb_Size<kernel_new_loc);CHECK(cpu_ram_mapped);
  // Exhaustively inspect every low 4 KiB page: no onboard/Z2/Z3/host identity shadow.
  for(uint64_t addr=0;addr<0x100000000ULL;addr+=4096){uintptr_t got=mmu_virt2phys(addr);bool guest=addr>=0x08000000&&addr<0x10000000;CHECK(got==(guest?addr:(uintptr_t)-1));}
  for(uint64_t addr=0x08000000;addr<0x10000000;addr+=0x200000){CHECK(mmu_virt2phys(addr+0x100000000ULL)==addr);CHECK(mmu_virt2phys(addr+0xffffffff00000000ULL)==addr);}
  #define KERNEL_SYS_PAGES 16
  #define KERNEL_JIT_PAGES 32
  #include "actual_jit_maps.inc"
  for(uint64_t off=0;off<(32u<<21);off+=4096){CHECK(mmu_virt2phys(0xffffffe000000000ULL+off)==kernel_new_loc+(16u<<21)+off);CHECK(mmu_virt2phys(0xfffffff000000000ULL+off)==kernel_new_loc+(16u<<21)+off);CHECK(mmu_virt2phys(kernel_new_loc+(16u<<21)+off)==(uintptr_t)-1);}
  expect_stop=true;if(!setjmp(stop_env)){p4000_map_cpu_ram(&sys_memory[0]);CHECK(false);}expect_stop=false;
 }
 scenarios++;reset(1,1,0x10600000);p4000_map_cpu_ram(&sys_memory[0]);volatile unsigned pages=1; // guest mapping already consumed one L2 table
 expect_stop=true;
 if(!setjmp(stop_env))for(;;){void *page=get_4k_page();CHECK((uintptr_t)page>=0x10000000&&(uintptr_t)page<0x10600000);pages++;}
 expect_stop=false;CHECK(pages==1536);CHECK(sys_memory[0].mb_Base==0x10000000);CHECK(sys_memory[0].mb_Size==0);CHECK(mmu_virt2phys(0x08000000)==0x08000000);CHECK(mmu_virt2phys(0x0ffff000)==0x0ffff000);
 scenarios++;reset(1,1,0x10000000);expect_stop=true;if(!setjmp(stop_env)){p4000_map_cpu_ram(&sys_memory[0]);CHECK(false);}expect_stop=false;CHECK(!cpu_ram_mapped);CHECK(mmu_virt2phys(0x08000000)==(uintptr_t)-1);
 CHECK(flushes>0);printf("ACTUAL_A4000_MMU_PASS|scenarios=%u|checks=%u\n",scenarios,checks);return 0;
}
