/* SPDX-License-Identifier: MIT
 * V147 laboratory boundary; NOT an integrated Emu68 target or exception path.
 */
#ifndef P4000_EMU_BOUNDARY_H
#define P4000_EMU_BOUNDARY_H

#include "p4000_transport.h"

enum {
    P4000_EMU_MAX_REGIONS = 16,
    P4000_EMU_FC_MASK = (1u << 1) | (1u << 2) | (1u << 5) | (1u << 6),
    P4000_EMU_ALLOW_READ = 1u,
    P4000_EMU_ALLOW_WRITE = 2u,
    P4000_EMU_ALLOW_MULTIBEAT = 4u
};

/* Zero-initialized context is deliberately UNKNOWN, not an ordinary cycle.
 * The JIT/fault dispatcher must classify the original 68k operation. Looking
 * only at an ARM load/store or defaulting all operations to DATA is unsafe:
 * TAS/CAS/CAS2 may reach those same instructions. This module cannot infer it.
 */
enum p4000_emu_cycle {
    P4000_EMU_CYCLE_UNKNOWN = 0,
    P4000_EMU_CYCLE_ORDINARY = 1,
    P4000_EMU_CYCLE_ATOMIC = 2,
    P4000_EMU_CYCLE_IACK = 3
};

struct p4000_emu_context {
    enum p4000_emu_cycle cycle;
    uint8_t fc;
    bool pc_valid;
    bool sr_valid;
    uint32_t guest_pc;
    uint16_t guest_sr;
};

/* Inclusive addresses, sorted and disjoint. The complete request must fit
 * inside ONE region with all required permissions. No default A32 routing.
 * MULTIBEAT explicitly permits sequential longword cycles for 64/128 bits;
 * it asserts neither atomicity nor suitability of arbitrary MMIO registers.
 * Configuration is copied during init; later caller mutations do not widen it.
 */
struct p4000_emu_region {
    uint32_t first;
    uint32_t last;
    uint8_t fc_mask;
    uint8_t permissions;
};

/* Numeric values, independent of the host byte order. For 1/2/4/8 bytes, hi
 * is zero and lo contains the unsigned value. For 16 bytes, hi belongs at the
 * lower address and lo at address+8. This matches 68k big-endian byte order.
 */
struct p4000_emu_value {
    uint64_t hi;
    uint64_t lo;
};

enum p4000_emu_reason {
    P4000_EMU_FAULT_ARGUMENT = 1,
    P4000_EMU_FAULT_CONTEXT = 2,
    P4000_EMU_FAULT_UNSUPPORTED = 3,
    P4000_EMU_FAULT_MAP = 4,
    P4000_EMU_FAULT_TRANSPORT = 5,
    P4000_EMU_FAULT_COMPLETION = 6
};

struct p4000_emu_fault {
    enum p4000_emu_reason reason;
    int transport_error;
    struct p4000_emu_context context;
    uint32_t address;
    uint32_t beat_address;
    unsigned bytes;
    unsigned beat_index;
    unsigned successful_beats;
    unsigned successful_bytes;
    bool read;
    /* Even a read may have MMIO effects. A failed/unknown current beat can
     * have executed; successful_beats is NEVER a restart or retry cursor.
     */
    bool effects_possible;
    bool pending_owned;
    bool accepted_observed;
    struct p4000_completion terminal;
};

/* MUST NOT RETURN. A halt/monitor handoff is appropriate in this stage.
 * A genuine 68k exception needs a separately qualified runtime dispatcher;
 * this callback is not EMIT_Exception and does not manufacture a frame.
 * A returning callback is followed by a trap, never a synthetic read value.
 */
typedef void (*p4000_emu_fail_stop_fn)(void *opaque,
                                     const struct p4000_emu_fault *fault);

struct p4000_emu_config {
    struct p4000_transport *transport;
    const struct p4000_emu_region *regions;
    size_t region_count;
    unsigned polls;
    p4000_emu_fail_stop_fn fail_stop;
    void *fail_opaque;
};

struct p4000_emu_boundary {
    struct p4000_transport *transport;
    struct p4000_emu_region regions[P4000_EMU_MAX_REGIONS];
    size_t region_count;
    unsigned polls;
    p4000_emu_fail_stop_fn fail_stop;
    void *fail_opaque;
    bool initialized;
    bool stopped;
    struct p4000_emu_fault first_fault;
};

/* No register I/O. Transport must already have passed probe_and_arm and have
 * no outstanding slots. Empty regions is valid and denies every address.
 * Returns P4000_OK, ERR_ARGUMENT, or ERR_STATE; invalid init clears boundary.
 * Init is NOT recovery: replacing this context cannot cancel uncertain I/O.
 */
int p4000_emu_init(struct p4000_emu_boundary *boundary,
                   const struct p4000_emu_config *config);

/* Either success or the mandatory non-returning fail_stop. Serialized,
 * exclusive transport ownership is required (no IRQ/core interleaving).
 * Every access requires explicit FC and original-operation classification.
 * Supported ordinary widths: 1, 2, 4, 8, 16. Alignment is not changed or
 * inferred: the physical engine must split misaligned byte/word/long cycles.
 * Wider widths are ordinary longword sequences, not burst cycles, and can
 * also start unaligned. Unsupported/unauthorized requests
 * fail before register I/O. All read output stays unchanged on any failure.
 */
void p4000_emu_read_into(struct p4000_emu_boundary *boundary,
                         const struct p4000_emu_context *context,
                         uint32_t address, unsigned bytes,
                         struct p4000_emu_value *out);
struct p4000_emu_value p4000_emu_read(struct p4000_emu_boundary *boundary,
                                     const struct p4000_emu_context *context,
                                     uint32_t address, unsigned bytes);
void p4000_emu_write(struct p4000_emu_boundary *boundary,
                     const struct p4000_emu_context *context,
                     uint32_t address, unsigned bytes,
                     struct p4000_emu_value value);

#endif
