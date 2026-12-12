/* SPDX-License-Identifier: MIT */
#include "p4000_transport.h"

static int write_word(struct p4000_transport *c, uint8_t reg, uint16_t word)
{
    if (c->backend.write_reg(c->backend.opaque, reg, word) != 0) {
        c->halted = true;
        return P4000_ERR_IO;
    }
    return P4000_OK;
}

static int read_word(struct p4000_transport *c, uint8_t reg, uint16_t *word)
{
    if (c->backend.read_reg(c->backend.opaque, reg, word) != 0) {
        c->halted = true;
        return P4000_ERR_IO;
    }
    return P4000_OK;
}

static int page(struct p4000_transport *c, uint16_t which, uint16_t *word)
{
    int error = write_word(c, P4000_REG_META, which);
    if (error != P4000_OK) return error;
    return read_word(c, P4000_REG_META, word);
}

static int select_slot(struct p4000_transport *c, unsigned slot)
{
    return write_word(c, P4000_REG_SLOT, (uint16_t)slot);
}

static void progress(struct p4000_transport *c)
{
    if (c->backend.progress) c->backend.progress(c->backend.opaque);
}

static int global(struct p4000_transport *c, uint16_t *word)
{
    int error = page(c, P4000_PAGE_GLOBAL, word);
    if (error != P4000_OK) return error;
    if (*word & P4000_GLOBAL_FATAL) {
        c->halted = true;
        error = page(c, P4000_PAGE_FATAL, &c->last_fatal);
        if (error != P4000_OK) return error;
    }
    return P4000_OK;
}

static int ensure_running(struct p4000_transport *c)
{
    uint16_t state;
    int error;
    if (c->halted) return P4000_ERR_HALTED;
    error = global(c, &state);
    if (error != P4000_OK) return error;
    if (state & P4000_GLOBAL_FATAL) return P4000_ERR_FATAL;
    if (!(state & P4000_GLOBAL_ARMED)) {
        c->armed = false;
        c->halted = true;
        return P4000_ERR_RESET;
    }
    if (!(state & P4000_GLOBAL_COMMISSIONING)) {
        c->halted = true;
        return P4000_ERR_NOT_COMMISSIONED;
    }
    return P4000_OK;
}

int p4000_init(struct p4000_transport *c, const struct p4000_backend *backend)
{
    if (!c || !backend || !backend->write_reg || !backend->read_reg)
        return P4000_ERR_ARGUMENT;
    *c = (struct p4000_transport){0};
    c->backend = *backend;
    c->initialized = true;
    return P4000_OK;
}

int p4000_probe_and_arm(struct p4000_transport *c)
{
    uint16_t word;
    int error;
    if (!c || !c->initialized) return P4000_ERR_ARGUMENT;
    if (c->halted || c->armed || c->pending[0].present || c->pending[1].present)
        return P4000_ERR_STATE;
    error = page(c, P4000_PAGE_ID, &word);
    if (error != P4000_OK) return error;
    if (word != P4000_ID) return P4000_ERR_ABI;
    error = page(c, P4000_PAGE_ABI, &word);
    if (error != P4000_OK) return error;
    if (word != P4000_ABI_DRAFT1) return P4000_ERR_ABI;
    error = page(c, P4000_PAGE_CAPS, &word);
    if (error != P4000_OK) return error;
    if ((word & P4000_CAPS_DRAFT1)!=P4000_CAPS_DRAFT1 ||
        (word & ~(P4000_CAPS_DRAFT1|P4000_REQUIRED_V200)))
        return P4000_ERR_ABI;
    c->capabilities=word;
    if((word & c->required_capabilities)!=c->required_capabilities)
        return P4000_ERR_ABI;
    error = global(c, &word);
    if (error != P4000_OK) return error;
    if (word & P4000_GLOBAL_FATAL) return P4000_ERR_FATAL;
    if (!(word & P4000_GLOBAL_COMMISSIONING))
        return P4000_ERR_NOT_COMMISSIONED;
    if (word & P4000_GLOBAL_ARMED) return P4000_ERR_STATE;
    if (word & 0x3f00u) return P4000_ERR_BUSY; /* busy, done, EXT of either slot */
    error = write_word(c, P4000_REG_META, P4000_CMD_ARM);
    if (error != P4000_OK) return error;
    error = global(c, &word);
    if (error != P4000_OK) return error;
    if (word & P4000_GLOBAL_FATAL) return P4000_ERR_FATAL;
    if (!(word & P4000_GLOBAL_ARMED) || !(word & P4000_GLOBAL_COMMISSIONING)) {
        c->halted = true;
        return P4000_ERR_STATE;
    }
    c->armed = true;
    return P4000_OK;
}

int p4000_disarm(struct p4000_transport *c)
{
    uint16_t state;
    int error;
    if (!c || !c->initialized) return P4000_ERR_ARGUMENT;
    if (c->halted || !c->armed || c->pending[0].present || c->pending[1].present)
        return P4000_ERR_STATE;
    error = ensure_running(c);
    if (error != P4000_OK) return error;
    error = global(c, &state);
    if (error != P4000_OK) return error;
    if (state & (P4000_GLOBAL_ENGINE_ACTIVE | 0x3f00u)) return P4000_ERR_BUSY;
    error = write_word(c, P4000_REG_META, P4000_CMD_DISARM);
    if (error != P4000_OK) return error;
    error = global(c, &state);
    if (error != P4000_OK) return error;
    if (state & P4000_GLOBAL_FATAL) return P4000_ERR_FATAL;
    if (state & (P4000_GLOBAL_ARMED | P4000_GLOBAL_ENGINE_ACTIVE | 0x3f00u)) {
        c->halted = true;
        return P4000_ERR_STATE;
    }
    c->armed = false;
    return P4000_OK;
}

static int submit_internal(struct p4000_transport *c, unsigned slot, uint32_t address,
                 uint32_t data, enum p4000_size size, bool read, bool atomic, uint8_t fc,
                 unsigned acceptance_polls, bool iack, bool tas)
{
    uint16_t state, accepted, completed, commit;
    struct p4000_pending *p;
    int error;
    if (!c || !c->initialized || slot > 1 || !acceptance_polls || fc > 7 ||
        (size != P4000_SIZE_BYTE && size != P4000_SIZE_WORD && size != P4000_SIZE_LONG))
        return P4000_ERR_ARGUMENT;
    /* Ordinary submit accepts only user/supervisor data/program spaces.
     * CPU space is reachable exclusively via the separately capability-gated
     * IACK entry, which sets its explicit opcode bit and canonical descriptor.
     * All other reserved FCs and atomic requests fail before ANY I/O.
     */
    if (atomic || (!iack && fc != 1 && fc != 2 && fc != 5 && fc != 6))
        return P4000_ERR_UNSUPPORTED;
    if(iack && (!(c->capabilities&P4000_CAP_IACK) || !read || fc!=7 ||
       size!=P4000_SIZE_BYTE || (address&0xfffffff1u)!=0xfffffff1u ||
       ((address>>1)&7u)==0)) return P4000_ERR_UNSUPPORTED;
    if(tas && (iack || !(c->capabilities&P4000_CAP_TAS) || !read ||
       (fc!=1 && fc!=5) || size!=P4000_SIZE_BYTE)) return P4000_ERR_UNSUPPORTED;
    if (!c->armed) return P4000_ERR_STATE;
    if (c->halted) return P4000_ERR_HALTED;
    p = &c->pending[slot];
    if (p->present) return P4000_ERR_BUSY;
    error = ensure_running(c);
    if (error != P4000_OK) return error;
    error = select_slot(c, slot);
    if (error != P4000_OK) return error;
    error = page(c, P4000_PAGE_SLOT, &state);
    if (error != P4000_OK) return error;
    if (state & (P4000_SLOT_BUSY | P4000_SLOT_DONE)) return P4000_ERR_BUSY;
    error = page(c, P4000_PAGE_ACCEPTED, &accepted);
    if (error != P4000_OK) return error;
    error = page(c, P4000_PAGE_COMPLETED, &completed);
    if (error != P4000_OK) return error;
    if (accepted != completed) {
        c->halted = true;
        return P4000_ERR_COUNTER;
    }
    if (!read) {
        error = write_word(c, P4000_REG_DATA_LO, (uint16_t)data);
        if (error != P4000_OK) return error;
        error = write_word(c, P4000_REG_DATA_HI, (uint16_t)(data >> 16));
        if (error != P4000_OK) return error;
    }
    error = write_word(c, P4000_REG_ADDR_LO, (uint16_t)address);
    if (error != P4000_OK) return error;
    error = write_word(c, P4000_REG_EXT, (uint16_t)(0x8000u | (address >> 24)));
    if (error != P4000_OK) return error;
    commit = (uint16_t)(((address >> 16) & 0xffu) | ((unsigned)size << 8) |
                        ((unsigned)read << 10) | ((unsigned)fc << 11) |
                        (iack ? 0x4000u : 0u) | (tas ? 0x8000u : 0u));
    /* Mark indeterminate ownership BEFORE the write: an IO error could mean
     * the write reached the FPGA but its transport acknowledgement was lost.
     */
    *p = (struct p4000_pending){0};
    p->present = true;
    p->read = read;
    p->size = (uint8_t)size;
    p->previous_sequence = accepted;
    p->expected_sequence = (uint16_t)(accepted + 1u);
    error = write_word(c, P4000_REG_COMMIT, commit);
    if (error != P4000_OK) return error;
    for (unsigned i = 0; i < acceptance_polls; ++i) {
        error = ensure_running(c);
        if (error != P4000_OK) return error;
        error = page(c, P4000_PAGE_ACCEPTED, &accepted);
        if (error != P4000_OK) return error;
        if (accepted == p->expected_sequence) {
            /* A reset between GLOBAL and counter reads must not be accepted,
             * including the wrapped expected sequence 0x0000.
             */
            error = ensure_running(c);
            if (error != P4000_OK) return error;
            p->accepted = true;
            return P4000_OK;
        }
        if (accepted != p->previous_sequence) {
            c->halted = true;
            return P4000_ERR_COUNTER;
        }
        progress(c);
    }
    c->halted = true;
    return P4000_ERR_TIMEOUT;
}

int p4000_submit(struct p4000_transport *c, unsigned slot, uint32_t address,
                 uint32_t data, enum p4000_size size, bool read, bool atomic, uint8_t fc,
                 unsigned polls)
{ return submit_internal(c,slot,address,data,size,read,atomic,fc,polls,false,false); }

/* A fast bus error retires the descriptor and raises the FPGA's sticky E_ENGINE
 * before the next timed GPIO read. Capture only our slot's verified retirement.
 * p4000_wait checks both sequence counters, DONE, ARMED and the terminal result
 * twice. It never issues COMMIT or ACK and never publishes data after a fatal.
 */
static int wait_after_submit(struct p4000_transport *c, unsigned slot, unsigned polls,
                             int submit_error, struct p4000_completion *terminal)
{
    if (submit_error != P4000_OK &&
        !(submit_error == P4000_ERR_FATAL && c->last_fatal == P4000_FATAL_ENGINE &&
          c->pending[slot].present))
        return submit_error;
    return p4000_wait(c, slot, polls, terminal);
}

int p4000_iack(struct p4000_transport *c,unsigned level,unsigned polls,uint8_t *vector)
{
    struct p4000_completion terminal={0};
    if(!c || !c->initialized || !vector || !polls || level<1 || level>7)
        return P4000_ERR_ARGUMENT;
    if(!(c->capabilities&P4000_CAP_IACK)) return P4000_ERR_UNSUPPORTED;
    if(c->pending[0].present || c->pending[1].present) return P4000_ERR_BUSY;
    int error=submit_internal(c,0,0xfffffff1u|(level<<1),0,P4000_SIZE_BYTE,
                              true,false,7,polls,true,false);
    error=wait_after_submit(c,0,polls,error,&terminal);
    if(error) return error;
    if(!terminal.valid || !terminal.data_valid || terminal.result!=P4000_RESULT_OK ||
       terminal.data>255u) { c->halted=true;return P4000_ERR_STATE; }
    error=p4000_ack_result(c,0,polls);
    if(!error && c->halted) error=P4000_ERR_FATAL;
    if(!error) *vector=(uint8_t)terminal.data;
    return error;
}

int p4000_tas(struct p4000_transport *c,uint32_t address,uint8_t fc,
               unsigned polls,uint8_t *old_byte)
{
    struct p4000_completion terminal={0};
    if(!c || !c->initialized || !old_byte || !polls) return P4000_ERR_ARGUMENT;
    if(!(c->capabilities&P4000_CAP_TAS) || (fc!=1 && fc!=5)) return P4000_ERR_UNSUPPORTED;
    if(c->pending[0].present || c->pending[1].present) return P4000_ERR_BUSY;
    int error=submit_internal(c,0,address,0,P4000_SIZE_BYTE,true,false,fc,polls,false,true);
    error=wait_after_submit(c,0,polls,error,&terminal);
    if(error) return error;
    if(!terminal.valid || !terminal.data_valid || terminal.result!=P4000_RESULT_OK)
        { c->halted=true;return P4000_ERR_STATE; }
    error=p4000_ack_result(c,0,polls);
    if(!error && c->halted) error=P4000_ERR_FATAL;
    if(!error) *old_byte=(uint8_t)terminal.data;
    return error;
}

int p4000_wait(struct p4000_transport *c, unsigned slot, unsigned polls,
               struct p4000_completion *out)
{
    struct p4000_pending *p;
    uint16_t state, slot_state, accepted, completed, lo = 0, hi = 0;
    int error;
    if (out) *out = (struct p4000_completion){0};
    if (!c || !c->initialized || slot > 1 || !polls || !out)
        return P4000_ERR_ARGUMENT;
    p = &c->pending[slot];
    if (!p->present) return P4000_ERR_STATE;
    error = select_slot(c, slot);
    if (error != P4000_OK) return error;
    for (unsigned i = 0; i < polls; ++i) {
        error = global(c, &state);
        if (error != P4000_OK) return error;
        if (!(state & P4000_GLOBAL_ARMED)) {
            c->armed = false;
            c->halted = true;
            return P4000_ERR_RESET;
        }
        error = page(c, P4000_PAGE_SLOT, &slot_state);
        if (error != P4000_OK) return error;
        error = page(c, P4000_PAGE_ACCEPTED, &accepted);
        if (error != P4000_OK) return error;
        if (accepted != p->expected_sequence && accepted != p->previous_sequence) {
            c->halted = true;
            return P4000_ERR_COUNTER;
        }
        if (accepted == p->expected_sequence) p->accepted = true;
        error = page(c, P4000_PAGE_COMPLETED, &completed);
        if (error != P4000_OK) return error;
        if (completed != p->expected_sequence && completed != p->previous_sequence) {
            c->halted = true;
            return P4000_ERR_COUNTER;
        }
        if (p->accepted && completed == p->expected_sequence &&
            (slot_state & P4000_SLOT_DONE) && !(slot_state & P4000_SLOT_BUSY)) {
            unsigned result = slot_state >> 8;
            if (result < P4000_RESULT_OK || result > P4000_RESULT_ENGINE) {
                c->halted = true;
                return P4000_ERR_STATE;
            }
            /* A terminal result is immutable until ACK, but external reset
             * can invalidate it between any two register reads. Stage data in
             * locals and validate counters/result/ARM again before publishing.
             */
            if (result == P4000_RESULT_OK && p->read &&
                !(state & P4000_GLOBAL_FATAL)) {
                error = read_word(c, P4000_REG_DATA_LO, &lo);
                if (error != P4000_OK) return error;
                error = read_word(c, P4000_REG_DATA_HI, &hi);
                if (error != P4000_OK) return error;
            }
            error = page(c, P4000_PAGE_ACCEPTED, &accepted);
            if (error != P4000_OK) return error;
            error = page(c, P4000_PAGE_COMPLETED, &completed);
            if (error != P4000_OK) return error;
            error = page(c, P4000_PAGE_SLOT, &slot_state);
            if (error != P4000_OK) return error;
            error = global(c, &state); /* final snapshot linearization point */
            if (error != P4000_OK) return error;
            if (!(state & P4000_GLOBAL_ARMED)) {
                c->armed = false;
                c->halted = true;
                return P4000_ERR_RESET;
            }
            if (accepted != p->expected_sequence || completed != p->expected_sequence) {
                c->halted = true;
                return P4000_ERR_COUNTER;
            }
            if (!(slot_state & P4000_SLOT_DONE) || (slot_state & P4000_SLOT_BUSY) ||
                (slot_state >> 8) != result) {
                c->halted = true;
                return P4000_ERR_STATE;
            }
            p->completion = (struct p4000_completion){0};
            p->completion.valid = true;
            p->completion.sequence = completed;
            p->completion.result = (uint8_t)result;
            p->completion_observed = true;
            if (result != P4000_RESULT_OK) {
                c->halted = true;
                *out = p->completion;
                return P4000_ERR_TERMINATION;
            }
            if (state & P4000_GLOBAL_FATAL) {
                *out = p->completion;
                return P4000_ERR_FATAL;
            }
            if (p->read) {
                p->completion.data = (uint32_t)lo | ((uint32_t)hi << 16);
                if (p->size == P4000_SIZE_BYTE) p->completion.data &= 0xffu;
                if (p->size == P4000_SIZE_WORD) p->completion.data &= 0xffffu;
                p->completion.data_valid = true;
            }
            *out = p->completion;
            return P4000_OK;
        }
        if (state & P4000_GLOBAL_FATAL) return P4000_ERR_FATAL;
        progress(c);
    }
    c->halted = true;
    return P4000_ERR_TIMEOUT;
}

int p4000_ack_result(struct p4000_transport *c, unsigned slot, unsigned polls)
{
    struct p4000_pending *p;
    uint16_t state, completed, accepted, global_state;
    int error;
    if (!c || !c->initialized || slot > 1 || !polls) return P4000_ERR_ARGUMENT;
    p = &c->pending[slot];
    if (!p->present || !p->completion_observed) return P4000_ERR_STATE;
    error = select_slot(c, slot);
    if (error != P4000_OK) return error;
    error = page(c, P4000_PAGE_SLOT, &state);
    if (error != P4000_OK) return error;
    error = page(c, P4000_PAGE_COMPLETED, &completed);
    if (error != P4000_OK) return error;
    if ((state & P4000_SLOT_BUSY) || !(state & P4000_SLOT_DONE) ||
        completed != p->expected_sequence || (state >> 8) != p->completion.result) {
        c->halted = true;
        return P4000_ERR_STATE;
    }
    error = write_word(c, P4000_REG_META, P4000_CMD_ACK_RESULT);
    if (error != P4000_OK) return error;
    for (unsigned i = 0; i < polls; ++i) {
        error = page(c, P4000_PAGE_SLOT, &state);
        if (error != P4000_OK) return error;
        if (!(state & (P4000_SLOT_BUSY | P4000_SLOT_DONE))) {
            error = page(c, P4000_PAGE_ACCEPTED, &accepted);
            if (error != P4000_OK) return error;
            error = page(c, P4000_PAGE_COMPLETED, &completed);
            if (error != P4000_OK) return error;
            error = global(c, &global_state);
            if (error != P4000_OK) return error;
            if (!(global_state & P4000_GLOBAL_ARMED)) {
                c->armed = false;
                c->halted = true;
                return P4000_ERR_RESET;
            }
            if (accepted != p->expected_sequence || completed != p->expected_sequence) {
                c->halted = true;
                return P4000_ERR_COUNTER;
            }
            *p = (struct p4000_pending){0};
            return P4000_OK;
        }
        progress(c);
    }
    c->halted = true;
    return P4000_ERR_TIMEOUT;
}

int p4000_transfer(struct p4000_transport *c, unsigned slot, uint32_t address,
                   uint32_t data, enum p4000_size size, bool read, bool atomic, uint8_t fc,
                   unsigned polls, struct p4000_completion *out)
{
    int error;
    if (!out) return P4000_ERR_ARGUMENT;
    *out = (struct p4000_completion){0};
    error = p4000_submit(c, slot, address, data, size, read, atomic, fc, polls);
    error = wait_after_submit(c, slot, polls, error, out);
    if (error != P4000_OK) return error;
    error = p4000_ack_result(c, slot, polls);
    /* ACK may legitimately succeed in quarantine. The convenience transfer
     * must still expose a new global failure observed during that ACK, rather
     * than report a successful end-to-end transfer with a halted context.
     * Keep valid/result as terminal diagnostics; never publish read data.
     */
    if (error == P4000_OK && c->halted) error = P4000_ERR_FATAL;
    if (error != P4000_OK) out->data_valid = false;
    return error;
}

static bool valid_span(uint32_t address, size_t count)
{
    return count && count <= 4 && address <= UINT32_MAX - (uint32_t)((count - 1u) * 4u);
}

int p4000_write_longwords(struct p4000_transport *c, uint32_t address,
                          const uint32_t *words, size_t count, uint8_t fc,
                          unsigned polls, size_t *completed)
{
    struct p4000_completion result;
    int error;
    if (completed) *completed = 0;
    if (!words || !completed || !valid_span(address, count)) return P4000_ERR_ARGUMENT;
    for (size_t i = 0; i < count; ++i) {
        error = p4000_transfer(c, (unsigned)(i & 1u), address + (uint32_t)(4u * i),
                               words[i], P4000_SIZE_LONG, false, false, fc, polls, &result);
        if (error != P4000_OK) return error;
        *completed = i + 1u;
    }
    return P4000_OK;
}

int p4000_read_longwords(struct p4000_transport *c, uint32_t address,
                         uint32_t *words, size_t count, uint8_t fc,
                         unsigned polls, size_t *completed)
{
    struct p4000_completion result;
    int error;
    if (completed) *completed = 0;
    if (!words || !completed || !valid_span(address, count)) return P4000_ERR_ARGUMENT;
    for (size_t i = 0; i < count; ++i) {
        error = p4000_transfer(c, (unsigned)(i & 1u), address + (uint32_t)(4u * i),
                               0, P4000_SIZE_LONG, true, false, fc, polls, &result);
        if (error != P4000_OK) return error;
        if (!result.data_valid) return P4000_ERR_STATE;
        words[i] = result.data;
        *completed = i + 1u;
    }
    return P4000_OK;
}
