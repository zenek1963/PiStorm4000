/* SPDX-License-Identifier: MIT */
#ifndef P4000_A4000_PROFILE_H
#define P4000_A4000_PROFILE_H
#include "p4000_transport.h"
#define P4000_CPU_RAM_BASE UINT32_C(0x08000000)
#define P4000_CPU_RAM_BYTES UINT32_C(0x08000000)
#define P4000_KERNEL_PHYSICAL_ALIAS UINT64_C(0xffffff9000000000)
struct p4000_ram_plan { uint32_t guest_base,guest_bytes,pool_base,pool_bytes; };
/* A4000 local-slot CPU-only aperture, physical Pi identity for DMA by Pi itself.
 * Host page allocator is clipped ABOVE it; kernel/JIT were reserved before
 * this function. Require >=2MiB remaining page pool and Pi3A+ <=512MiB. */
int p4000_a4000_ram_plan(uint64_t base,uint64_t bytes,struct p4000_ram_plan *out);
/* Allocate one 2MiB page-table pool from the high end, fail before underflow
 * or entry into the CPU-private guest window. Outputs unchanged on error. */
int p4000_a4000_page_pool(uint64_t base,uint64_t bytes,
                           uint64_t *remaining,uint64_t *physical);
#define P4000_VIRTUAL_MAPS 8
struct p4000_virtual_maps {
    unsigned count;
    struct { uint32_t base,bytes,mapped_bytes; } region[P4000_VIRTUAL_MAPS];
};
int p4000_a4000_reserve_virtual(struct p4000_virtual_maps *maps,uint32_t base,
    uint32_t mapped_bytes,const uint8_t *rom,uint32_t rom_bytes);
bool p4000_a4000_virtual_config(uint32_t address,bool is_z3);
bool p4000_a4000_virtual_map(uint32_t base,uint32_t bytes);
bool p4000_a4000_bootargs(const char *arguments);
int p4000_a4000_fdt_ram(unsigned address_cells,unsigned size_cells,
                        uint32_t cells[4],unsigned *count);
enum p4000_config_action { P4000_CONFIG_IGNORE, P4000_CONFIG_MAP, P4000_CONFIG_SHUTUP };
/* Z3 byte48 stages A23:16, byte44 or word44 completes A31:16. */
int p4000_a4000_config_write(uint32_t address,unsigned bytes,uint64_t value,
                             uint16_t *base_word,bool *low_seen);
int p4000_a4000_config_read(const uint8_t *rom,uint32_t rom_bytes,uint32_t address,
                            unsigned bytes,uint64_t *first,uint64_t *second);
#endif
