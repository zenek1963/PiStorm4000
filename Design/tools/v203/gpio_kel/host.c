/* SPDX-License-Identifier: MIT */
#include "p4000_emu_boundary.h"
#include "p4000_gpio_backend.h"
#include "p4000_gpio_reset.h"
#include <assert.h>
#include <inttypes.h>
#include <setjmp.h>
#include <stdio.h>
#include <stdlib.h>

struct gpio_model {
    uint32_t fsel[3], output, mask;
    uint64_t ticks;
    unsigned writes, reads;
};
static jmp_buf stop_point;
static unsigned transactions, expected_reads, expected_writes;
static bool legacy_negative;
static int terminal_error;
static unsigned terminal_result;

static uint32_t step(struct gpio_model *g, unsigned clocks)
{
    uint32_t levels;
    printf("0 %08" PRIx32 " %08" PRIx32 " %u\n",g->mask,g->output,clocks);
    fflush(stdout);
    if(scanf("%" SCNx32,&levels)!=1) { fputs("RTL transport closed\n",stderr); exit(2); }
    g->ticks+=clocks;
    return levels;
}
static uint32_t read32(void *ctx,unsigned offset)
{
    struct gpio_model *g=ctx;
    ++g->reads;
    uint32_t levels=step(g,1);
    if(offset==0x34) return levels;
    assert(offset<=8 && offset%4==0);
    return g->fsel[offset/4];
}
static void write32(void *ctx,unsigned offset,uint32_t value)
{
    struct gpio_model *g=ctx;
    ++g->writes;
    if(offset==0x1c) g->output|=value;
    else if(offset==0x28) g->output&=~value;
    else {
        assert(offset<=8 && offset%4==0);
        g->fsel[offset/4]=value;
        for(unsigned pin=0;pin<=29;++pin) {
            uint32_t bit=UINT32_C(1)<<pin;
            unsigned fn=(g->fsel[pin/10]>>(3*(pin%10)))&7u;
            assert(fn<2);
            if(fn==1) g->mask|=bit; else g->mask&=~bit;
        }
    }
    step(g,1);
}
static uint64_t counter(void *ctx)
{
    struct gpio_model *g=ctx;
    step(g,50);
    return g->ticks;
}
static void barrier(void *ctx) { (void)ctx; }
static void fail_stop(void *ctx,const struct p4000_emu_fault *f)
{
    (void)ctx;
    bool precise=f->transport_error==P4000_ERR_TERMINATION &&
                 f->terminal.valid && f->terminal.result==P4000_RESULT_BERR;
    bool legacy=f->transport_error==P4000_ERR_FATAL && !f->terminal.valid &&
                f->terminal.result==P4000_RESULT_NONE;
    if(f->address==0xbeef1000 && f->read && !f->successful_bytes &&
       !f->terminal.data_valid && f->reason==P4000_EMU_FAULT_TRANSPORT && f->effects_possible &&
       (legacy_negative ? legacy : precise)) {
        terminal_error=f->transport_error; terminal_result=f->terminal.result;
        longjmp(stop_point,1);
    }
    fprintf(stderr,"Unexpected stop at %08" PRIx32 " reason %u error %d result %u\n",
            f->address,f->reason,f->transport_error,f->terminal.result);
    exit(3);
}
static void track(uint32_t address,unsigned bytes,bool read)
{
    ++transactions;
    unsigned *total=read?&expected_reads:&expected_writes;
    while(bytes) {
        unsigned width=address>>24==0x42 ? 1 : address>>24==0x41 ? 2 : 4;
        unsigned take=width-address%width;
        if(take>bytes) take=bytes;
        ++*total;
        bytes-=take;
        address+=take;
    }
}
static struct p4000_emu_context context(unsigned fc)
{
    struct p4000_emu_context c={.fc=fc,.cycle=P4000_EMU_CYCLE_ORDINARY};
    return c;
}
static void read_expected(struct p4000_emu_boundary *boundary,unsigned fc,
                          uint32_t address,unsigned bytes,uint64_t expected)
{
    struct p4000_emu_context c=context(fc);
    struct p4000_emu_value value=p4000_emu_read(boundary,&c,address,bytes);
    if(value.hi || value.lo!=expected) {
        fprintf(stderr,"Address %08" PRIx32 ": got %016" PRIx64 ", expected %016" PRIx64 "\n",
                address,value.lo,expected); exit(4);
    }
    track(address,bytes,true);
}
static void test_ram(struct p4000_emu_boundary *boundary,uint32_t base,unsigned fc)
{
    struct p4000_emu_context c=context(fc);
    struct p4000_emu_value payload={0,UINT32_C(0xfa031b7c)};
    /* Check the logical long AND individual KEL byte lanes, with sentinels. */
    p4000_emu_write(boundary,&c,base+1,4,payload);
    track(base+1,4,false);
    read_expected(boundary,fc,base,1,0x55);
    read_expected(boundary,fc,base+1,1,0xfa);
    read_expected(boundary,fc,base+2,2,0x031b);
    read_expected(boundary,fc,base+4,1,0x7c);
    read_expected(boundary,fc,base+5,1,0x55);
    read_expected(boundary,fc,base+1,4,payload.lo);
}
int main(int argc, char **argv)
{
    assert(argc==2);
    legacy_negative=argv[1][0]=='1';
    static struct gpio_model model;
    static struct p4000_gpio gpio;
    static struct p4000_transport transport;
    static struct p4000_emu_boundary boundary;
    struct p4000_backend backend;
    struct p4000_gpio_io io={&model,read32,write32,counter,barrier,100000000,20};
    assert(p4000_gpio_init(&gpio,&io,&backend)==P4000_OK);
    assert(p4000_gpio_reset_setup(&gpio)==P4000_OK);
    assert(p4000_init(&transport,&backend)==P4000_OK);
    transport.required_capabilities=P4000_REQUIRED_V200;
    assert(p4000_probe_and_arm(&transport)==P4000_OK && transport.armed);
    const struct p4000_emu_region region={0,UINT32_MAX,P4000_EMU_FC_MASK,
        P4000_EMU_ALLOW_READ|P4000_EMU_ALLOW_WRITE|P4000_EMU_ALLOW_MULTIBEAT};
    const struct p4000_emu_config cfg={&transport,&region,1,1000,fail_stop,NULL};
    assert(p4000_emu_init(&boundary,&cfg)==P4000_OK);
    read_expected(&boundary,5,0,4,0x07fec310);
    read_expected(&boundary,5,4,4,0x00f81234);
    read_expected(&boundary,6,0x00f81234,2,0x4e71);
    read_expected(&boundary,1,0x00fffffc,8,UINT64_C(0x0123456789abcdef));
    test_ram(&boundary,0x40000000,5);
    test_ram(&boundary,0x41000000,1);
    test_ram(&boundary,0x42000000,5);
    static struct p4000_emu_value untouched={0xf1,0x9b};
    if(!setjmp(stop_point)) {
        struct p4000_emu_context c=context(1);
        p4000_emu_read_into(&boundary,&c,0xbeef1000,4,&untouched);
        fputs("Injected BERR did not stop transport\n",stderr);return 5;
    }
    assert(untouched.hi==0xf1 && untouched.lo==0x9b && boundary.stopped);
    track(0xbeef1000,4,true);
    /* Let the simulator observe a quiet period after the failed transfer. */
    for(unsigned i=0;i<4;++i) step(&model,1000);
    printf("9 %08" PRIx32 " %08" PRIx32 " 1\n",model.mask,model.output);fflush(stdout);
    unsigned cycles,reads,writes,errors;
    assert(scanf("%u %u %u %u",&cycles,&reads,&writes,&errors)==4);
    assert(reads==expected_reads && writes==expected_writes);
    assert(cycles==reads+writes && errors==1);
    fprintf(stderr,"{\"host_requests\":%u,\"kel_subcycles\":%u,\"kel_read_subcycles\":%u,"
        "\"kel_write_subcycles\":%u,\"injected_berr\":%u,\"gpio_mmio_writes\":%u,"
        "\"gpio_mmio_reads\":%u,\"host_error\":%d,\"slot_result\":%u}\n",transactions,cycles,reads,writes,errors,model.writes,model.reads,terminal_error,terminal_result);
    return 0;
}
