/* SPDX-License-Identifier: MIT */
#include "p4000_a4000_profile.h"
#include <string.h>
bool p4000_a4000_bootargs(const char *args)
{
    const char *forbidden[]={"fast_page_zero","enable_c0_slow","enable_c8_slow",
        "enable_d0_slow","move_slow_to_chip","swap_df0_with_df1",
        "swap_df0_with_df2","swap_df0_with_df3"};
    if(!args) return false;
    while(*args) {
        while(*args==' ' || *args=='\t' || *args=='\n' || *args=='\r') ++args;
        const char *end=args;while(*end && *end!=' ' && *end!='\t' && *end!='\n' && *end!='\r') ++end;
        size_t n=(size_t)(end-args);
        for(unsigned i=0;i<sizeof forbidden/sizeof forbidden[0];i++)
            if(n==strlen(forbidden[i]) && !memcmp(args,forbidden[i],n)) return false;
        if(n>=12 && !memcmp(args,"z2_ram_size=",12) && (n!=13 || args[12]!='0')) return false;
        if(n>=8 && !memcmp(args,"vc4.mem=",8) && (n!=9 || args[8]!='0')) return false;
        args=end;
    }
    return true;
}
int p4000_a4000_ram_plan(uint64_t base,uint64_t bytes,struct p4000_ram_plan *out)
{
    const uint64_t end=(uint64_t)P4000_CPU_RAM_BASE+P4000_CPU_RAM_BYTES;
    if(!out || !bytes || base>UINT64_MAX-bytes) return P4000_ERR_ARGUMENT;
    if(base>P4000_CPU_RAM_BASE || base+bytes<end+0x200000u ||
       base+bytes>0x20000000u || ((base|bytes)&0x1fffffu)) return P4000_ERR_UNSUPPORTED;
    *out=(struct p4000_ram_plan){P4000_CPU_RAM_BASE,P4000_CPU_RAM_BYTES,
        (uint32_t)end,(uint32_t)(base+bytes-end)};
    return 0;
}
int p4000_a4000_page_pool(uint64_t base,uint64_t bytes,
                           uint64_t *remaining,uint64_t *physical)
{
    if(!remaining || !physical || base>UINT64_MAX-bytes)
        return P4000_ERR_ARGUMENT;
    if(bytes<0x200000u || ((base|bytes)&0x1fffffu) ||
       base+bytes>0x20000000u || base+bytes-0x200000u<0x10000000u)
        return P4000_ERR_UNSUPPORTED;
    *remaining=bytes-0x200000u;*physical=base+*remaining;return 0;
}
bool p4000_a4000_virtual_config(uint32_t a,bool is_z3)
{ return is_z3 && (a&0xffff0000u)==0xff000000u; }
bool p4000_a4000_virtual_map(uint32_t base,uint32_t bytes)
{ return bytes && !(base&0xffffu) && base>=0x10000000u && base<=0x7fffffffu &&
         bytes-1u<=0x7fffffffu-base; }
int p4000_a4000_reserve_virtual(struct p4000_virtual_maps *maps,uint32_t base,
    uint32_t mapped_bytes,const uint8_t *rom,uint32_t rom_bytes)
{
    if(!maps || !rom || rom_bytes<12 || maps->count>P4000_VIRTUAL_MAPS)
        return P4000_ERR_ARGUMENT;
    unsigned type=(rom[0]&0xf0u)|(rom[2]>>4);
    unsigned flags=(~((rom[8]&0xf0u)|(rom[10]>>4)))&0xffu;
    unsigned code=type&7u;uint32_t aperture;
    if((type&0xc0u)!=0x80u || !(flags&0x10u)) return P4000_ERR_UNSUPPORTED;
    if(flags&0x20u) {
        if(code==7) return P4000_ERR_UNSUPPORTED;
        aperture=UINT32_C(0x01000000)<<code;
    } else aperture=code?(UINT32_C(0x10000)<<(code-1)):UINT32_C(0x800000);
    if(!mapped_bytes || mapped_bytes>aperture || (base&(aperture-1u)) ||
       !p4000_a4000_virtual_map(base,aperture) || maps->count==P4000_VIRTUAL_MAPS)
        return P4000_ERR_UNSUPPORTED;
    for(unsigned i=0;i<maps->count;i++)
        if((uint64_t)base<((uint64_t)maps->region[i].base+maps->region[i].bytes) &&
           (uint64_t)maps->region[i].base<((uint64_t)base+aperture))
            return P4000_ERR_UNSUPPORTED;
    maps->region[maps->count].base=base;maps->region[maps->count].bytes=aperture;
    maps->region[maps->count].mapped_bytes=mapped_bytes;
    maps->count++;return 0;
}
int p4000_a4000_fdt_ram(unsigned ac,unsigned sc,uint32_t cells[4],unsigned *count)
{
    if(!cells || !count || ac<1 || ac>2 || sc<1 || sc>2) return P4000_ERR_ARGUMENT;
    for(unsigned i=0;i<4;i++) cells[i]=0;
    cells[ac-1]=P4000_CPU_RAM_BASE;cells[ac+sc-1]=P4000_CPU_RAM_BYTES;
    *count=ac+sc;return 0;
}
int p4000_a4000_config_write(uint32_t address,unsigned bytes,uint64_t value,
                             uint16_t *base_word,bool *low_seen)
{
    if(!base_word || !low_seen || !p4000_a4000_virtual_config(address,true))
        return P4000_ERR_ARGUMENT;
    unsigned offset=address&0xffffu;
    if(offset==0x4c) { *low_seen=false;return P4000_CONFIG_SHUTUP; }
    if(offset==0x48) {
        if(bytes!=1) return P4000_ERR_UNSUPPORTED;
        *base_word=(uint16_t)(value&0xffu);*low_seen=true;return P4000_CONFIG_IGNORE;
    }
    if(offset==0x44) {
        if(bytes==2) *base_word=(uint16_t)value;
        else if(bytes==1 && *low_seen) *base_word=(uint16_t)((value&0xffu)<<8)|(*base_word&0xffu);
        else return P4000_ERR_UNSUPPORTED;
        *low_seen=false;return P4000_CONFIG_MAP;
    }
    return P4000_CONFIG_IGNORE;
}
int p4000_a4000_config_read(const uint8_t *rom,uint32_t rom_bytes,uint32_t address,
                            unsigned bytes,uint64_t *first,uint64_t *second)
{
    if(!rom || !first || !p4000_a4000_virtual_config(address,true) ||
       (bytes!=1 && bytes!=2 && bytes!=4 && bytes!=8 && bytes!=16) ||
       (bytes==16 && !second) || (address&0xffffu)>0x10000u-bytes)
        return P4000_ERR_ARGUMENT;
    uint64_t a=0,b=0;uint32_t offset=address&0xffffu;
    for(unsigned i=0;i<bytes;i++) {
        /* Source ROM tables use Z2 nibble spacing (+2). In Z3 config
         * space the same logical register has its low nibble at +0x100.
         * Only D31:28 / the high byte's upper nibble is meaningful. */
        unsigned lane=offset+i;unsigned index=UINT32_MAX;
        if(lane<=0x7c && !(lane&3u)) index=lane;
        else if(lane>=0x100 && lane<=0x17c && !(lane&3u)) index=lane-0x100+2;
        uint8_t v=index<rom_bytes?rom[index]:0xff;
        if(i<8) a=(a<<8)|v;else b=(b<<8)|v;
    }
    *first=a;if(bytes==16)*second=b;return 0;
}
