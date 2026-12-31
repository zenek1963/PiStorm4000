#define main inherited_mmu_main
#include "test_actual_a4000_mmu.c"
#undef main
#include "p4000_mmu_unmap.h"
#include "M68k.h"
enum CacheType {ICACHE, DCACHE};
static struct p4000_virtual_maps virtual_maps;
static struct p4000_unmap_plan reset_unmap;
static bool boot_phase,reset_safe_dispatch;
volatile uint32_t p4000_reset_pending;
static uint32_t reset_epoch;
static int gpio_bus,transport,gpio_count,gpio_fail,critical_count,leave_count,tlb_count,dc_count,ic_count,free_count,barrier_count,fdt_free_count;
static uintptr_t mock_last_pc;
static struct ExpansionBoard **board,*__boards_start;
static int board_idx,config_stage;
static uint32_t overlay;
struct List LRU,hashes_list;
static struct M68KState ctx;
struct M68KState *__m68k_state=&ctx;
void *jit_tlsf=(void*)1;
struct fdt_header *fdt_base;
static unsigned ReturnStackDepth;
static void check_core(void){}
static uint64_t p4000_bcm2837_critical_enter(void){critical_count++;return 123;}
static void p4000_bcm2837_critical_leave(uint64_t v){CHECK(v==123);leave_count++;}
static void mock_barrier(void){barrier_count++;}
static volatile uint64_t *mock_resolve(uint64_t phys){return phys==0x10000000?mmu_user_L1.mp_entries:(void*)(uintptr_t)phys;}
static void mock_reset_tlb(void){tlb_count++;CHECK(reset_epoch&1u);CHECK(gpio_count==1);}
static void p4000_config_reset(void){config_stage=0;}
static int p4000_gpio_reset_cpu(void *g,void *t){gpio_count++;CHECK(reset_epoch&1u);CHECK(reset_unmap.prepared);CHECK(mmu_virt2phys(0x40000000)==0x18000000);return gpio_fail;}
void cache_invalidate_line(enum CacheType type,uint32_t address){CHECK(type==DCACHE);CHECK(address>=0x40000000&&address<0x40002000);dc_count++;}
void cache_invalidate_all(enum CacheType type){CHECK(type==ICACHE);CHECK(tlb_count==1);ic_count++;}
static void tlsf_free(void *pool,void *p){CHECK(reset_safe_dispatch);CHECK(gpio_count==1&&tlb_count==1);if(pool==jit_tlsf){CHECK(fdt_base==NULL&&fdt_free_count==1);free_count++;}else{CHECK(p==fdt_base&&virtual_maps.count==1);CHECK(mmu_virt2phys(0x40000000)==(uintptr_t)-1);fdt_free_count++;}free(p);}
static size_t tlsf_get_free_size(void *pool){return 123456;}
void M68K_ResetReturnStack(void){ReturnStackDepth=0;}
#include "actual_jit_flush.inc"
#include "actual_fdt_release.inc"
#include "actual_warm_reset.inc"
static void setup(void){
 reset(1,1,0x20000000);sys_memory[0].mb_Size-=48u<<21;p4000_map_cpu_ram(sys_memory);
 mmu_map(0x18000000,0x40000000,0x2000,MMU_ACCESS|MMU_ISHARE|MMU_READ_ONLY|MMU_ATTR_CACHED,0);
 mmu_map(0x18002000,0x40002000,0x1000,MMU_ACCESS|MMU_ISHARE|MMU_READ_ONLY|MMU_ATTR_CACHED,0);
 virtual_maps=(struct p4000_virtual_maps){.count=1,.region={{.base=0x40000000,.bytes=0x20000,.mapped_bytes=0x2000}}};
 reset_unmap=(struct p4000_unmap_plan){0};boot_phase=false;reset_safe_dispatch=false;p4000_reset_pending=0;reset_epoch=0;gpio_count=gpio_fail=critical_count=leave_count=tlb_count=dc_count=ic_count=free_count=barrier_count=fdt_free_count=0;mock_last_pc=0x123456;board_idx=5;config_stage=1;overlay=0;ReturnStackDepth=9;fdt_base=calloc(1,4096);
 NEWLIST(&LRU);NEWLIST(&hashes_list);memset(&ctx,0x5a,sizeof ctx);ctx.JIT_UNIT_COUNT=3;
 for(unsigned i=0;i<3;i++){struct M68KTranslationUnit *unit=calloc(1,sizeof *unit);ADDHEAD(&LRU,&unit->mt_LRUNode);ADDHEAD(&hashes_list,&unit->mt_HashNode);}
}
static void discard_test_units(void){struct Node *n;while((n=REMHEAD(&LRU))){struct M68KTranslationUnit *u=(void*)((uintptr_t)n-__builtin_offsetof(struct M68KTranslationUnit,mt_LRUNode));REMOVE(&u->mt_HashNode);free(u);}free(fdt_base);fdt_base=NULL;}
static volatile uint64_t *owned_pte(void){uint64_t *l2=(void*)(uintptr_t)(mmu_user_L1.mp_entries[1]&0x0000fffffffff000ULL);uint64_t *l3=(void*)(uintptr_t)(l2[0]&0x0000fffffffff000ULL);return &l3[0];}
int main(void){
 void *map=mmap((void*)0x10000000,0x10000000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);CHECK(map==(void*)0x10000000);
 scenarios=0;checks=1;setup();scenarios++;
 p4000_request_reset();CHECK(p4000_reset_pending==1&&!gpio_count&&!free_count&&mmu_virt2phys(0x40000000)==0x18000000);
 struct M68KState expected_ctx=ctx;expected_ctx.JIT_UNIT_COUNT=0;expected_ctx.JIT_CACHE_FREE=123456;
 p4000_finish_reset();CHECK(!memcmp(&ctx,&expected_ctx,sizeof ctx));CHECK(!p4000_reset_pending&&!reset_safe_dispatch);CHECK(gpio_count==1&&critical_count==1&&leave_count==1&&tlb_count==1&&barrier_count==1);CHECK(reset_epoch==2);CHECK(!virtual_maps.count&&!board_idx&&!config_stage&&overlay==1&&board==&__boards_start);
 CHECK(!ctx.JIT_UNIT_COUNT&&ctx.JIT_CACHE_FREE==123456&&free_count==3&&ic_count==1&&dc_count==512&&!ReturnStackDepth&&mock_last_pc==UINT64_MAX);CHECK(IsListEmpty(&LRU)&&IsListEmpty(&hashes_list));
 CHECK(fdt_free_count==1&&fdt_base==NULL);p4000_release_fdt_after_reset();CHECK(fdt_free_count==1);
 CHECK(mmu_virt2phys(0x40000000)==(uintptr_t)-1&&mmu_virt2phys(0x40001000)==(uintptr_t)-1);CHECK(mmu_virt2phys(0x140000000ULL)==(uintptr_t)-1&&mmu_virt2phys(0xffffffff40000000ULL)==(uintptr_t)-1);CHECK(mmu_virt2phys(0x40002000)==0x18002000);CHECK(mmu_virt2phys(0x08000000)==0x08000000&&mmu_virt2phys(0x0ffff000)==0x0ffff000);
 // Preflight corruption/excluded ownership must fail before reset GPIO/PTE/JIT effects.
 for(unsigned mode=0;mode<5;mode++){
  scenarios++;setup();volatile uint64_t *entry=owned_pte();uint64_t original=*entry;
  if(mode==0)virtual_maps.region[0].base=0x08000000;
  if(mode==1)virtual_maps.region[0].mapped_bytes=0x2001;
  if(mode==2)*entry=original&~3ULL;
  if(mode==3){virtual_maps.count=2;virtual_maps.region[1]=virtual_maps.region[0];}
  if(mode==4)virtual_maps.region[0].mapped_bytes=0x21000;
  p4000_request_reset();expect_stop=true;if(!setjmp(stop_env)){p4000_finish_reset();CHECK(false);}expect_stop=false;
  CHECK(!gpio_count&&!tlb_count&&!free_count&&virtual_maps.count&&p4000_reset_pending);CHECK(!fdt_free_count&&fdt_base);CHECK(*entry==(mode==2?(original&~3ULL):original));discard_test_units();
 }
 scenarios++;setup();gpio_fail=1;p4000_request_reset();expect_stop=true;if(!setjmp(stop_env)){p4000_finish_reset();CHECK(false);}expect_stop=false;CHECK(gpio_count==1&&!tlb_count&&!free_count);CHECK(!fdt_free_count&&fdt_base);CHECK(mmu_virt2phys(0x40000000)==0x18000000);CHECK(reset_epoch==1);discard_test_units();
 scenarios++;setup();expect_stop=true;if(!setjmp(stop_env)){ps_pulse_reset();CHECK(false);}expect_stop=false;CHECK(!gpio_count&&!critical_count&&!free_count);discard_test_units();
 // Commit compares every expected PTE before clearing any; prove second-page race preserves first.
 for(unsigned race=0;race<3;race++){
  scenarios++;setup();CHECK(!p4000_unmap_prepare(&reset_unmap,&virtual_maps,mmu_user_L1.mp_entries,reset_table,NULL));CHECK(reset_unmap.count==2);uint64_t before=*reset_unmap.page[0].entry;
  if(race==0)*reset_unmap.page[1].entry^=0x1000;
  if(race==1)mmu_user_L1.mp_entries[1]^=0x1000;
  if(race==2){uint64_t *l2=(void*)(uintptr_t)(mmu_user_L1.mp_entries[1]&0x0000fffffffff000ULL);l2[0]^=0x1000;}
  CHECK(p4000_unmap_commit(&reset_unmap,reset_tlb,NULL)==P4000_ERR_STATE);CHECK(*reset_unmap.page[0].entry==before&&!tlb_count);discard_test_units();
 }
 scenarios++;setup();p4000_request_reset();expect_stop=true;if(!setjmp(stop_env)){p4000_request_reset();CHECK(false);}expect_stop=false;CHECK(!gpio_count&&p4000_reset_pending&&!free_count);discard_test_units();
 scenarios++;setup();boot_phase=true;expect_stop=true;if(!setjmp(stop_env)){p4000_request_reset();CHECK(false);}expect_stop=false;CHECK(!gpio_count&&!p4000_reset_pending&&!free_count);discard_test_units();
 scenarios++;setup();boot_phase=true;virtual_maps.count=0;free(fdt_base);fdt_base=NULL;ps_pulse_reset();CHECK(gpio_count==1&&tlb_count==1&&!free_count&&!ic_count&&!dc_count&&!fdt_free_count&&reset_epoch==2);CHECK(mmu_virt2phys(0x40000000)==0x18000000);discard_test_units();
 printf("ACTUAL_WARM_RESET_PASS|scenarios=%u|checks=%u\n",scenarios,checks);return 0;
}
