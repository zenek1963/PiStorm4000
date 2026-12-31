/* SPDX-License-Identifier: MIT
 * Pistorm4000 V198 experimental Emu68 target. Actual GPIO/transport binding.
 * NOT a qualified boot image: IACK/format0 are implemented; full exception
 * recovery/master-mode remain fail-stop. Physical CAS/CAS2/MOVES are rejected; TAS has a dedicated checked trap.
 */
#include "config.h"
#include "support.h"
#include "M68k.h"
#include "cache.h"
#include "boards.h"
#include "ps_protocol.h"
#include "p4000_upstream_api.h"
#include "p4000_gpio_bcm2837.h"
#include "p4000_gpio_reset.h"
#include "p4000_emu_boundary.h"
#include "p4000_irq_frame.h"
#include "p4000_tas_trap.h"
#include "p4000_mmu_unmap.h"
#include "mmu.h"
#include "A64.h"
_Static_assert(KERNEL_JIT_PAGES==32,"Requalify exact JIT fault address range");

struct p4000_boot_image p4000_cold_image;
static struct p4000_bcm2837 platform;
static _Noreturn void cold_stop(const struct p4000_gpio_io *io, const char *reason)
{
    __asm__ volatile("msr daifset,#15" ::: "memory");
    p4000_fpga_hold_reset(io);
    kprintf("[P4000 V205] %s; FPGA held in reset.\n",reason);
    for (;;) __asm__ volatile("wfe");
}
static struct p4000_gpio gpio_bus;
static struct p4000_transport transport;
static struct p4000_emu_boundary boundary;
static struct p4000_emu_context active_context;
static bool active_fault, boot_phase=true;
static int cache_context; /* 0 none,1 ordinary data,2 ordinary program. */
/* A synchronous translation fault re-enters p4000_fault_enter() during a
 * volatile guest stack or vector access. Publish this flag to the handler
 * on the same core before the potentially faulting instruction retires. */
static volatile bool exception_context;
static struct p4000_irq_scheduler irq_scheduler;
static uint32_t reset_epoch; /* odd only during our explicit GPIO5 reset */
static bool cpu_ram_mapped;
static struct p4000_virtual_maps virtual_maps;
static struct p4000_unmap_plan reset_unmap;
volatile uint32_t p4000_reset_pending;
static bool reset_safe_dispatch;
volatile int housekeeper_enabled;
volatile unsigned char bus_lock;
extern struct M68KState *__m68k_state;

void p4000_map_cpu_ram(struct MemoryBlock *block)
{
    struct p4000_ram_plan plan;
    if(cpu_ram_mapped || p4000_a4000_ram_plan(block->mb_Base,block->mb_Size,&plan))
        p4000_unsupported("Pi3A+ RAM cannot contain collision-free A4000 aperture");
    /* Remove every physical address at/below the guest aperture from the
     * allocator BEFORE mmu_map can allocate another page-table pool. */
    block->mb_Base=plan.pool_base;block->mb_Size=plan.pool_bytes;
    mmu_map(plan.guest_base,plan.guest_base,plan.guest_bytes,
        MMU_ACCESS|MMU_ISHARE|MMU_ATTR_CACHED,0);
    cpu_ram_mapped=true;
}
uint64_t p4000_take_mmu_pool(struct MemoryBlock *block)
{
    uint64_t remaining,physical;
    if(p4000_a4000_page_pool(block->mb_Base,block->mb_Size,&remaining,&physical))
        p4000_unsupported("A4000 host page pool exhausted; guest RAM protected");
    block->mb_Size=remaining;return physical;
}
void p4000_require_cpu_ram(void)
{ if(!cpu_ram_mapped) p4000_unsupported("A4000 CPU-local RAM aperture missing"); }
void p4000_require_virtual_map(const struct ExpansionBoard *board,uint32_t bytes)
{
    if(p4000_a4000_reserve_virtual(&virtual_maps,board->map_base,bytes,
                                    board->rom_file,board->rom_size))
        p4000_unsupported("virtual ROM allocation exceeds/overlaps A4000 Z3 aperture");
}

_Noreturn void p4000_unsupported(const char *reason)
{
    __asm__ volatile("msr daifset,#15" ::: "memory");
    p4000_gpio_release(&gpio_bus);
    kprintf("[P4000 HOLD] %s; no retry.\n",reason);
    for(;;) __asm__ volatile("wfe");
}
_Noreturn void p4000_reset_unqualified(void)
{ p4000_unsupported("external reset requires complete guest state reinitialization"); }
static void stop(void *opaque,const struct p4000_emu_fault *fault)
{
    (void)opaque;
    kprintf("[P4000] fault reason %u error %d terminal_valid %u result %u address %08x beat %u PC %08x\n",
        fault->reason,fault->transport_error,fault->terminal.valid,fault->terminal.result,
        fault->address,fault->beat_index,
        fault->context.guest_pc);
    p4000_unsupported("physical transfer failed");
}
static struct p4000_emu_context context(bool program,unsigned kind)
{
    uint64_t sr;
    __asm__ volatile("mrs %0,tpidr_el0":"=r"(sr));
    struct p4000_emu_context c={0};
    c.cycle=kind==P4000_JIT_ORDINARY?P4000_EMU_CYCLE_ORDINARY:
        kind==P4000_JIT_ATOMIC?P4000_EMU_CYCLE_ATOMIC:P4000_EMU_CYCLE_UNKNOWN;
    c.fc=(uint8_t)((sr&0x2000u?4u:0u)+(program?2u:1u));
    c.sr_valid=!boot_phase;c.guest_sr=p4000_canonical_sr((uint16_t)sr);
    if(boot_phase) c.fc=(uint8_t)(program?6:5); /* Explicit startup operation. */
    if(__m68k_state) { c.pc_valid=true;c.guest_pc=__m68k_state->P4000_pc; }
    return c;
}
int p4000_cache_context_enter(int instruction_cache)
{ int old=cache_context;cache_context=instruction_cache?2:1;return old; }
void p4000_cache_context_leave(int old) { cache_context=old; }
void p4000_fault_enter(uint64_t saved_spsr,uint64_t fault_pc)
{
    unsigned kind=P4000_JIT_UNKNOWN;
    if(active_fault) p4000_unsupported("nested physical fault");
    if(cache_context || boot_phase || exception_context) kind=P4000_JIT_ORDINARY;
    else if(p4000_guest_jit_fault(fault_pc,saved_spsr) && __m68k_state)
        kind=__m68k_state->P4000_kind;
    active_context=context(cache_context==2,kind);
    if(exception_context) {
        active_context.fc=5;active_context.guest_sr|=0x2000u;
    }
    active_fault=true;
}
void p4000_fault_leave(void) { active_fault=false; }
void p4000_guest_start(void) { boot_phase=false; }

void p4000_dispatch_pending(struct M68KState *ctx)
{
    if(ctx->INT.RESET) p4000_reset_unqualified();
    struct p4000_irq_selection selected=p4000_irq_select(&irq_scheduler,
        ctx->INT.IPL,ctx->INT.ARM!=0,ctx->INT.ARM_err!=0,ctx->SR);
    unsigned level=selected.level;
    if(!level) return;
    /* Validate frame policy before acknowledging an external interrupt. */
    struct p4000_irq_plan plan;
    if(p4000_irq_plan(ctx->SR,ctx->PC,ctx->A[7].u32,ctx->ISP.u32,ctx->VBR,
                      level,(uint8_t)(24u+level),&plan))
        p4000_unsupported("interrupt frame/master-stack unsupported");
    uint8_t vector=(uint8_t)(24u+level);
    if(selected.physical) {
        p4000_irq_accept(&irq_scheduler,selected);
        uint64_t irq=p4000_bcm2837_critical_enter();
        int error=p4000_iack(&transport,level,1000,&vector);
        p4000_bcm2837_critical_leave(irq);
        if(error) p4000_unsupported("physical IACK failed; no retry");
    } else {
        if(level==7) ctx->INT.ARM_err=0;
        else ctx->INT.ARM=0;
    }
    if(p4000_irq_plan(ctx->SR,ctx->PC,ctx->A[7].u32,ctx->ISP.u32,ctx->VBR,
                      level,vector,&plan)) p4000_unsupported("IACK vector address overflow");
    /* These virtual addresses retain Emu68's RAM/MMU dispatch. A physical
     * fault is explicitly FC5, independent of the interrupted opcode/SR. */
    exception_context=true;
    *(volatile uint16_t *)(uintptr_t)plan.stack=plan.saved_sr;
    *(volatile uint32_t *)(uintptr_t)(plan.stack+2)=plan.saved_pc;
    *(volatile uint16_t *)(uintptr_t)(plan.stack+6)=plan.format_vector;
    uint32_t pc=*(volatile uint32_t *)(uintptr_t)plan.vector_address;
    exception_context=false;
    ctx->ISP.u32=plan.stack;ctx->A[7].u32=plan.stack;
    ctx->SR=plan.new_sr;ctx->PC=pc;
}

static struct p4000_emu_context access_context(void)
{
    if(active_fault) return active_context;
    if(boot_phase) return context(false,P4000_JIT_ORDINARY);
    p4000_unsupported("physical access without original-operation context");
}
static void check_core(void)
{
    uint64_t mpidr;__asm__ volatile("mrs %0,mpidr_el1":"=r"(mpidr));
    if((mpidr&0xffu)!=0) p4000_unsupported("transport used by non-owner core");
}
int p4000_try_tas_fault(uint64_t *regs,uint64_t elr,uint64_t spsr,uint64_t esr,uint64_t far)
{
    if(boot_phase || !__m68k_state || __m68k_state->P4000_kind!=P4000_JIT_TAS ||
       !p4000_guest_jit_fault(elr,spsr)) return 0;
    if(active_fault || elr>UINT64_C(0xfffffff004000000)-20 || far>UINT32_MAX ||
       !p4000_tas_syndrome(esr))
        p4000_unsupported("TAS trap context/range");
    uint32_t words[5];
    for(unsigned i=0;i<5;i++) words[i]=LE32(((volatile uint32_t *)(uintptr_t)elr)[i]);
    struct p4000_tas_trap plan;
    if(p4000_tas_decode(words,regs,far,elr,spsr,(esr&(1u<<6))!=0,
                         __m68k_state->P4000_kind,&plan) ||
       !p4000_tas_physical_address((uint32_t)far))
        p4000_unsupported("TAS sequence/address policy; no ordinary fallback");
    check_core();uint64_t irq=p4000_bcm2837_critical_enter();
    uint64_t sr;__asm__ volatile("mrs %0,tpidr_el0":"=r"(sr));
    uint8_t old_byte;
    int error=p4000_tas(&transport,(uint32_t)far,(sr&0x2000u)?5:1,1000,&old_byte);
    if(error) p4000_unsupported("dedicated TAS failed; no retry");
    p4000_tas_complete(&plan,old_byte,regs);
    cache_invalidate_range(ICACHE,(uint32_t)far,1);
    uint64_t next=elr+12;
    __asm__ volatile("msr ELR_EL1,%0"::"r"(next):"memory");
    p4000_bcm2837_critical_leave(irq);return 1;
}
static struct p4000_emu_value access_read(uint32_t address,unsigned bytes)
{
    check_core();uint64_t irq=p4000_bcm2837_critical_enter();
    struct p4000_emu_context c=access_context();
    struct p4000_emu_value v=p4000_emu_read(&boundary,&c,address,bytes);
    p4000_bcm2837_critical_leave(irq);return v;
}
static void access_write(uint32_t address,unsigned bytes,struct p4000_emu_value v)
{
    check_core();uint64_t irq=p4000_bcm2837_critical_enter();
    struct p4000_emu_context c=access_context();
    p4000_emu_write(&boundary,&c,address,bytes,v);
    p4000_bcm2837_critical_leave(irq);
    cache_invalidate_range(ICACHE,address,bytes);
}
unsigned int ps_read_8(unsigned int a) { return access_read(a,1).lo; }
unsigned int ps_read_16(unsigned int a) { return access_read(a,2).lo; }
unsigned int ps_read_32(unsigned int a) { return access_read(a,4).lo; }
uint64_t ps_read_64(unsigned int a) { return access_read(a,8).lo; }
uint128_t ps_read_128(unsigned int a)
{ struct p4000_emu_value v=access_read(a,16);return (uint128_t){v.hi,v.lo}; }
void ps_write_8(unsigned int a,unsigned int v) { access_write(a,1,(struct p4000_emu_value){0,v}); }
void ps_write_16(unsigned int a,unsigned int v) { access_write(a,2,(struct p4000_emu_value){0,v}); }
void ps_write_32(unsigned int a,unsigned int v) { access_write(a,4,(struct p4000_emu_value){0,v}); }
void ps_write_64(unsigned int a,uint64_t v) { access_write(a,8,(struct p4000_emu_value){0,v}); }
void ps_write_128(unsigned int a,uint128_t v) { access_write(a,16,(struct p4000_emu_value){v.hi,v.lo}); }

void ps_setup_protocol(void)
{
    struct p4000_gpio_io io;struct p4000_backend backend;
    check_core();
    if(p4000_bcm2837_io(&platform,(volatile uint32_t*)0xf2200000,&io))
        cold_stop(&io,"unavailable BCM2837 counter");
    if(p4000_fpga_configure(&io,&p4000_cold_image))
        cold_stop(&io,"missing/incompatible initrd or T8 programming status");
    if(p4000_gpio_init(&gpio_bus,&io,&backend) || p4000_gpio_reset_setup(&gpio_bus) ||
       p4000_init(&transport,&backend))
        cold_stop(&io,"FPGA transport setup failed");
    transport.required_capabilities=P4000_REQUIRED_V200;
    if(p4000_probe_and_arm(&transport))
        cold_stop(&io,"FPGA V200 pin-map, ABI, IACK/TAS or commissioning unavailable");
    /* Explicit routing policy for faults left after upstream's local virtual
     * boards and MMU mappings: ordinary physical A31..0, including holes.
     * A hole may return BERR, which is fail-stop; no dummy data is invented.
     * The A4000-specific local profile is installed before guest execution;
     * physical boot and exception recovery remain unqualified. */
    const struct p4000_emu_region region={0,UINT32_MAX,P4000_EMU_FC_MASK,
        P4000_EMU_ALLOW_READ|P4000_EMU_ALLOW_WRITE|P4000_EMU_ALLOW_MULTIBEAT};
    const struct p4000_emu_config cfg={&transport,&region,1,1000,stop,NULL};
    if(p4000_emu_init(&boundary,&cfg)) cold_stop(&io,"boundary initialization");
    kprintf("[P4000 HOLD] ABI5034/1; timer-paced GPIO; T8 configured from checked V200 initrd.\n");
}
void ps_reset_state_machine(void)
{
    if(!transport.armed || transport.halted || transport.pending[0].present || transport.pending[1].present)
        p4000_unsupported("cannot reset outstanding transaction");
}
extern struct ExpansionBoard **board;
extern struct ExpansionBoard *__boards_start;
extern int board_idx;
extern uint32_t overlay;
static volatile uint64_t *reset_table(void *opaque,uint64_t physical)
{ (void)opaque;return (volatile uint64_t *)(uintptr_t)(P4000_KERNEL_PHYSICAL_ALIAS+physical); }
static void reset_tlb(void *opaque)
{
    (void)opaque;
    __asm__ volatile("dsb ishst; tlbi vmalle1is; dsb ish; isb" ::: "memory");
}
void p4000_request_reset(void)
{
    check_core();
    if(boot_phase || p4000_reset_pending) p4000_unsupported("invalid/reentrant guest reset request");
    p4000_reset_pending=1; /* RESET ends its JIT unit before this is consumed. */
}
void ps_pulse_reset(void)
{
    check_core();
    if(!boot_phase && !reset_safe_dispatch)
        p4000_unsupported("warm reset outside safe dispatcher boundary");
    uint64_t irq=p4000_bcm2837_critical_enter();
    uint64_t root;__asm__ volatile("mrs %0,ttbr0_el1":"=r"(root));
    root&=UINT64_C(0x0000fffffffff000);
    if(p4000_unmap_prepare(&reset_unmap,&virtual_maps,reset_table(NULL,root),reset_table,NULL))
        p4000_unsupported("warm reset mapping preflight failed");
    (void)__atomic_add_fetch(&reset_epoch,1,__ATOMIC_ACQ_REL);
    __asm__ volatile("dmb sy" ::: "memory");
    if(p4000_gpio_reset_cpu(&gpio_bus,&transport)) p4000_unsupported("reset handshake failed");
    if(p4000_unmap_commit(&reset_unmap,reset_tlb,NULL))
        p4000_unsupported("warm reset mapping changed during critical section");
    p4000_release_fdt_after_reset(); /* Old FDT pages are no longer mapped. */
    if(!boot_phase) {
        for(unsigned r=0;r<virtual_maps.count;r++)
            for(uint64_t a=virtual_maps.region[r].base;
                a<(uint64_t)virtual_maps.region[r].base+virtual_maps.region[r].mapped_bytes;a+=16)
                cache_invalidate_line(DCACHE,(uint32_t)a);
        p4000_flush_jit_after_reset();
    }
    virtual_maps=(struct p4000_virtual_maps){0};
    overlay=1;board=&__boards_start;board_idx=0;p4000_config_reset();
    (void)__atomic_add_fetch(&reset_epoch,1,__ATOMIC_RELEASE);
    p4000_bcm2837_critical_leave(irq);
}
void p4000_finish_reset(void)
{
    if(!p4000_reset_pending || reset_safe_dispatch) p4000_unsupported("invalid reset dispatch");
    reset_safe_dispatch=true;ps_pulse_reset();reset_safe_dispatch=false;
    p4000_reset_pending=0;
}
void ps_housekeeper(void)
{
    uint32_t previous=7;
    for(;;) {
        uint32_t epoch_before=__atomic_load_n(&reset_epoch,__ATOMIC_ACQUIRE);
        __asm__ volatile("dmb sy" ::: "memory");
        uint32_t pins=LE32(*(volatile uint32_t*)0xf2200034);
        __asm__ volatile("dmb sy" ::: "memory");
        uint32_t epoch_after=__atomic_load_n(&reset_epoch,__ATOMIC_ACQUIRE);
        if(housekeeper_enabled && __m68k_state && (pins&7)==(previous&7) &&
           p4000_external_sample_valid(epoch_before,epoch_after)) {
            p4000_irq_observe(&irq_scheduler,~pins&7u);
            __m68k_state->INT.IPL=p4000_irq_nmi_pending(&irq_scheduler)?7:(uint8_t)(~pins&7u);
            if(!(pins&(1u<<4))) __m68k_state->INT.RESET=1;
            __asm__ volatile("dmb sy; sev" ::: "memory");
        }
        previous=pins;__asm__ volatile("yield");
    }
}
unsigned int ps_get_ipl_zero(void) { return (LE32(*(volatile uint32_t*)0xf2200034)&7u)==7u; }
/* Secondary debug serial is deliberately disconnected: BCM5 is CPU reset. */
void bitbang_putByte(uint8_t c) { (void)c; }
void fastSerial_putByte(uint8_t c) { (void)c; }
void fastSerial_init(void) { }
void wb_init(void) { }
void wb_waitfree(void) { }
void wb_task(void) { for(;;) __asm__ volatile("wfe"); }
void wb_push(uint32_t a,uint32_t v,uint8_t n) { (void)a;(void)v;(void)n;p4000_unsupported("legacy write buffer"); }
void ps_buptest(unsigned int size,unsigned int loops) { (void)size;(void)loops;p4000_unsupported("legacy destructive BUPTest unavailable"); }
unsigned int ps_read_status_reg(void) { p4000_unsupported("legacy status ABI"); }
void ps_write_status_reg(unsigned int v) { (void)v;p4000_unsupported("legacy control ABI"); }
void ps_efinix_setup(void) { p4000_unsupported("stock bitstream loader prohibited"); }
void ps_efinix_load(char *p,long n) { (void)p;(void)n;p4000_unsupported("stock bitstream loader prohibited"); }
