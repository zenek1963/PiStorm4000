/* SPDX-License-Identifier: MIT */
#include "p4000_emu_boundary.h"

static _Noreturn void stop(struct p4000_emu_boundary *b,
                           const struct p4000_emu_fault *fault)
{
    if (b && b->initialized && b->fail_stop) {
        if (!b->stopped) {
            b->first_fault = *fault;
            b->stopped = true;
            /* Do not permit another direct transport access to resume an
             * indeterminate or partial operation through this context. */
            b->transport->halted = true;
        }
        b->fail_stop(b->fail_opaque, &b->first_fault);
    }
#if defined(__GNUC__) || defined(__clang__)
    __builtin_trap();
#else
    for (;;) { /* Freestanding fail-stop; no callback may return to Emu68. */ }
#endif
}

int p4000_emu_init(struct p4000_emu_boundary *b,
                   const struct p4000_emu_config *config)
{
    const unsigned permissions = P4000_EMU_ALLOW_READ | P4000_EMU_ALLOW_WRITE |
                                 P4000_EMU_ALLOW_MULTIBEAT;
    if (!b) return P4000_ERR_ARGUMENT;
    *b = (struct p4000_emu_boundary){0};
    if (!config || !config->transport || !config->fail_stop || !config->polls ||
        config->region_count > P4000_EMU_MAX_REGIONS ||
        (config->region_count && !config->regions)) return P4000_ERR_ARGUMENT;
    if (!config->transport->initialized || !config->transport->armed ||
        config->transport->halted || config->transport->pending[0].present ||
        config->transport->pending[1].present) return P4000_ERR_STATE;
    for (size_t i = 0; i < config->region_count; ++i) {
        const struct p4000_emu_region *r = &config->regions[i];
        if (r->last < r->first || !r->fc_mask ||
            (r->fc_mask & ~P4000_EMU_FC_MASK) ||
            !(r->permissions & (P4000_EMU_ALLOW_READ | P4000_EMU_ALLOW_WRITE)) ||
            (r->permissions & ~permissions) ||
            (i && r->first <= config->regions[i - 1u].last))
            return P4000_ERR_ARGUMENT;
    }
    b->transport = config->transport;
    b->region_count = config->region_count;
    for (size_t i = 0; i < config->region_count; ++i) b->regions[i] = config->regions[i];
    b->polls = config->polls;
    b->fail_stop = config->fail_stop;
    b->fail_opaque = config->fail_opaque;
    b->initialized = true;
    return P4000_OK;
}

static struct p4000_emu_fault request_fault(const struct p4000_emu_context *context,
                                            uint32_t address, unsigned bytes,
                                            bool read)
{
    struct p4000_emu_fault fault = {0};
    fault.reason = P4000_EMU_FAULT_ARGUMENT;
    if (context) fault.context = *context;
    fault.address = address;
    fault.beat_address = address;
    fault.bytes = bytes;
    fault.read = read;
    return fault;
}

static void validate(struct p4000_emu_boundary *b,
                      const struct p4000_emu_context *context,
                      struct p4000_emu_fault *fault)
{
    uint32_t last;
    unsigned required;
    if (!b || !b->initialized || b->stopped) stop(b, fault);
    if (!context || context->cycle == P4000_EMU_CYCLE_UNKNOWN) {
        fault->reason = P4000_EMU_FAULT_CONTEXT;
        stop(b, fault);
    }
    if (context->cycle != P4000_EMU_CYCLE_ORDINARY ||
        (context->fc != 1 && context->fc != 2 && context->fc != 5 && context->fc != 6)) {
        fault->reason = P4000_EMU_FAULT_UNSUPPORTED;
        stop(b, fault);
    }
    if (fault->bytes != 1 && fault->bytes != 2 && fault->bytes != 4 &&
        fault->bytes != 8 && fault->bytes != 16) stop(b, fault);
    if (fault->address > UINT32_MAX - (fault->bytes - 1u)) {
        fault->reason = P4000_EMU_FAULT_MAP;
        stop(b, fault);
    }
    last = fault->address + fault->bytes - 1u;
    required = fault->read ? P4000_EMU_ALLOW_READ : P4000_EMU_ALLOW_WRITE;
    if (fault->bytes > 4) required |= P4000_EMU_ALLOW_MULTIBEAT;
    for (size_t i = 0; i < b->region_count; ++i) {
        const struct p4000_emu_region *r = &b->regions[i];
        if (fault->address >= r->first && last <= r->last &&
            (r->fc_mask & (1u << context->fc)) &&
            (r->permissions & required) == required) return;
    }
    fault->reason = P4000_EMU_FAULT_MAP;
    stop(b, fault);
}

static void transfer(struct p4000_emu_boundary *b, struct p4000_emu_fault *fault,
                      uint32_t words[4])
{
    unsigned count = fault->bytes <= 4 ? 1u : fault->bytes / 4u;
    unsigned beat_bytes = fault->bytes <= 4 ? fault->bytes : 4u;
    enum p4000_size size = beat_bytes == 1 ? P4000_SIZE_BYTE :
                          beat_bytes == 2 ? P4000_SIZE_WORD : P4000_SIZE_LONG;
    for (unsigned i = 0; i < count; ++i) {
        unsigned slot = i & 1u;
        struct p4000_completion terminal = {0};
        struct p4000_pending *pending = &b->transport->pending[slot];
        int error;
        fault->beat_index = i;
        fault->beat_address = fault->address + i * 4u;
        error = p4000_transfer(b->transport, slot, fault->beat_address,
                               fault->read ? 0 : words[i], size, fault->read,
                               false, fault->context.fc, b->polls, &terminal);
        if (error != P4000_OK || !terminal.valid ||
            terminal.result != P4000_RESULT_OK || (fault->read && !terminal.data_valid)) {
            fault->reason = error != P4000_OK ? P4000_EMU_FAULT_TRANSPORT :
                                               P4000_EMU_FAULT_COMPLETION;
            fault->transport_error = error != P4000_OK ? error : P4000_ERR_STATE;
            fault->terminal = terminal;
            fault->pending_owned = pending->present;
            fault->accepted_observed = pending->accepted || terminal.valid;
            fault->effects_possible = fault->successful_beats != 0 ||
                                      pending->present || terminal.valid;
            stop(b, fault);
        }
        if (fault->read) words[i] = terminal.data;
        fault->successful_beats = i + 1u;
        fault->successful_bytes += beat_bytes;
    }
}

void p4000_emu_read_into(struct p4000_emu_boundary *b,
                         const struct p4000_emu_context *context,
                         uint32_t address, unsigned bytes,
                         struct p4000_emu_value *out)
{
    uint32_t words[4] = {0};
    struct p4000_emu_value staged = {0};
    struct p4000_emu_fault fault = request_fault(context, address, bytes, true);
    if (!out) stop(b, &fault);
    validate(b, context, &fault);
    transfer(b, &fault, words);
    if (bytes <= 4) staged.lo = words[0];
    else if (bytes == 8) staged.lo = ((uint64_t)words[0] << 32) | words[1];
    else {
        staged.hi = ((uint64_t)words[0] << 32) | words[1];
        staged.lo = ((uint64_t)words[2] << 32) | words[3];
    }
    *out = staged; /* The sole caller-visible publication, after ALL ACKs. */
}

struct p4000_emu_value p4000_emu_read(struct p4000_emu_boundary *b,
                                     const struct p4000_emu_context *context,
                                     uint32_t address, unsigned bytes)
{
    struct p4000_emu_value value;
    p4000_emu_read_into(b, context, address, bytes, &value);
    return value;
}

void p4000_emu_write(struct p4000_emu_boundary *b,
                     const struct p4000_emu_context *context,
                     uint32_t address, unsigned bytes,
                     struct p4000_emu_value value)
{
    uint32_t words[4] = {0};
    struct p4000_emu_fault fault = request_fault(context, address, bytes, false);
    validate(b, context, &fault);
    if (bytes <= 4) words[0] = (uint32_t)value.lo;
    else if (bytes == 8) {
        words[0] = (uint32_t)(value.lo >> 32);
        words[1] = (uint32_t)value.lo;
    } else {
        words[0] = (uint32_t)(value.hi >> 32);
        words[1] = (uint32_t)value.hi;
        words[2] = (uint32_t)(value.lo >> 32);
        words[3] = (uint32_t)value.lo;
    }
    /* Numeric byte/word values occupy the least significant bits, as required
     * by the transport and engine lane-steering contract. */
    if (bytes == 1) words[0] &= 0xffu;
    if (bytes == 2) words[0] &= 0xffffu;
    transfer(b, &fault, words);
}
