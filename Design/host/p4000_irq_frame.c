/* SPDX-License-Identifier: MIT */
#include "p4000_irq_frame.h"
void p4000_irq_observe(struct p4000_irq_scheduler *s,unsigned ipl)
{
    if(ipl>7) return;
    if(ipl==7 && s->previous_ipl!=7)
        (void)__atomic_add_fetch(&s->nmi_sequence,1,__ATOMIC_RELEASE);
    s->previous_ipl=ipl;
}
bool p4000_irq_nmi_pending(struct p4000_irq_scheduler *s)
{ return __atomic_load_n(&s->nmi_sequence,__ATOMIC_ACQUIRE)!=
         __atomic_load_n(&s->nmi_accepted,__ATOMIC_ACQUIRE); }
struct p4000_irq_selection p4000_irq_select(struct p4000_irq_scheduler *s,
    unsigned physical_ipl,bool arm,bool arm_error,uint16_t sr)
{
    if(physical_ipl>7) return (struct p4000_irq_selection){0,false,0};
    uint32_t sequence=__atomic_load_n(&s->nmi_sequence,__ATOMIC_ACQUIRE);
    bool nmi=sequence!=__atomic_load_n(&s->nmi_accepted,__ATOMIC_ACQUIRE);
    unsigned physical=nmi?7:physical_ipl==7?0:physical_ipl;
    unsigned synthetic=arm_error?7:arm?6:0;
    unsigned level=physical>=synthetic?physical:synthetic;
    if(!level || (level!=7 && level<=((sr>>8)&7)))
        return (struct p4000_irq_selection){0,false,0};
    return (struct p4000_irq_selection){level,physical!=0 && physical>=synthetic,sequence};
}
void p4000_irq_accept(struct p4000_irq_scheduler *s,struct p4000_irq_selection selected)
{
    if(selected.physical && selected.level==7)
        __atomic_store_n(&s->nmi_accepted,selected.nmi_sequence,__ATOMIC_RELEASE);
}
int p4000_irq_plan(uint16_t sr,uint32_t pc,uint32_t a7,uint32_t isp,uint32_t vbr,
                    unsigned level,uint8_t vector,struct p4000_irq_plan *out)
{
    if(!out || level<1 || level>7) return P4000_ERR_ARGUMENT;
    if(sr&0x1000u) return P4000_ERR_UNSUPPORTED;
    uint32_t sp=(sr&0x2000u)?a7:isp;
    uint32_t offset=(uint32_t)vector*4u;
    if((sp&1u) || sp<8 || (vbr&1u) || vbr>UINT32_MAX-offset-3u)
        return P4000_ERR_UNSUPPORTED;
    *out=(struct p4000_irq_plan){sp-8,vbr+offset,pc,sr,
        (uint16_t)((sr&~0xc700u)|0x2000u|(level<<8)),(uint16_t)offset};
    return 0;
}
