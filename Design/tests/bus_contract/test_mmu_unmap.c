/* SPDX-License-Identifier: MIT */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "p4000_mmu_unmap.h"
static unsigned checks;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAIL:%d:%s\n",__LINE__,#x);exit(1);}}while(0)
struct model { uint64_t page[80][512];unsigned used,resolves,syncs; };
static struct model model,before;
static struct p4000_unmap_plan plan;
static uint64_t *new_table(void) { CHECK(model.used<80);return model.page[model.used++]; }
static uint64_t physical(const uint64_t *p) { return 0x18000000u+(uint64_t)((p-&model.page[0][0])/512)*4096; }
static volatile uint64_t *resolve(void *opaque,uint64_t pa)
{
    struct model *m=opaque;m->resolves++;
    if(pa<0x18000000u || pa>=0x18000000u+m->used*4096 || (pa&4095)) return NULL;
    return m->page[(pa-0x18000000u)/4096];
}
static uint64_t *leaf(uint32_t va)
{
    uint64_t *l1=model.page[0],*l2,*l3;
    if(!l1[va>>30]) l1[va>>30]=physical(new_table())|3;
    l2=(uint64_t *)resolve(&model,l1[va>>30]&~4095u);
    if(!l2[(va>>21)&511]) l2[(va>>21)&511]=physical(new_table())|3;
    l3=(uint64_t *)resolve(&model,l2[(va>>21)&511]&~4095u);
    return &l3[(va>>12)&511];
}
static void sync_tables(void *opaque) { ((struct model *)opaque)->syncs++; }
static void setup(struct p4000_virtual_maps *maps)
{
    memset(&model,0,sizeof model);model.used=1;
    *maps=(struct p4000_virtual_maps){.count=3,.region={
        {0x10000000,0x20000,0x20000},{0x40000000,0x20000,0x10000},{0x7fff0000,0x10000,0x10000}}};
    for(unsigned r=0;r<maps->count;r++) for(unsigned i=0;i<maps->region[r].mapped_bytes;i+=4096)
        *leaf(maps->region[r].base+i)=UINT64_C(0x1a000000)|i|0x783;
    *leaf(0x08000000)=0x08000783; /* CPU-private RAM outside ownership. */
    *leaf(0x10020000)=0x1b000783; /* Adjacent physical/other local map. */
    model.page[0][3]=UINT64_C(0x123400001); /* Unrelated L1 block untouched. */
    model.resolves=0;before=model;
}
int main(void)
{
    struct p4000_virtual_maps maps;setup(&maps);
    CHECK(p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model)==0 && plan.count==64);
    CHECK(!memcmp(model.page,before.page,sizeof model.page));
    CHECK(p4000_unmap_commit(&plan,sync_tables,&model)==0 && model.syncs==1 && !plan.prepared);
    unsigned cleared=0;
    for(unsigned t=0;t<model.used;t++)for(unsigned i=0;i<512;i++) {
        if(model.page[t][i]!=before.page[t][i]) {CHECK(!model.page[t][i]);cleared++;}
    }
    CHECK(cleared==64);CHECK(*leaf(0x08000000)==0x08000783);CHECK(*leaf(0x10020000)==0x1b000783);
    CHECK(p4000_unmap_commit(&plan,sync_tables,&model)==P4000_ERR_ARGUMENT && model.syncs==1);
    for(unsigned which=0;which<3;which++) {
        setup(&maps);CHECK(p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model)==0);
        volatile uint64_t *changed=which==0?plan.page[63].entry:which==1?plan.page[63].parent1:plan.page[63].parent2;
        *changed^=0x1000;before=model;
        CHECK(p4000_unmap_commit(&plan,sync_tables,&model)==P4000_ERR_STATE);
        CHECK(!memcmp(model.page,before.page,sizeof model.page) && !model.syncs);
    }
    for(unsigned type=0;type<4;type++)for(unsigned level=0;level<3;level++) {
        setup(&maps);uint64_t *a=level==0?&model.page[0][0]:level==1?
            (uint64_t *)resolve(&model,model.page[0][0]&~4095u)+128:leaf(0x10000000);
        *a=(*a&~3u)|type;before=model;
        int e=p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model);
        CHECK((e==0)==(type==3));CHECK(!memcmp(model.page,before.page,sizeof model.page));
        if(e) CHECK(!plan.prepared && p4000_unmap_commit(&plan,sync_tables,&model)==P4000_ERR_ARGUMENT);
    }
    const uint32_t bad[]={0,0x08000000,0x0fff0000,0x80000000,0xff000000,0xffff0000,0x10000001};
    for(unsigned i=0;i<sizeof bad/sizeof bad[0];i++) {
        setup(&maps);maps.region[0].base=bad[i];
        CHECK(p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model)==P4000_ERR_UNSUPPORTED);
        CHECK(!model.resolves && !memcmp(model.page,before.page,sizeof model.page));
    }
    setup(&maps);maps.region[1]=maps.region[0];
    CHECK(p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model)==P4000_ERR_UNSUPPORTED && !plan.prepared);
    setup(&maps);CHECK(p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model)==0);
    CHECK(p4000_unmap_prepare(&plan,NULL,model.page[0],resolve,&model)==P4000_ERR_ARGUMENT && !plan.prepared);
    setup(&maps);maps.count=0;CHECK(p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model)==0);
    CHECK(p4000_unmap_commit(&plan,sync_tables,&model)==0 && !memcmp(model.page,before.page,sizeof model.page));
    for(unsigned pages=512;pages<=513;pages++) {
        memset(&model,0,sizeof model);model.used=1;
        maps=(struct p4000_virtual_maps){.count=1,.region={{0x10000000,0x400000,pages*4096}}};
        for(unsigned i=0;i<pages;i++) *leaf(0x10000000+i*4096)=0x1a000783u+i*4096;
        before=model;int result=p4000_unmap_prepare(&plan,&maps,model.page[0],resolve,&model);
        CHECK((result==0)==(pages==512));CHECK(!memcmp(model.page,before.page,sizeof model.page));
        if(result==0) CHECK(plan.count==512 && p4000_unmap_commit(&plan,sync_tables,&model)==0);
        else CHECK(!plan.prepared && p4000_unmap_commit(&plan,sync_tables,&model)==P4000_ERR_ARGUMENT);
    }
    printf("MMU_UNMAP_PASS checks=%u scoped_pages=64 parent_and_leaf_races_rejected=3\n",checks);
}
