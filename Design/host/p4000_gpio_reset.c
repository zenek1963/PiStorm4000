/* SPDX-License-Identifier: MIT */
#include "p4000_gpio_reset.h"

static void wr(struct p4000_gpio *g, unsigned offset, uint32_t value)
{ g->io.write32(g->io.opaque, offset, value); g->io.barrier(g->io.opaque); }
static uint32_t rd(struct p4000_gpio *g, unsigned offset)
{
    g->io.barrier(g->io.opaque);
    uint32_t value=g->io.read32(g->io.opaque,offset);
    g->io.barrier(g->io.opaque);return value;
}
static bool wait_phase(struct p4000_gpio *g, unsigned microseconds,
                        int sense_level)
{
    uint64_t start=g->io.counter(g->io.opaque);
    uint64_t ticks=((uint64_t)g->io.counter_hz*microseconds+999999u)/1000000u;
    uint64_t max_polls=(uint64_t)g->io.max_counter_polls*microseconds;
    for(uint64_t i=0;i<max_polls;++i) {
        if(sense_level>=0 && ((rd(g,0x34)>>4)&1u)==(unsigned)sense_level) return true;
        if(g->io.counter(g->io.opaque)-start>=ticks) return sense_level<0;
    }
    return false;
}
int p4000_gpio_reset_setup(struct p4000_gpio *g)
{
    if(!g || !g->initialized || g->failed || g->busy) return P4000_ERR_STATE;
    wr(g,0x28,1u<<5); /* Low latch BEFORE output mode. */
    uint32_t fsel=rd(g,0);
    fsel&=~(0x1ffu|(7u<<12)|(7u<<15)); /* GPIO0..2 IPL and GPIO4 input; GPIO5 output. */
    fsel|=1u<<15;wr(g,0,fsel);
    if(!wait_phase(g,10,-1)) { g->failed=true; return P4000_ERR_IO; }
    return 0;
}
int p4000_gpio_reset_cpu(struct p4000_gpio *g,struct p4000_transport *c)
{
    if(!g || !c || !g->initialized || g->failed || g->busy) return P4000_ERR_STATE;
    int error=p4000_disarm(c);
    if(error) return error;
    g->busy=true;
    wr(g,0x28,1u<<5);
    if(!wait_phase(g,10,-1)) goto failed;
    wr(g,0x1c,1u<<5);
    if(!wait_phase(g,100000,0)) goto failed;
    if(!wait_phase(g,150000,-1)) goto failed;
    wr(g,0x28,1u<<5);
    if(!wait_phase(g,100000,1)) goto failed;
    if(!wait_phase(g,10,-1)) goto failed;
    g->busy=false;
    error=p4000_probe_and_arm(c);
    if(error) c->halted=true;
    return error;
failed:
    /* Do not re-arm an uncertain reset; no register write is retried. */
    wr(g,0x28,1u<<5);
    g->busy=false;g->failed=true;c->halted=true;
    return P4000_ERR_TIMEOUT;
}
