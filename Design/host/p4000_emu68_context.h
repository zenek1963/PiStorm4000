/* SPDX-License-Identifier: MIT */
#ifndef P4000_EMU68_CONTEXT_H
#define P4000_EMU68_CONTEXT_H
#include <stdint.h>
enum {
    P4000_JIT_UNKNOWN=0, P4000_JIT_ORDINARY=1,
    P4000_JIT_ATOMIC=2, P4000_JIT_MOVES=3, P4000_JIT_TAS=4
};
/* Emu68 TPIDR_EL0 swaps architectural CCR C/V; M68KState.SR is canonical. */
static inline uint16_t p4000_canonical_sr(uint16_t internal)
{ return (uint16_t)((internal&~3u)|((internal&1u)<<1)|((internal&2u)>>1)); }
/* GPIO samples bracketed by a self-reset transition are not external reset. */
static inline int p4000_external_sample_valid(uint32_t before,uint32_t after)
{ return before==after && !(before&1u); }
/* Exact pinned startup maps 32x2MiB executable JIT at this alias and runs EL1h.
 * A kernel C fault must not inherit a stale original-opcode tag. */
static inline int p4000_guest_jit_fault(uint64_t elr,uint64_t saved_spsr)
{ return (saved_spsr&31u)==5u && elr>=UINT64_C(0xfffffff000000000) &&
         elr<UINT64_C(0xfffffff004000000) && !(elr&3u); }
/* Masks checked against the pinned Emu68 EMIT_CAS/CAS2/TAS/MOVES tables.
 * The original 68k opcode is tagged by the translator before its ARM code;
 * classification is never inferred solely from an ARM load/store opcode. */
static inline unsigned p4000_classify_m68k(uint16_t op)
{
    unsigned group=op&0xffc0u;
    if(group==0x4ac0) return P4000_JIT_TAS;
    if(group==0x0ac0 || group==0x0cc0 || group==0x0ec0)
        return P4000_JIT_ATOMIC;
    if((op&0xff00u)==0x0e00u) return P4000_JIT_MOVES;
    return P4000_JIT_ORDINARY;
}
#endif
