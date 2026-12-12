/* SPDX-License-Identifier: MIT
 * Independent pin-level peripheral model. No production backend source is
 * included here. Register semantics below are the prior adversarial fixture.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include "p4000_gpio_backend.h"
#include "p4000_gpio_reset.h"
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL:%d:%s\n",__LINE__,#x); exit(1); } } while (0)
#include "register_test_backend.h"

struct pins {
    uint32_t fsel[3], latch;
    uint64_t now, changed, wr_fall, wr_rise, rd_fall, minimum;
    unsigned calls, pulses, samples, barriers;
    unsigned last_address;
    uint16_t last_data, fixed_read;
    bool initialized, written, stuck, stuck_on_fall, tolerate_timing_failure;
    bool register_model;
    bool reset_model, sense_high, sense_low;
    uint64_t reset_rise, reset_duration;
    unsigned resets;
    struct mock core;
};
static unsigned function(struct pins *p, unsigned pin)
{ return (p->fsel[pin/10] >> (3*(pin%10))) & 7u; }
static bool all_data(struct pins *p, unsigned f)
{
    for(unsigned pin=8;pin<=23;++pin) if(function(p,pin)!=f) return false;
    return true;
}
static uint32_t read32(void *opaque, unsigned offset)
{
    struct pins *p=opaque; ++p->calls;
    if(offset<=8) return p->fsel[offset/4];
    CHECK(offset==0x34);
    CHECK((p->latch & (1u<<7))!=0);
    if(p->reset_model && (p->latch & (1u<<6))) {
        bool high=p->sense_high || (!p->sense_low && !(p->latch&(1u<<5)));
        return (p->latch&~(1u<<4))|((uint32_t)high<<4);
    }
    CHECK((p->latch & (1u<<6))==0);
    CHECK(all_data(p,0));
    CHECK(p->now-p->rd_fall>=p->minimum);
    uint16_t word=p->fixed_read;
    if(p->register_model) CHECK(mock_read(&p->core,(p->latch>>24)&7,&word)==0);
    ++p->samples;
    return (p->latch & ~0xffff00u)|((uint32_t)word<<8);
}
static void write32(void *opaque, unsigned offset, uint32_t value)
{
    struct pins *p=opaque; ++p->calls;
    if(offset<=8) {
        uint32_t old=p->fsel[offset/4]; p->fsel[offset/4]=value;
        if(p->initialized && !p->tolerate_timing_failure && old!=value) {
            CHECK((p->latch & 0xc0u)==0xc0u);
            if(p->written) CHECK(p->now-p->wr_rise>=p->minimum);
        }
        return;
    }
    CHECK(offset==0x1c || offset==0x28);
    CHECK((value & ~(0x07ffffc0u|(p->reset_model?0x20u:0u)))==0);
    uint32_t old=p->latch;
    p->latch=offset==0x1c?old|value:old&~value;
    if(p->reset_model && ((old^p->latch)&0x20u)) {
        if(p->latch&0x20u) {
            CHECK(!p->core.armed && !p->core.active);
            p->reset_rise=p->now;++p->resets;
        } else if(p->resets) p->reset_duration=p->now-p->reset_rise;
    }
    CHECK((p->latch & 0xc0u)!=0); /* D1 reset collision must never occur. */
    if((old^p->latch)&0x07ffff00u) {
        if(p->initialized && p->written && !p->tolerate_timing_failure)
            CHECK(p->now-p->wr_rise>=p->minimum);
        p->changed=p->now;
    }
    if((old & 0x80u) && !(p->latch & 0x80u)) {
        CHECK(all_data(p,1)); CHECK((p->latch&0x40u)!=0);
        CHECK(p->now-p->changed>=p->minimum);
        p->wr_fall=p->now; ++p->pulses;
        p->last_address=(p->latch>>24)&7;
        p->last_data=(uint16_t)(p->latch>>8);
        if(p->register_model) CHECK(mock_write(&p->core,p->last_address,p->last_data)==0);
        if(p->stuck_on_fall) p->stuck=true;
    }
    if(!(old&0x80u) && (p->latch&0x80u)) {
        if(p->initialized && !p->tolerate_timing_failure)
            CHECK(p->now-p->wr_fall>=p->minimum);
        p->written=true; p->wr_rise=p->now;
    }
    if((old&0x40u) && !(p->latch&0x40u)) {
        CHECK(all_data(p,0)); CHECK(p->now-p->changed>=p->minimum);
        p->rd_fall=p->now;
    }
}
static uint64_t counter(void *opaque)
{
    struct pins *p=opaque;
    if(p->register_model) tick(&p->core);
    if(!p->stuck) ++p->now;
    return p->now;
}
static void barrier(void *opaque) { ++((struct pins*)opaque)->barriers; }
static struct p4000_gpio_io io_for(struct pins *p)
{
    return (struct p4000_gpio_io){p,read32,write32,counter,barrier,19200000,1000};
}
static void prepare(struct pins *p,struct p4000_gpio *g,struct p4000_backend *b)
{
    memset(p,0,sizeof *p); p->fsel[0]=0x12345678; p->fsel[1]=0x21436507;
    p->fsel[2]=0x34567012; p->latch=0xa800003f; p->minimum=20;
    struct p4000_gpio_io io=io_for(p);
    CHECK(p4000_gpio_init(g,&io,b)==0); p->initialized=true;
    CHECK((p->fsel[0]&0x0003ffffu)==(0x12345678&0x0003ffffu));
    CHECK((p->fsel[2]&0xffe00000u)==(0x34567012&0xffe00000u));
    CHECK((p->latch&~0x07ffffc0u)==(0xa800003f&~0x07ffffc0u));
    CHECK(all_data(p,0)); CHECK((p->latch&0xc0u)==0xc0u);
}
int main(void)
{
    struct pins p; struct p4000_gpio g; struct p4000_backend b;
    prepare(&p,&g,&b);
    const uint16_t patterns[]={0,0xffff,0x8001,0x55aa,0xa55a,0x0123,0xfedc};
    for(unsigned r=0;r<8;++r) for(unsigned i=0;i<sizeof patterns/sizeof patterns[0];++i) {
        unsigned before=p.pulses;
        CHECK(b.write_reg(b.opaque,r,patterns[i])==0);
        CHECK(p.pulses==before+1); CHECK(p.last_address==r);
        CHECK(p.last_data==patterns[i]); CHECK(all_data(&p,0));
        p.fixed_read=(uint16_t)~patterns[i]; uint16_t out=0;
        CHECK(b.read_reg(b.opaque,r,&out)==0); CHECK(out==(uint16_t)~patterns[i]);
    }
    unsigned before=p.calls;
    CHECK(b.write_reg(b.opaque,8,0)!=0); CHECK(b.read_reg(b.opaque,1,NULL)!=0);
    CHECK(p.calls==before);
    g.busy=true; CHECK(b.read_reg(b.opaque,0,&p.fixed_read)!=0); CHECK(p.calls==before); g.busy=false;
    p.now=UINT64_MAX-5u;
    CHECK(b.write_reg(b.opaque,2,0x89ab)==0); CHECK(p.last_data==0x89ab);
    prepare(&p,&g,&b); p.stuck_on_fall=true; p.tolerate_timing_failure=true;
    CHECK(b.write_reg(b.opaque,3,0xbeef)!=0); CHECK(p.pulses==1);
    CHECK(g.failed && !g.initialized); CHECK(all_data(&p,0)); CHECK((p.latch&0xc0u)==0xc0u);
    before=p.calls; CHECK(b.write_reg(b.opaque,3,0xbeef)!=0); CHECK(p.calls==before); CHECK(p.pulses==1);
    prepare(&p,&g,&b); p.register_model=true;
    struct p4000_transport transport; struct p4000_completion result;
    setup(&p.core,&transport,false);
    p.core.caps|=P4000_CAP_IACK|P4000_CAP_TAS;
    p.core.responses[1]=0x89abcdef;
    CHECK(p4000_init(&transport,&b)==0); CHECK(p4000_probe_and_arm(&transport)==0);
    CHECK(p4000_transfer(&transport,0,0x12345679,0x13579bdf,P4000_SIZE_LONG,false,false,5,30,&result)==0);
    CHECK(p.core.exec_count==1); CHECK(p.core.executions[0].address==0x12345679);
    CHECK(p.core.executions[0].wdata==0x13579bdf); CHECK(p.core.executions[0].fc==5);
    CHECK(p4000_transfer(&transport,1,0xFEDCBA98,0,P4000_SIZE_LONG,true,false,6,30,&result)==0);
    CHECK(result.data_valid && result.data==0x89abcdef);
    CHECK(p.core.executions[1].address==0xFEDCBA98); CHECK(p.core.executions[1].fc==6);
    p.core.responses[2]=27;uint8_t vector=0;
    CHECK(p4000_iack(&transport,3,30,&vector)==0 && vector==27);
    CHECK(p.core.executions[2].address==0xfffffff7u);
    CHECK(p.core.executions[2].fc==7 && (p.core.slots[0].commit&0x4000u));
    p.core.responses[3]=0x7f;uint8_t old=0;
    CHECK(p4000_tas(&transport,0x01fffef1u,5,30,&old)==0 && old==0x7f);
    CHECK(p.core.executions[3].address==0x01fffef1u);
    CHECK((p.core.slots[0].commit&0xc000u)==0x8000u);
    before=p.calls;
    CHECK(p4000_submit(&transport,0,0,0,P4000_SIZE_BYTE,true,true,5,2)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_submit(&transport,0,0,0,P4000_SIZE_BYTE,true,false,7,2)==P4000_ERR_UNSUPPORTED);
    CHECK(p.calls==before);
    p.reset_model=true;
    uint32_t preserved=p.fsel[0]&~(0x1ffu|(7u<<12)|(7u<<15));
    CHECK(p4000_gpio_reset_setup(&g)==0);
    CHECK((p.fsel[0]&~(0x1ffu|(7u<<12)|(7u<<15)))==preserved);
    CHECK(function(&p,0)==0 && function(&p,1)==0 && function(&p,2)==0);
    CHECK(function(&p,4)==0 && function(&p,5)==1);
    CHECK(!(p.latch&0x20u));
    transport.pending[0].present=true;before=p.calls;
    CHECK(p4000_gpio_reset_cpu(&g,&transport)==P4000_ERR_STATE);
    CHECK(p.calls==before && p.resets==0);
    transport.pending[0].present=false;
    CHECK(p4000_gpio_reset_cpu(&g,&transport)==0);
    CHECK(p.resets==1 && p.reset_duration>=2880000u);
    CHECK(transport.armed && !transport.halted && !g.failed);
    CHECK(!(p.latch&0x20u));
    p.sense_high=true;
    CHECK(p4000_gpio_reset_cpu(&g,&transport)==P4000_ERR_TIMEOUT);
    CHECK(p.resets==2 && transport.halted && !transport.armed && g.failed);
    CHECK(!(p.latch&0x20u));before=p.calls;
    CHECK(p4000_gpio_reset_cpu(&g,&transport)==P4000_ERR_STATE);
    CHECK(p.calls==before && p.resets==2);
    p4000_gpio_release(&g); CHECK(all_data(&p,0)); CHECK(!g.initialized);
    printf("GPIO_BACKEND_PASS checks=%u register_write_pulses=%u end_to_end_cycles=%u\n",checks,p.pulses,p.core.exec_count);
    return 0;
}
