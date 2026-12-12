/* SPDX-License-Identifier: MIT */
#include "p4000_tas_trap.h"
bool p4000_tas_syndrome(uint64_t esr)
{
    unsigned dfsc=(unsigned)esr&63u;
    return (esr&UINT64_C(0xfe000000))==UINT64_C(0x96000000) &&
           !(esr&0x7c0u) && dfsc>=5 && dfsc<=7;
}
int p4000_tas_decode(const uint32_t w[5],const uint64_t r[32],uint64_t far,
    uint64_t elr,uint64_t spsr,bool write,unsigned original_kind,struct p4000_tas_trap *out)
{
    if(!w || !r || !out) return P4000_ERR_ARGUMENT;
    if(write || original_kind!=P4000_JIT_TAS || !p4000_guest_jit_fault(elr,spsr) ||
       elr>UINT64_C(0xfffffff004000000)-20 || far>UINT32_MAX)
        return P4000_ERR_UNSUPPORTED;
    if((w[0]&0xfffffc00u)!=0x085f7c00u) return P4000_ERR_UNSUPPORTED;
    unsigned a=(w[0]>>5)&31u,old=w[0]&31u,new_reg=w[1]&31u,status=(w[2]>>16)&31u;
    if(a==31 || old==31 || new_reg==31 || status==31 || a==old || a==new_reg ||
       a==status || old==new_reg || old==status || new_reg==status || r[a]!=far)
        return P4000_ERR_UNSUPPORTED;
    if(w[1]!=(0x32190000u|(old<<5)|new_reg) ||
       w[2]!=(0x08007c00u|(status<<16)|(a<<5)|new_reg) ||
       w[3]!=(0x6b0003ffu|(status<<16)) || w[4]!=0x54ffff81u)
        return P4000_ERR_UNSUPPORTED;
    *out=(struct p4000_tas_trap){a,old,new_reg,status};return 0;
}
void p4000_tas_complete(const struct p4000_tas_trap *p,uint8_t old,uint64_t r[32])
{ r[p->old_reg]=old;r[p->new_reg]=old|0x80u;r[p->status_reg]=0; }
