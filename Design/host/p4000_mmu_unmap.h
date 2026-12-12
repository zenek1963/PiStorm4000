/* SPDX-License-Identifier: MIT */
#ifndef P4000_MMU_UNMAP_H
#define P4000_MMU_UNMAP_H
#include "p4000_a4000_profile.h"
#define P4000_UNMAP_MAX_PAGES 512
struct p4000_unmap_plan {
    unsigned count;
    bool prepared;
    struct { volatile uint64_t *entry,*parent1,*parent2; uint64_t expected,expected1,expected2; } page[P4000_UNMAP_MAX_PAGES];
};
typedef volatile uint64_t *(*p4000_table_resolver)(void *opaque,uint64_t physical);
/* No writes in prepare. Resolve only page-table pages in Pi host RAM.
 * All users must hold the core0 map-owner critical section throughout both
 * phases; commit rejects a changed descriptor before performing any write. */
int p4000_unmap_prepare(struct p4000_unmap_plan *plan,const struct p4000_virtual_maps *maps,
    volatile uint64_t *root,p4000_table_resolver resolve,void *opaque);
int p4000_unmap_commit(struct p4000_unmap_plan *plan,void (*synchronize)(void *),void *opaque);
#endif
