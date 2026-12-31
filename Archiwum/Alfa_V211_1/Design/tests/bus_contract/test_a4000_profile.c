/* SPDX-License-Identifier: MIT */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "p4000_a4000_profile.h"
/* Actual pinned embedded ROM: tests spacing without altering mapped bytes. */
#include "../../host/integration/upstream_cf4b8f9/src/boards/devicetree.h"
static unsigned checks;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAIL:%d:%s\n",__LINE__,#x);exit(1);}}while(0)
int main(void)
{
    struct p4000_ram_plan p;
    for(uint64_t base=0;base<=0x08000000u;base+=0x200000u)
    for(uint64_t end=base+0x200000u;end<=0x20200000u;end+=0x200000u) {
        bool good=end>=0x10200000u && end<=0x20000000u;
        p.guest_base=0xa5;
        CHECK((p4000_a4000_ram_plan(base,end-base,&p)==0)==good);
        if(good) {
            CHECK(p.guest_base==0x08000000 && p.guest_bytes==0x08000000);
            CHECK(p.pool_base==0x10000000 && p.pool_bytes==end-0x10000000);
            CHECK((uint64_t)p.pool_base>=((uint64_t)p.guest_base+p.guest_bytes));
        } else CHECK(p.guest_base==0xa5);
    }
    CHECK(p4000_a4000_ram_plan(0x01000000,0x17000000,&p)==0);
    CHECK(p.pool_base==0x10000000 && p.pool_bytes==0x08000000);
    CHECK(p4000_a4000_ram_plan(0x08000001,0x18000000,&p)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_a4000_ram_plan(UINT64_MAX,2,&p)==P4000_ERR_ARGUMENT);
    CHECK(p4000_a4000_ram_plan(0,0,&p)==P4000_ERR_ARGUMENT);
    for(uint64_t base=0;base<=0x20000000u;base+=0x200000u)
    for(uint64_t bytes=0;bytes<=0x20200000u;bytes+=0x200000u) {
        uint64_t remaining=0xa5,physical=0x5a;
        bool good=bytes>=0x200000u && base+bytes>=0x10200000u && base+bytes<=0x20000000u;
        CHECK((p4000_a4000_page_pool(base,bytes,&remaining,&physical)==0)==good);
        if(good) {CHECK(remaining==bytes-0x200000u);CHECK(physical==base+remaining && physical>=0x10000000u);}
        else CHECK(remaining==0xa5 && physical==0x5a);
    }
    uint64_t remaining,physical;
    CHECK(p4000_a4000_page_pool(UINT64_MAX,2,&remaining,&physical)==P4000_ERR_ARGUMENT);
    uint64_t pool=0x08000000;
    for(unsigned i=0;i<64;i++) {
        CHECK(p4000_a4000_page_pool(0x10000000,pool,&remaining,&physical)==0);
        CHECK(physical==0x17e00000u-((uint64_t)i<<21));pool=remaining;
    }
    CHECK(pool==0 && p4000_a4000_page_pool(0x10000000,pool,&remaining,&physical)==P4000_ERR_UNSUPPORTED);
    for(uint64_t a=0;a<=UINT32_MAX;a+=0x10000) {
        CHECK(p4000_a4000_virtual_config((uint32_t)a,true)==(a==0xff000000));
        CHECK(!p4000_a4000_virtual_config((uint32_t)a,false));
        bool valid=a>=0x10000000 && a<=0x7fff0000;
        CHECK(p4000_a4000_virtual_map((uint32_t)a,0x10000)==valid);
    }
    CHECK(!p4000_a4000_virtual_map(0x7fff0000,0x10001));
    CHECK(!p4000_a4000_virtual_map(0x10000001,4096));
    CHECK(!p4000_a4000_virtual_map(0x10000000,0));
    for(unsigned ac=1;ac<=2;ac++)for(unsigned sc=1;sc<=2;sc++) {
        uint32_t cells[4];unsigned count;
        CHECK(p4000_a4000_fdt_ram(ac,sc,cells,&count)==0 && count==ac+sc);
        uint64_t base=0,size=0;for(unsigned i=0;i<ac;i++)base=(base<<32)|cells[i];
        for(unsigned i=0;i<sc;i++)size=(size<<32)|cells[ac+i];
        CHECK(base==0x08000000 && size==0x08000000);
    }
    uint32_t cells[4];unsigned count;
    CHECK(p4000_a4000_fdt_ram(3,1,cells,&count)==P4000_ERR_ARGUMENT);
    uint8_t rom[128];for(unsigned i=0;i<sizeof rom;i++)rom[i]=(uint8_t)i;
    uint64_t a=0,b=0;
    CHECK(p4000_a4000_config_read(rom,sizeof rom,0xff000000,16,&a,&b)==0);
    CHECK(a==UINT64_C(0x00ffffff04ffffff) && b==UINT64_C(0x08ffffff0cffffff));
    CHECK(p4000_a4000_config_read(rom,sizeof rom,0xff000100,16,&a,&b)==0);
    CHECK(a==UINT64_C(0x02ffffff06ffffff) && b==UINT64_C(0x0affffff0effffff));
    for(unsigned reg=0;reg<=0x7c;reg+=4) {
        CHECK(p4000_a4000_config_read(rom,sizeof rom,0xff000000u+reg,1,&a,NULL)==0 && a==rom[reg]);
        CHECK(p4000_a4000_config_read(rom,sizeof rom,0xff000100u+reg,1,&a,NULL)==0 && a==rom[reg+2]);
    }
    CHECK(p4000_a4000_config_read(rom,sizeof rom,0xff000002,2,&a,NULL)==0 && a==0xffff);
    CHECK(p4000_a4000_config_read(rom,sizeof rom,0xff00fffc,4,&a,NULL)==0 && a==0xffffffffu);
    a=0xa5;CHECK(p4000_a4000_config_read(rom,sizeof rom,0xff00fffc,8,&a,NULL)==P4000_ERR_ARGUMENT && a==0xa5);
    CHECK(p4000_a4000_config_read(rom,sizeof rom,0xe80000,1,&a,NULL)==P4000_ERR_ARGUMENT);
    for(unsigned value=0;value<=65535;value++) {
        uint16_t base=0;bool low=false;
        CHECK(p4000_a4000_config_write(0xff000044,2,value,&base,&low)==P4000_CONFIG_MAP && base==value && !low);
        CHECK(p4000_a4000_config_write(0xff000048,1,value&0xff,&base,&low)==P4000_CONFIG_IGNORE && low);
        CHECK(p4000_a4000_config_write(0xff000044,1,value>>8,&base,&low)==P4000_CONFIG_MAP && base==value && !low);
    }
    uint16_t base=0xa55a;bool low=false;
    CHECK(p4000_a4000_config_write(0xff000044,1,0,&base,&low)==P4000_ERR_UNSUPPORTED && base==0xa55a && !low);
    CHECK(p4000_a4000_config_write(0xff000048,2,0,&base,&low)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_a4000_config_write(0xe80044,2,0,&base,&low)==P4000_ERR_ARGUMENT);
    low=true;CHECK(p4000_a4000_config_write(0xff00004c,1,0,&base,&low)==P4000_CONFIG_SHUTUP && !low);
    for(unsigned reg=0;reg<0x40;reg+=4) {
        CHECK(p4000_a4000_config_read(devicetree_bin,sizeof devicetree_bin,0xff000000u+reg,1,&a,NULL)==0);
        CHECK(p4000_a4000_config_read(devicetree_bin,sizeof devicetree_bin,0xff000100u+reg,1,&b,NULL)==0);
        CHECK(((a&0xf0)|(b>>4))==((devicetree_bin[reg]&0xf0)|(devicetree_bin[reg+2]>>4)));
    }
    CHECK(p4000_a4000_config_read(devicetree_bin,sizeof devicetree_bin,0xff000000,1,&a,NULL)==0 && a==0x90);
    CHECK(p4000_a4000_config_read(devicetree_bin,sizeof devicetree_bin,0xff000100,1,&a,NULL)==0 && a==0x20);
    struct p4000_virtual_maps maps={0};
    CHECK(p4000_a4000_reserve_virtual(&maps,0x10000000,0x20000,devicetree_bin,sizeof devicetree_bin)==0);
    CHECK(maps.count==1 && maps.region[0].bytes==0x20000);
    CHECK(p4000_a4000_reserve_virtual(&maps,0x10000000,4096,devicetree_bin,sizeof devicetree_bin)==P4000_ERR_UNSUPPORTED && maps.count==1);
    CHECK(p4000_a4000_reserve_virtual(&maps,0x10010000,4096,devicetree_bin,sizeof devicetree_bin)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_a4000_reserve_virtual(&maps,0x10020000,0x20001,devicetree_bin,sizeof devicetree_bin)==P4000_ERR_UNSUPPORTED);
    for(unsigned i=1;i<8;i++) CHECK(p4000_a4000_reserve_virtual(&maps,0x10000000+i*0x20000,4096,devicetree_bin,sizeof devicetree_bin)==0);
    CHECK(p4000_a4000_reserve_virtual(&maps,0x20000000,4096,devicetree_bin,sizeof devicetree_bin)==P4000_ERR_UNSUPPORTED && maps.count==8);
    for(unsigned extended=0;extended<2;extended++) for(unsigned code=0;code<8;code++) {
        uint8_t test_rom[12]={0x80,0,(uint8_t)(code<<4),0,0,0,0,0,(uint8_t)(extended?0xc0:0xe0),0,0xf0,0};
        struct p4000_virtual_maps one={0};
        int status=p4000_a4000_reserve_virtual(&one,0x40000000,4096,test_rom,sizeof test_rom);
        CHECK((status==0)==(!extended || code<7));
        if(status==0) {
            uint32_t expected=extended?(0x1000000u<<code):(code?(0x10000u<<(code-1)):0x800000u);
            CHECK(one.region[0].bytes==expected);
            struct p4000_virtual_maps big={0};
            CHECK(p4000_a4000_reserve_virtual(&big,0x40000000,expected+1,test_rom,sizeof test_rom)==P4000_ERR_UNSUPPORTED);
        }
    }
    const char *bad[]={"fast_page_zero","enable_c0_slow","enable_c8_slow","enable_d0_slow",
        "move_slow_to_chip","swap_df0_with_df1","swap_df0_with_df2","swap_df0_with_df3",
        "z2_ram_size=8","z2_ram_size=4","z2_ram_size=2","z2_ram_size=1","vc4.mem=16","vc4.mem=128"};
    for(unsigned i=0;i<sizeof bad/sizeof bad[0];i++) {
        CHECK(!p4000_a4000_bootargs(bad[i]));char buf[128];snprintf(buf,sizeof buf,"sd.unit0=ro %s enable_cache",bad[i]);
        CHECK(!p4000_a4000_bootargs(buf));
    }
    CHECK(p4000_a4000_bootargs("sd.unit0=ro enable_cache z2_ram_size=0 vc4.mem=0\n"));
    CHECK(p4000_a4000_bootargs(""));CHECK(!p4000_a4000_bootargs(NULL));
    printf("A4000_PROFILE_PASS checks=%u guest_ram=08000000-0FFFFFFF virtual_config=FF000000\n",checks);
}
