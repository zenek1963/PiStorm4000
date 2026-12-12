/* SPDX-License-Identifier: MIT */
#include "p4000_mmu_unmap.h"
static volatile uint64_t *table(uint64_t descriptor,p4000_table_resolver resolve,void *opaque)
{
    if((descriptor&3u)!=3u) return NULL; /* Never split/free a block during reset. */
    uint64_t physical=descriptor&UINT64_C(0x0000fffffffff000);
    if(physical<0x10000000u || physical>0x1ffff000u) return NULL;
    return resolve(opaque,physical);
}
int p4000_unmap_prepare(struct p4000_unmap_plan *plan,const struct p4000_virtual_maps *maps,
    volatile uint64_t *root,p4000_table_resolver resolve,void *opaque)
{
    if(plan) { plan->count=0;plan->prepared=false; }
    if(!plan || !maps || !root || !resolve || maps->count>P4000_VIRTUAL_MAPS)
        return P4000_ERR_ARGUMENT;
    for(unsigned r=0;r<maps->count;r++) {
        uint32_t base=maps->region[r].base,bytes=maps->region[r].mapped_bytes;
        if(!bytes || (bytes&4095u) || bytes>maps->region[r].bytes ||
           !p4000_a4000_virtual_map(base,bytes)) return P4000_ERR_UNSUPPORTED;
        for(uint64_t address=base;address<(uint64_t)base+bytes;address+=4096) {
            volatile uint64_t *parent1=&root[(address>>30)&511u];uint64_t value1=*parent1;
            volatile uint64_t *l2=table(value1,resolve,opaque);
            if(!l2) return P4000_ERR_UNSUPPORTED;
            volatile uint64_t *parent2=&l2[(address>>21)&511u];uint64_t value2=*parent2;
            volatile uint64_t *l3=table(value2,resolve,opaque);
            if(!l3) return P4000_ERR_UNSUPPORTED;
            volatile uint64_t *entry=&l3[(address>>12)&511u];uint64_t value=*entry;
            if((value&3u)!=3u || plan->count==P4000_UNMAP_MAX_PAGES)
                return P4000_ERR_UNSUPPORTED;
            for(unsigned i=0;i<plan->count;i++) if(plan->page[i].entry==entry)
                return P4000_ERR_UNSUPPORTED;
            plan->page[plan->count].entry=entry;plan->page[plan->count].expected=value;
            plan->page[plan->count].parent1=parent1;plan->page[plan->count].expected1=value1;
            plan->page[plan->count].parent2=parent2;plan->page[plan->count].expected2=value2;
            plan->count++;
        }
    }
    plan->prepared=true;return 0;
}
int p4000_unmap_commit(struct p4000_unmap_plan *plan,void (*synchronize)(void *),void *opaque)
{
    if(!plan || !synchronize || !plan->prepared || plan->count>P4000_UNMAP_MAX_PAGES) return P4000_ERR_ARGUMENT;
    for(unsigned i=0;i<plan->count;i++)
        if(!plan->page[i].entry || !plan->page[i].parent1 || !plan->page[i].parent2 ||
           *plan->page[i].entry!=plan->page[i].expected ||
           *plan->page[i].parent1!=plan->page[i].expected1 ||
           *plan->page[i].parent2!=plan->page[i].expected2)
            return P4000_ERR_STATE;
    for(unsigned i=0;i<plan->count;i++) *plan->page[i].entry=0;
    synchronize(opaque);plan->count=0;plan->prepared=false;return 0;
}
