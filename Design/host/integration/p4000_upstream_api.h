/* SPDX-License-Identifier: MIT */
#ifndef P4000_UPSTREAM_API_H
#define P4000_UPSTREAM_API_H
#include <stdint.h>
#include "p4000_emu68_context.h"
#include "p4000_fpga_boot.h"
extern struct p4000_boot_image p4000_cold_image;
#include "p4000_a4000_profile.h"
void p4000_fault_enter(uint64_t saved_spsr,uint64_t fault_pc);
int p4000_try_tas_fault(uint64_t *regs,uint64_t elr,uint64_t spsr,uint64_t esr,uint64_t far);
int p4000_tas_physical_address(uint32_t address);
void p4000_fault_leave(void);
int p4000_cache_context_enter(int instruction_cache);
void p4000_cache_context_leave(int previous);
void p4000_guest_start(void);
struct M68KState;
struct MemoryBlock;
void p4000_map_cpu_ram(struct MemoryBlock *block);
uint64_t p4000_take_mmu_pool(struct MemoryBlock *block);
void p4000_require_cpu_ram(void);
struct ExpansionBoard;
void p4000_require_virtual_map(const struct ExpansionBoard *board,uint32_t bytes);
void p4000_config_reset(void);
extern volatile uint32_t p4000_reset_pending;
void p4000_request_reset(void);
void p4000_finish_reset(void);
void p4000_flush_jit_after_reset(void);
void p4000_release_fdt_after_reset(void);
void p4000_dispatch_pending(struct M68KState *ctx);
_Noreturn void p4000_reset_unqualified(void);
_Noreturn void p4000_unsupported(const char *reason);
#endif
