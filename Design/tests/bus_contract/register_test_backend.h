/* SPDX-License-Identifier: MIT
 * Adversarial register backend derived from the V146 independent test double.
 * This is NOT RTL and asserts neither bus timing nor hardware equivalence.
 * The boundary tests use fixed external response vectors, not values computed
 * from the adapter implementation. No production code is included here.
 */
struct mock_slot {
    uint32_t address, wdata, rdata;
    uint16_t commit, accepted, completed;
    unsigned valid, accept_wait;
    bool accept_pending, busy, done;
    unsigned result, planned_result;
};

struct execution {
    unsigned slot, sequence, size, read, fc;
    uint32_t address, wdata;
};

struct mock {
    struct mock_slot slots[2];
    struct execution executions[64];
    unsigned selected, page, queue[2], qhead, qtail, qcount;
    unsigned active_slot, remaining, accept_delay, complete_delay;
    unsigned fatal_code, writes[8], reads[8], io_calls, commits, exec_count;
    unsigned id, abi, caps, fail_completion_at, fault_on_ack_at;
    unsigned failure_result, acknowledgments;
    uint32_t responses[64];
    bool commission, armed, fatal, hold, ready, active;
    bool fail_commit_io, reset_after_data_lo, reset_after_ack;
    bool fault_after_data_lo;
};

static void reset_hardware(struct mock *m)
{
    unsigned id = m->id, abi = m->abi, caps = m->caps;
    unsigned io_calls = m->io_calls, commits = m->commits;
    unsigned writes[8], reads[8];
    bool commission = m->commission, hold = m->hold, ready = m->ready;
    memcpy(writes, m->writes, sizeof writes);
    memcpy(reads, m->reads, sizeof reads);
    memset(m, 0, sizeof *m);
    m->id = id; m->abi = abi; m->caps = caps;
    m->commission = commission; m->hold = hold; m->ready = ready;
    m->io_calls = io_calls; m->commits = commits;
    m->complete_delay = 2;
    memcpy(m->writes, writes, sizeof writes);
    memcpy(m->reads, reads, sizeof reads);
}

static void enqueue(struct mock *m, unsigned which)
{
    struct mock_slot *s = &m->slots[which];
    CHECK(m->qcount < 2);
    s->accept_pending = false;
    s->busy = true;
    s->accepted = (uint16_t)(s->accepted + 1u);
    m->queue[m->qtail] = which;
    m->qtail ^= 1u;
    ++m->qcount;
}

static void tick(void *opaque)
{
    struct mock *m = opaque;
    for (unsigned i = 0; i < 2; ++i) {
        struct mock_slot *s = &m->slots[i];
        if (s->accept_pending && s->accept_wait && --s->accept_wait == 0)
            enqueue(m, i);
    }
    if (!m->active && m->qcount && m->armed && !m->fatal && !m->hold && m->ready) {
        struct execution *x = &m->executions[m->exec_count++];
        struct mock_slot *s;
        CHECK(m->exec_count <= 64);
        m->active_slot = m->queue[m->qhead];
        m->qhead ^= 1u;
        --m->qcount;
        m->active = true;
        m->remaining = m->complete_delay;
        s = &m->slots[m->active_slot];
        x->slot = m->active_slot;
        x->sequence = s->accepted;
        x->address = s->address;
        x->wdata = (s->commit & 0x400u) ? 0 : s->wdata;
        x->size = (s->commit >> 8) & 3u;
        x->read = (s->commit >> 10) & 1u;
        x->fc = (s->commit >> 11) & 7u;
    }
    if (m->active && m->remaining && --m->remaining == 0) {
        struct mock_slot *s = &m->slots[m->active_slot];
        m->active = false;
        s->busy = false;
        s->done = true;
        s->result = s->planned_result ? s->planned_result : P4000_RESULT_OK;
        s->completed = s->accepted;
        s->rdata = m->responses[m->exec_count - 1u];
        if (s->result != P4000_RESULT_OK) {
            m->fatal = true;
            m->fatal_code = 9;
        }
    }
}

static uint16_t global_word(const struct mock *m)
{
    return (uint16_t)((unsigned)m->armed | ((unsigned)m->fatal << 1) |
        ((unsigned)m->active << 2) | ((unsigned)(m->hold && !m->active) << 3) |
        ((unsigned)!m->hold << 4) | ((unsigned)m->ready << 5) | (m->selected << 6) |
        ((unsigned)m->slots[0].busy << 8) | ((unsigned)m->slots[1].busy << 9) |
        ((unsigned)m->slots[0].done << 10) | ((unsigned)m->slots[1].done << 11) |
        ((unsigned)((m->slots[0].valid & 8u) != 0) << 12) |
        ((unsigned)((m->slots[1].valid & 8u) != 0) << 13) |
        ((unsigned)m->commission << 14));
}

static int mock_read(void *opaque, uint8_t reg, uint16_t *word)
{
    struct mock *m = opaque;
    struct mock_slot *s = &m->slots[m->selected];
    CHECK(reg < 8);
    ++m->reads[reg]; ++m->io_calls;
    *word = 0;
    switch (reg) {
    case 0: *word = (uint16_t)s->rdata; break;
    case 1: *word = (uint16_t)(s->rdata >> 16); break;
    case 2: *word = (uint16_t)s->address; break;
    case 3: *word = s->commit; break;
    case 4: *word = (uint16_t)((unsigned)s->busy << 7 |
                ((unsigned)(s->done && s->result == P4000_RESULT_OK) << 6)); break;
    case 5: *word = (uint16_t)m->selected; break;
    case 6: *word = (uint16_t)(((s->valid & 8u) ? 0x8000u : 0) | (s->address >> 24)); break;
    case 7:
        switch (m->page) {
        case 0: *word = (uint16_t)m->id; break;
        case 1: *word = (uint16_t)m->abi; break;
        case 2: *word = (uint16_t)m->caps; break;
        case 3: *word = global_word(m); break;
        case 4: *word = (uint16_t)m->fatal_code; break;
        case 5: *word = (uint16_t)((s->result << 8) | ((unsigned)s->done << 1) | s->busy); break;
        case 6: *word = s->accepted; break;
        case 7: *word = s->completed; break;
        case 8: *word = (uint16_t)(m->qcount | ((unsigned)m->active << 2)); break;
        default: CHECK(0);
        }
        break;
    default: CHECK(0);
    }
    if (reg == 0 && m->reset_after_data_lo) reset_hardware(m);
    if (reg == 0 && m->fault_after_data_lo) {
        m->fault_after_data_lo = false;
        m->fatal = true; m->fatal_code = 12;
    }
    return 0;
}

static int mock_write(void *opaque, uint8_t reg, uint16_t word)
{
    struct mock *m = opaque;
    struct mock_slot *s = &m->slots[m->selected];
    CHECK(reg < 8);
    ++m->writes[reg]; ++m->io_calls;
    if (reg == 5) {
        CHECK(word <= 1);
        m->selected = word;
        return 0;
    }
    if (reg == 7) {
        if (word <= 8) m->page = word;
        else if (word == P4000_CMD_ARM) {
            CHECK(m->commission && !m->armed && !m->fatal && !m->qcount);
            CHECK(!m->slots[0].busy && !m->slots[1].busy);
            CHECK(!m->slots[0].done && !m->slots[1].done);
            CHECK(!m->slots[0].valid && !m->slots[1].valid);
            m->armed = true;
        } else if (word == P4000_CMD_DISARM) {
            CHECK(!m->active && !m->qcount);
            CHECK(!m->slots[0].busy && !m->slots[1].busy);
            CHECK(!m->slots[0].done && !m->slots[1].done);
            CHECK(!m->slots[0].valid && !m->slots[1].valid);
            m->armed = false;
        } else if (word == P4000_CMD_ACK_RESULT) {
            CHECK(s->done && !s->busy);
            s->done = false; s->result = 0;
            ++m->acknowledgments;
            if (m->reset_after_ack) reset_hardware(m);
            if (m->fault_on_ack_at && m->fault_on_ack_at == m->commits) {
                m->fatal = true; m->fatal_code = 12;
            }
        } else CHECK(0);
        return 0;
    }
    CHECK(reg != 4); /* Any old control write by this host is a test failure. */
    CHECK(m->armed && !m->fatal && !s->busy && !s->done && !s->accept_pending);
    switch (reg) {
    case 0:
        CHECK(!(s->valid & 1u)); s->valid |= 1u;
        s->wdata = (s->wdata & 0xffff0000u) | word; break;
    case 1:
        CHECK(!(s->valid & 2u)); s->valid |= 2u;
        s->wdata = (s->wdata & 0xffffu) | ((uint32_t)word << 16); break;
    case 2:
        CHECK(!(s->valid & 4u)); s->valid |= 4u;
        s->address = (s->address & 0xffff0000u) | word; break;
    case 6:
        CHECK(!(s->valid & 8u)); CHECK((word & 0xff00u) == 0x8000u); s->valid |= 8u;
        s->address = (s->address & 0xffffffu) | ((uint32_t)(word & 0xffu) << 24); break;
    case 3:
        CHECK((word & 0xc000u) != 0xc000u && ((word >> 8) & 3u) != 2u);
        if(word & 0x8000u) {
            CHECK(m->caps & 0x0200u);
            CHECK((word & 0x0700u)==0x0400u);
            CHECK(((word>>11)&7u)==1 || ((word>>11)&7u)==5);
        }
        if(word & 0x4000u) {
            CHECK(m->caps & 0x0100u);
            CHECK((word & 0x3f00u) == 0x3c00u);
            CHECK((s->address & 0xff00fff1u) == 0xff00fff1u && (word & 255u) == 255u);
            CHECK(((s->address >> 1) & 7u) != 0);
        }
        CHECK(s->valid == ((word & 0x400u) ? 12u : 15u));
        s->commit = word; s->valid = 0;
        s->address = (s->address & 0xff00ffffu) | ((uint32_t)(word & 0xffu) << 16);
        if (word & 0x400u) s->wdata = 0;
        ++m->commits;
        if (m->fail_completion_at == m->commits) s->planned_result = m->failure_result;
        s->accept_wait = m->accept_delay;
        if (m->accept_delay) s->accept_pending = true;
        else enqueue(m, m->selected);
        if (m->fail_commit_io) { m->fail_commit_io = false; return -1; }
        break;
    default: CHECK(0);
    }
    return 0;
}

static void setup(struct mock *m, struct p4000_transport *c, bool arm)
{
    struct p4000_backend backend = {m, mock_write, mock_read, tick};
    memset(m, 0, sizeof *m);
    m->commission = true; m->ready = true;
    m->id = P4000_ID; m->abi = P4000_ABI_DRAFT1; m->caps = P4000_CAPS_DRAFT1;
    m->complete_delay = 2;
    m->failure_result = P4000_RESULT_BERR;
    CHECK(p4000_init(c, &backend) == P4000_OK);
    if (arm) CHECK(p4000_probe_and_arm(c) == P4000_OK);
}

