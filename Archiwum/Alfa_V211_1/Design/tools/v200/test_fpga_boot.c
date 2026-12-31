/* SPI protocol, MMIO ownership and fail-closed tests. Host-native seam. */
#include "p4000_fpga_boot.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define B(i) (1u<<(i))
#define MODE (B(23)|B(17)|B(14)|B(15)|B(18))
#define RESET (B(6)|B(7))
struct model {
    uint32_t functions[3], latch, edges, expected, fault;
    uint64_t ticks, first_high, last_clock;
    uint8_t shifted[2];
};
static unsigned function(const struct model *m,unsigned pin)
{ return (m->functions[pin/10]>>(3*(pin%10)))&7; }
static uint32_t read32(void *v,unsigned off)
{
    struct model *m=v;
    if (off<12) return m->functions[off/4];
    assert(off==0x34);assert(function(m,27)==0);
    return ((m->fault==1 || (m->edges>=m->expected && m->fault!=2) ||
             (m->fault==4 && m->first_high)) ? B(27) : 0);
}
static void write32(void *v,unsigned off,uint32_t value)
{
    struct model *m=v;
    if (off<12) { m->functions[off/4]=value; return; }
    assert(off==0x1c || off==0x28);
    uint32_t prev=m->latch;
    if (off==0x1c) m->latch|=value;
    else m->latch&=~value;
    if ((m->latch&RESET)==RESET && (prev&RESET)!=RESET) {
        assert(!m->first_high && m->ticks>=10000);
        assert((m->latch&B(22)) && function(m,22)==1);
        m->first_high=m->ticks;
    }
    if (m->first_high && (m->latch&B(22)) && !(prev&B(22))) {
        assert((m->latch&MODE)==MODE && !(m->latch&(B(24)|B(5))));
        assert((m->latch&RESET)==RESET && m->ticks-m->first_high>=1000);
        assert(function(m,22)==1 && function(m,10)==1 && function(m,27)==0);
        assert(m->ticks>m->last_clock);m->last_clock=m->ticks;
        if (m->edges<16) m->shifted[m->edges/8]=(uint8_t)((m->shifted[m->edges/8]<<1)|!!(m->latch&B(10)));
        else assert(!(m->latch&B(10)));
        ++m->edges;
    }
}
static uint64_t counter(void *v) {
    struct model *m=v;
    if (m->fault!=3 && !(m->fault==5&&m->edges>=3)) ++m->ticks;
    return m->ticks;
}
static void barrier(void *v){(void)v;}
static void test_spi(const struct p4000_boot_image *im,unsigned fault)
{
    // Initial alternate functions on unowned pins must be preserved.
    struct model m = {.fault=fault,.expected=16+100,.functions={4u,0u,3u<<24}};
    struct p4000_gpio_io io={&m,read32,write32,counter,barrier,1000000,2000};
    int rc=p4000_fpga_configure(&io,im);
    assert((rc==0)==(!fault && im));
    assert(function(&m,0)==4 && function(&m,28)==3 && function(&m,27)==0);
    assert(function(&m,5)==1 && !(m.latch&B(5)));
    for (unsigned i=0;i<28;++i)
        if ((MODE|B(10)|B(22)|B(24))&B(i)) assert(function(&m,i)==0);
    assert(function(&m,6)==1 && function(&m,7)==1);
    if (rc) assert(!(m.latch&RESET));
    else {
        assert((m.latch&RESET)==RESET && m.edges==144 && (m.latch&B(22)));
        assert(memcmp(m.shifted,im->bitstream,2)==0);
    }
}
int main(int argc,char **argv)
{
    assert(argc==2);
    FILE *f=fopen(argv[1],"rb");assert(f);
    assert(fseek(f,0,SEEK_END)==0);long n=ftell(f);rewind(f);
    uint8_t *data=malloc(n);assert(data && fread(data,1,n,f)==(size_t)n);fclose(f);
    struct p4000_boot_image im;
    assert(!p4000_boot_decode(data,n,&im) && im.bitstream_bytes==2 && im.rom_bytes==262144);
    assert(im.rom[0]==0x57 && im.rom[im.rom_bytes-1]==0x9a);
    for (unsigned fault=0;fault<=5;++fault) test_spi(&im,fault);
    test_spi(NULL,0);
    unsigned offsets[]={0,8,12,16,20,24,25,26,(unsigned)n-1};
    for (size_t i=0;i<sizeof(offsets)/sizeof(*offsets);i++) {
        data[offsets[i]]^=0x80;
        assert(p4000_boot_decode(data,n,&im) && !im.bitstream);
        data[offsets[i]]^=0x80;
    }
    assert(p4000_boot_decode(data,n-1,&im) && !im.bitstream);
    assert(p4000_boot_decode(NULL,0,&im) && !im.bitstream);
    free(data);puts("SPI_PASS: valid transfer and 6 failure paths, header/data/ROM corruption, GPIO ownership and reset");
}
