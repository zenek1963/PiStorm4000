/* SPDX-License-Identifier: MIT */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "p4000_tas_trap.h"
static unsigned checks;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAIL:%d:%s\n",__LINE__,#x);exit(1);}}while(0)
#include "register_test_backend.h"
#include "pinned_a64_tas.h"
static void emit(uint32_t w[5],unsigned a,unsigned old,unsigned next,unsigned status)
{
    w[0]=ldxrb(a,old);w[1]=orr_immed(next,old,1,25);w[2]=stxrb(a,next,status);
    w[3]=cmp_reg(31,status,LSL,0);w[4]=b_cc(A64_CC_NE,-4);
}
int main(void)
{
    uint64_t regs[32]={0},pc=UINT64_C(0xfffffff000001000);uint32_t words[5];
    struct p4000_tas_trap plan;
    unsigned combinations=0;
    for(unsigned a=0;a<31;a++) for(unsigned old=0;old<31;old++)
    for(unsigned next=0;next<31;next++) for(unsigned status=0;status<31;status++) {
        if(a==old||a==next||a==status||old==next||old==status||next==status)continue;
        regs[a]=0x12345678;emit(words,a,old,next,status);
        CHECK(p4000_tas_decode(words,regs,0x12345678,pc,5,false,P4000_JIT_TAS,&plan)==0);
        CHECK(plan.address_reg==a && plan.old_reg==old && plan.new_reg==next && plan.status_reg==status);
        ++combinations;
    }
    emit(words,3,4,5,6);regs[3]=0x12345678;
    for(unsigned dfsc=0;dfsc<64;dfsc++)
        CHECK(p4000_tas_syndrome(0x96000000u|dfsc)==(dfsc>=5 && dfsc<=7));
    for(unsigned bit=6;bit<=10;bit++) CHECK(!p4000_tas_syndrome(0x96000005u|(1u<<bit)));
    CHECK(!p4000_tas_syndrome(0x92000005u)); /* lower EL */
    CHECK(!p4000_tas_syndrome(0x94000005u)); /* invalid A64 instruction length */
    for(unsigned mode=0;mode<32;mode++) CHECK(p4000_guest_jit_fault(pc,mode)==(mode==5));
    CHECK(!p4000_guest_jit_fault(UINT64_C(0xffffffeffffffffc),5));
    CHECK(p4000_guest_jit_fault(UINT64_C(0xfffffff000000000),5));
    CHECK(!p4000_guest_jit_fault(UINT64_C(0xfffffff004000000),5));
    CHECK(!p4000_guest_jit_fault(pc+1,5));
    CHECK(p4000_tas_decode(words,regs,0x12345678,UINT64_C(0xfffffff003fffff0),5,false,P4000_JIT_TAS,&plan)==P4000_ERR_UNSUPPORTED);
    for(unsigned i=0;i<5;i++)for(unsigned bit=0;bit<32;bit++) {
        uint32_t original=words[i];words[i]^=1u<<bit;
        /* Changed register fields can describe another valid allocation only
         * if all linked uses also change: one-word mutation must reject. */
        CHECK(p4000_tas_decode(words,regs,0x12345678,pc,5,false,P4000_JIT_TAS,&plan)==P4000_ERR_UNSUPPORTED);
        words[i]=original;
    }
    CHECK(p4000_tas_decode(words,regs,0x12345679,pc,5,false,P4000_JIT_TAS,&plan)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_tas_decode(words,regs,0x12345678,pc,5,true,P4000_JIT_TAS,&plan)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_tas_decode(words,regs,0x12345678,pc,5,false,P4000_JIT_ATOMIC,&plan)==P4000_ERR_UNSUPPORTED);
    CHECK(p4000_tas_decode(words,regs,0x12345678,pc,5,false,P4000_JIT_TAS,&plan)==0);
    struct mock m;struct p4000_transport t;
    for(unsigned old=0;old<=255;old++) {
        setup(&m,&t,false);m.caps|=P4000_CAP_TAS|P4000_CAP_IACK;
        CHECK(p4000_probe_and_arm(&t)==0);m.responses[0]=old;uint8_t out=0xa5;
        CHECK(p4000_tas(&t,0x12345678,5,100,&out)==0 && out==old);
        CHECK(m.commits==1 && m.exec_count==1 && m.acknowledgments==1);
        CHECK(m.slots[0].commit==0xac34u);
        CHECK(m.executions[0].address==0x12345678 && m.executions[0].fc==5);
        p4000_tas_complete(&plan,out,regs);
        CHECK(regs[3]==0x12345678 && regs[4]==old && regs[5]==(old|0x80u) && regs[6]==0);
        /* Pinned JIT resumes at CMP(status), then computes NZ00 from old byte. */
        CHECK(((regs[4]>>7)&1u)==((old>>7)&1u));CHECK((regs[4]==0)==(old==0));
    }
    setup(&m,&t,true);uint8_t old=0xa5;unsigned calls=m.io_calls;
    CHECK(p4000_tas(&t,0,5,100,&old)==P4000_ERR_UNSUPPORTED && m.io_calls==calls);
    setup(&m,&t,false);m.caps|=P4000_CAP_TAS;CHECK(p4000_probe_and_arm(&t)==0);
    calls=m.io_calls;
    for(unsigned fc=0;fc<8;fc++)if(fc!=1 && fc!=5)CHECK(p4000_tas(&t,0,fc,100,&old)==P4000_ERR_UNSUPPORTED);
    CHECK(m.io_calls==calls && old==0xa5);
    m.fail_commit_io=true;
    CHECK(p4000_tas(&t,0,1,100,&old)==P4000_ERR_IO);
    CHECK(m.commits==1 && old==0xa5 && t.halted && t.pending[0].present);
    calls=m.io_calls;CHECK(p4000_tas(&t,0,1,100,&old)==P4000_ERR_BUSY);CHECK(m.io_calls==calls);
    setup(&m,&t,false);t.required_capabilities=P4000_CAP_IACK|P4000_CAP_TAS;
    CHECK(p4000_probe_and_arm(&t)==P4000_ERR_ABI && !m.armed);
    m.caps|=P4000_CAP_IACK;CHECK(p4000_probe_and_arm(&t)==P4000_ERR_ABI && !m.armed);
    m.caps|=P4000_CAP_TAS;CHECK(p4000_probe_and_arm(&t)==0 && m.armed);
    printf("TAS_TRANSPORT_TRAP_PASS checks=%u register_allocations=%u old_bytes=256\n",checks,combinations);
}
