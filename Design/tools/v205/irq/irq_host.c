/* SPDX-License-Identifier: MIT */
#include "p4000_emu_boundary.h"
#define context v203_test_context
#define main v203_regression_main
#include "../../v203/gpio_kel/host.c"
#undef main
#undef context
#include "p4000_irq_frame.h"
#include "p4000_emu68_context.h"
#include <string.h>

struct cpu_state {
    struct { unsigned RESET, IPL, ARM, ARM_err; } INT;
    uint32_t PC, VBR, P4000_pc, P4000_kind;
    uint16_t SR;
    struct {uint32_t u32;} A[8],ISP;
};
static struct p4000_irq_scheduler irq_scheduler;
static struct p4000_transport transport;
static struct gpio_model gpio;
static struct p4000_emu_boundary boundary;
static struct cpu_state state, *__m68k_state=&state;
static struct p4000_emu_context active_context;
static bool boot_phase, active_fault;
static int cache_context;
static unsigned frame_stores, vector_loads, entered, left;
static unsigned iacks,ram_writes,vector_reads;
static const char *expected_stop;
static unsigned scenario,reported_frame_errors;
static struct p4000_emu_fault stopped_fault;
static void fault_stop(void *ignored,const struct p4000_emu_fault *fault)
{
    (void)ignored;
    assert(scenario==2 || scenario==3);
    assert(fault->context.fc==5 && fault->terminal.valid && !fault->terminal.data_valid);
    assert(fault->terminal.result==P4000_RESULT_BERR && fault->effects_possible);
    assert(fault->transport_error==P4000_ERR_TERMINATION && fault->successful_bytes==0);
    stopped_fault=*fault;
    longjmp(stop_point,1);
}
_Noreturn static void p4000_unsupported(const char *reason)
{
    if(expected_stop && !strcmp(expected_stop,reason))longjmp(stop_point,1);
    fprintf(stderr,"Unexpected stop %s\n",reason);exit(9);
}
_Noreturn static void p4000_reset_unqualified(void){p4000_unsupported("reset");}
static uint64_t p4000_bcm2837_critical_enter(void){assert(entered==left);return ++entered;}
static void p4000_bcm2837_critical_leave(uint64_t token){assert(token==entered && left+1==entered);left++;}
static void frame_write(uint32_t address,unsigned width,uint32_t value);
static uint32_t vector_read(uint32_t address);
#include "dispatch.inc"

static void frame_write(uint32_t address,unsigned width,uint32_t value)
{
    /* Real fault entry is called at a C-kernel PC outside guest JIT space. */
    p4000_fault_enter(5,UINT64_C(0xffffff800009c000));
    assert(active_fault && active_context.fc==5 && active_context.cycle==P4000_EMU_CYCLE_ORDINARY);
    struct p4000_emu_value data={0,value};
    p4000_emu_write(&boundary,&active_context,address,width,data);
    ++frame_stores;p4000_fault_leave();
}
static uint32_t vector_read(uint32_t address)
{
    p4000_fault_enter(5,UINT64_C(0xffffff800009c000));
    assert(active_fault && active_context.fc==5 && active_context.cycle==P4000_EMU_CYCLE_ORDINARY);
    struct p4000_emu_value data=p4000_emu_read(&boundary,&active_context,address,4);
    assert(!data.hi && data.lo<=UINT32_MAX);++vector_loads;p4000_fault_leave();
    return (uint32_t)data.lo;
}
static void stimulus(unsigned physical,unsigned mode,unsigned vector)
{
    printf("1 %x %x 30\n",physical,(mode<<8)|vector);fflush(stdout);
    unsigned echo;assert(scanf("%x",&echo)==1 && echo==physical);
    unsigned first=~read32(&gpio,0x34)&7u,second=~read32(&gpio,0x34)&7u;
    assert(first==second && second==physical);
    p4000_irq_observe(&irq_scheduler,second);
    state.INT.IPL=p4000_irq_nmi_pending(&irq_scheduler)?7:second;
}
static void prepare(uint16_t sr,unsigned guest)
{
    state.SR=sr;state.PC=UINT32_C(0x00810012)+guest*2;state.P4000_pc=state.PC;
    state.ISP.u32=0x40000020;state.A[7].u32=0x40000038;state.VBR=0x44000000;
}
static void inspect(unsigned stack,uint64_t frame,unsigned di,unsigned dw,unsigned dv)
{
    printf("2 %x 0 1\n",stack);fflush(stdout);
    uint64_t image;unsigned next_i,next_w,next_r;
    assert(scanf("%" SCNx64 " %u %u %u %u",&image,&next_i,&next_w,&next_r,&reported_frame_errors)==5);
    assert(image==frame && next_i==iacks+di && next_w==ram_writes+dw && next_r==vector_reads+dv);
    iacks=next_i;ram_writes=next_w;vector_reads=next_r;
}
static void service(unsigned physical,unsigned mode,unsigned ext_vector,unsigned result,uint16_t sr,bool is_synthetic)
{
    static unsigned ordinal;
    unsigned level=is_synthetic?6:physical;
    prepare(sr,++ordinal);
    stimulus(physical,mode,ext_vector);state.INT.ARM=is_synthetic;
    unsigned pc=state.PC,sp=(sr&0x2000?state.A[7].u32:state.ISP.u32)-8;
    unsigned ns=frame_stores,nv=vector_loads;
    p4000_dispatch_pending(&state);
    assert(frame_stores==ns+3 && vector_loads==nv+1 && !exception_context && !active_fault);
    assert(state.A[7].u32==sp && state.ISP.u32==sp && state.PC==0x00f80000+result*4);
    assert(state.SR==((sr&~0xc700u)|0x2000u|(level<<8)) && !state.INT.ARM);
    inspect(sp,((uint64_t)sr<<48)|((uint64_t)pc<<16)|result*4,!is_synthetic,4,1);
}
int main(int argc,char **argv)
{
    assert(argc==2);scenario=(unsigned)atoi(argv[1]);assert(scenario<4);bool conflict=scenario==1;
    struct p4000_gpio backend_gpio;struct p4000_backend backend;
    struct p4000_gpio_io io={&gpio,read32,write32,counter,barrier,100000000,20};
    assert(!p4000_gpio_init(&backend_gpio,&io,&backend) && !p4000_gpio_reset_setup(&backend_gpio));
    assert(!p4000_init(&transport,&backend));transport.required_capabilities=P4000_REQUIRED_V200;
    assert(!p4000_probe_and_arm(&transport));
    const struct p4000_emu_region region={0,UINT32_MAX,P4000_EMU_FC_MASK,P4000_EMU_ALLOW_READ|P4000_EMU_ALLOW_WRITE|P4000_EMU_ALLOW_MULTIBEAT};
    const struct p4000_emu_config cfg={&transport,&region,1,1000,fault_stop,NULL};
    assert(!p4000_emu_init(&boundary,&cfg));
    if(conflict){
        prepare(0x0011,0);stimulus(3,6,0x82);expected_stop="physical IACK failed; no retry";
        if(!setjmp(stop_point)){p4000_dispatch_pending(&state);assert(0);}
        inspect(0x40000018,UINT64_C(0x5555555555555555),1,0,0);
        assert(!frame_stores && !vector_loads && state.SR==0x11);
    } else if(scenario>=2) {
        prepare(0x0011,0);stimulus(2,scenario==2?7:8,0xa2);
        if(!setjmp(stop_point)){p4000_dispatch_pending(&state);assert(0);}
        assert(boundary.stopped && state.SR==0x11 && state.PC==0x00810012);
        assert(state.A[7].u32==0x40000038 && state.ISP.u32==0x40000020);
        assert(stopped_fault.address==(scenario==2?UINT32_C(0x4000001a):UINT32_C(0x44000288)));
        assert(stopped_fault.read==(scenario==3) && !vector_loads);
        for(unsigned i=0;i<4;i++)step(&gpio,1000);
        if(scenario==2)inspect(0x40000018,UINT64_C(0x0011008155555555),1,2,0);
        else inspect(0x40000018,UINT64_C(0x0011008100120288),1,4,0);
        assert(reported_frame_errors==1);
    } else {
        prepare(0x2201,0);stimulus(2,3,0xa2);p4000_dispatch_pending(&state);
        inspect(0x40000018,UINT64_C(0x5555555555555555),0,0,0);
        service(2,3,0xa2,0xa2,0xc001,false); /* DSACK32, user/trace flags */
        service(3,1,0x42,0x42,0x2002,false); /* DSACK8, supervisor */
        service(4,2,0x91,0x91,0x0004,false); /* DSACK16 */
        service(5,0,0x42,29,0xe011,false);   /* AVEC */
        service(6,4,0xa0,24,0x0001,false);   /* BERR, spurious */
        service(3,5,0xb7,0xb7,0x2201,false); /* STERM32 */
        service(7,0,0,31,0x2702,false);
        unsigned saved_stores=frame_stores;uint32_t saved_pc=state.PC;
        stimulus(7,0,0);p4000_dispatch_pending(&state);
        assert(saved_stores==frame_stores && saved_pc==state.PC);
        stimulus(0,0,0);service(7,2,0x86,0x86,0x2702,false);
        service(0,0,0,30,0x0011,true);       /* ARM-only, no KEL IACK */
    }
    printf("9 0 0 1\n");fflush(stdout);unsigned done;assert(scanf("%u",&done)==1 && done==1);
    assert(entered==left && entered==iacks);
    fprintf(stderr,"{\"scenario\":%u,\"frame_memory_BERR\":%u,\"illegal_combined_termination\":%s,\"physical_IACKs\":%u,\"stack_stores\":%u,\"KEL_stack_writes\":%u,\"KEL_vector_loads\":%u,\"completed_frames\":%u}\n",scenario,reported_frame_errors,conflict?"true":"false",iacks,frame_stores,ram_writes,vector_reads,vector_loads);
    return 0;
}
