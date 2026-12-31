/* SPDX-License-Identifier: MIT */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "p4000_irq_frame.h"
#include "p4000_emu68_context.h"
static unsigned checks;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAIL:%d:%s\n",__LINE__,#x);exit(1);}}while(0)
#include "register_test_backend.h"
int main(void)
{
    struct mock m;struct p4000_transport t;uint8_t vector=0xa5;
    setup(&m,&t,false);unsigned calls=m.io_calls;
    CHECK(p4000_iack(&t,3,100,&vector)==P4000_ERR_UNSUPPORTED);
    CHECK(m.io_calls==calls && vector==0xa5);
    m.caps=P4000_CAPS_DRAFT1|P4000_CAP_IACK;
    CHECK(p4000_probe_and_arm(&t)==0);
    calls=m.io_calls;
    CHECK(p4000_iack(&t,0,100,&vector)==P4000_ERR_ARGUMENT);
    CHECK(p4000_iack(&t,8,100,&vector)==P4000_ERR_ARGUMENT);
    CHECK(p4000_iack(&t,3,0,&vector)==P4000_ERR_ARGUMENT);
    CHECK(p4000_iack(&t,3,10,NULL)==P4000_ERR_ARGUMENT);
    CHECK(p4000_submit(&t,0,0xfffffff7,0,P4000_SIZE_BYTE,true,false,7,10)==P4000_ERR_UNSUPPORTED);
    CHECK(m.io_calls==calls && vector==0xa5);
    for(unsigned level=1;level<=7;level++) {
        m.responses[level-1]=24+level;
        CHECK(p4000_iack(&t,level,100,&vector)==0);CHECK(vector==24+level);
        CHECK(m.executions[level-1].address==(0xfffffff1u|(level<<1)));
        CHECK(m.executions[level-1].fc==7 && m.executions[level-1].read);
        CHECK(m.executions[level-1].size==0);
        CHECK((m.slots[0].commit&0x4000u)!=0);
    }
    const unsigned responses[]={0,15,24,255};
    for(unsigned i=0;i<4;i++) {m.responses[7+i]=responses[i];CHECK(p4000_iack(&t,3,100,&vector)==0);CHECK(vector==responses[i]);}
    t.pending[1].present=true;calls=m.io_calls;
    CHECK(p4000_iack(&t,3,100,&vector)==P4000_ERR_BUSY);CHECK(m.io_calls==calls);
    t.pending[1].present=false;
    m.responses[11]=256;vector=0xa5;
    CHECK(p4000_iack(&t,3,100,&vector)==0);
    CHECK(!t.halted && !t.pending[0].present && vector==0); /* numeric byte truncation */
    setup(&m,&t,false);m.caps|=P4000_CAP_IACK;CHECK(p4000_probe_and_arm(&t)==0);
    m.fail_completion_at=1;m.failure_result=P4000_RESULT_ENGINE;vector=0xa5;
    CHECK(p4000_iack(&t,3,100,&vector)==P4000_ERR_TERMINATION);
    CHECK(vector==0xa5 && t.pending[0].present && m.acknowledgments==0);
    setup(&m,&t,false);m.caps|=P4000_CAP_IACK;CHECK(p4000_probe_and_arm(&t)==0);
    m.responses[0]=27;m.fault_on_ack_at=1;vector=0xa5;
    CHECK(p4000_iack(&t,3,100,&vector)==P4000_ERR_FATAL);CHECK(vector==0xa5);
    struct p4000_irq_plan p;
    CHECK(p4000_external_sample_valid(0,0));
    CHECK(p4000_external_sample_valid(2,2));
    CHECK(!p4000_external_sample_valid(0,1));
    CHECK(!p4000_external_sample_valid(1,1));
    CHECK(!p4000_external_sample_valid(1,2));
    CHECK(!p4000_external_sample_valid(0,2));
    CHECK(!p4000_external_sample_valid(UINT32_MAX,0));
    for(unsigned sr=0;sr<=65535;sr++) {
        uint16_t decoded=p4000_canonical_sr((uint16_t)sr);
        CHECK((decoded&~3u)==(sr&~3u));
        CHECK((decoded&1u)==((sr>>1)&1u) && ((decoded>>1)&1u)==(sr&1u));
        CHECK(p4000_canonical_sr(decoded)==sr);
    }
    struct p4000_irq_scheduler scheduler={0};
    struct p4000_irq_selection selected;
    selected=p4000_irq_select(&scheduler,0,true,false,0x2700);
    CHECK(selected.level==0); /* caller retains masked ARM pending bit */
    selected=p4000_irq_select(&scheduler,0,true,false,0x2000);
    CHECK(selected.level==6 && !selected.physical);
    p4000_irq_observe(&scheduler,7);
    selected=p4000_irq_select(&scheduler,7,false,false,0x2700);
    CHECK(selected.level==7 && selected.physical);
    p4000_irq_accept(&scheduler,selected);
    for(unsigned i=0;i<100;i++) {
        p4000_irq_observe(&scheduler,7);
        CHECK(p4000_irq_select(&scheduler,7,false,false,0x2700).level==0);
    }
    p4000_irq_observe(&scheduler,2);p4000_irq_observe(&scheduler,7);
    selected=p4000_irq_select(&scheduler,7,false,false,0x2700);
    CHECK(selected.level==7 && selected.physical);
    p4000_irq_accept(&scheduler,selected);
    p4000_irq_observe(&scheduler,0);p4000_irq_observe(&scheduler,7);
    p4000_irq_observe(&scheduler,0); /* latched short NMI survives deassertion */
    selected=p4000_irq_select(&scheduler,0,false,false,0x2700);
    CHECK(selected.level==7 && selected.physical);
    p4000_irq_accept(&scheduler,selected);
    CHECK(p4000_irq_select(&scheduler,0,false,false,0x2700).level==0);
    selected=p4000_irq_select(&scheduler,6,true,false,0x2000);
    CHECK(selected.level==6 && selected.physical); /* physical wins tie */
    p4000_irq_observe(&scheduler,0);p4000_irq_observe(&scheduler,7);
    selected=p4000_irq_select(&scheduler,7,false,false,0x2700);
    p4000_irq_observe(&scheduler,0);p4000_irq_observe(&scheduler,7);
    p4000_irq_accept(&scheduler,selected); /* cannot erase newer generation */
    selected=p4000_irq_select(&scheduler,7,false,false,0x2700);
    CHECK(selected.level==7 && selected.physical);
    p4000_irq_accept(&scheduler,selected);
    CHECK(p4000_irq_select(&scheduler,7,false,false,0x2700).level==0);
    for(unsigned level=1;level<=7;level++) for(unsigned v=0;v<=255;v++) {
        CHECK(p4000_irq_plan(0xc015,0x12345678,0x9000,0x8000,0x1000,level,v,&p)==0);
        CHECK(p.stack==0x7ff8 && p.saved_pc==0x12345678 && p.saved_sr==0xc015);
        CHECK(p.format_vector==v*4 && p.vector_address==0x1000+v*4);
        CHECK(p.new_sr==(0x2015|(level<<8)));
        CHECK(p4000_irq_plan(0xe015,0x12345678,0x9000,0x8000,0x1000,level,v,&p)==0);
        CHECK(p.stack==0x8ff8 && p.new_sr==(0x2015|(level<<8)));
    }
    p.stack=0xa5a5;
    CHECK(p4000_irq_plan(0x3000,0,0x9000,0x8000,0,3,27,&p)==P4000_ERR_UNSUPPORTED);
    CHECK(p.stack==0xa5a5);
    CHECK(p4000_irq_plan(0,0,0,7,0,3,27,&p)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_irq_plan(0,0,0,0x8000,0xfffffffeu,3,27,&p)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_irq_plan(0,0,0,0x8000,0,0,27,&p)==P4000_ERR_ARGUMENT);
    printf("IACK_AND_FRAME_PASS checks=%u vectors=256 levels=7\n",checks);
    return 0;
}
