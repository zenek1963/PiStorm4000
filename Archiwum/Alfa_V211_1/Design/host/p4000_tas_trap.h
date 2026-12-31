/* SPDX-License-Identifier: MIT */
#ifndef P4000_TAS_TRAP_H
#define P4000_TAS_TRAP_H
#include "p4000_emu68_context.h"
#include "p4000_transport.h"
struct p4000_tas_trap { unsigned address_reg,old_reg,new_reg,status_reg; };
/* Pinned mmu_init clears L1 entries, maps local RAM/ROM explicitly, and leaves
 * physical Amiga ranges unmapped: only current-EL translation faults L1..3. */
bool p4000_tas_syndrome(uint64_t esr);
/* Numeric little-endian ARM instruction words, saved register values. Exact
 * pinned Emu68 TAS pattern only. A successful decode itself performs no I/O. */
int p4000_tas_decode(const uint32_t words[5],const uint64_t regs[32],
    uint64_t far,uint64_t elr,uint64_t spsr,bool write,unsigned original_kind,
    struct p4000_tas_trap *out);
/* Apply only after one successful, ACKed dedicated FPGA TAS. Resume at CMP;
 * ORR/STXR are skipped and status=0 prevents any native exclusive retry. */
void p4000_tas_complete(const struct p4000_tas_trap *plan,uint8_t old_byte,
                         uint64_t regs[32]);
#endif
