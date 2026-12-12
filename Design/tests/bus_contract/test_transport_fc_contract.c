/* SPDX-License-Identifier: MIT
 * V150 private candidate: rejecting unsupported CPU-space/reserved FCs must
 * not consume a hardware operation or destroy an unrelated pending request.
 * Production C is linked separately. This is a register test double, not RTL,
 * GPIO timing, an Emu68 kernel, or a test of physical interrupt acceptance.
 */
#include "p4000_transport.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned assertions, scenarios;
#define CHECK(x) do { ++assertions; if (!(x)) { \
    fprintf(stderr, "FC_FAIL|line=%d|%s\n", __LINE__, #x); exit(1); } } while (0)
#define PASS(name) do { ++scenarios; printf("FC_SCENARIO_PASS|%s\n", name); } while (0)
#include "register_test_backend.h"

static void reject_without_effect(struct mock *m, struct p4000_transport *c,
                                  unsigned slot, unsigned fc, bool atomic,
                                  bool read, enum p4000_size size, int expected)
{
    struct p4000_transport before = *c;
    struct mock hardware_before = *m;
    int result = p4000_submit(c, slot, UINT32_C(0x01fffff8), UINT32_C(0x12345678),
                             size, read, atomic, (uint8_t)fc, 8);
    printf("FC_OBSERVATION|fc=%u|atomic=%u|slot=%u|read=%u|size=%u|result=%d|io_delta=%u|commit_delta=%u|pending=%u\n",
           fc, atomic, slot, read, size, result, m->io_calls-hardware_before.io_calls,
           m->commits-hardware_before.commits, c->pending[slot].present);
    CHECK(result == expected);
    CHECK(m->io_calls == hardware_before.io_calls);
    CHECK(m->commits == hardware_before.commits);
    CHECK(memcmp(&hardware_before, m, sizeof *m) == 0);
    CHECK(memcmp(&before, c, sizeof *c) == 0);
}

int main(void)
{
    struct mock m;
    struct p4000_transport c;
    struct p4000_completion out;
    const unsigned unsupported[] = {7, 0, 3, 4};
    const unsigned ordinary[] = {1, 2, 5, 6};
    const enum p4000_size sizes[] = {P4000_SIZE_BYTE, P4000_SIZE_WORD, P4000_SIZE_LONG};

    /* A real probe/arm precedes each group. The first case is deliberately FC7:
     * the unchanged V149 transport commits it and fails this invariant. */
    setup(&m, &c, true);
    for (unsigned f=0; f<4; ++f)
        for (unsigned slot=0; slot<2; ++slot)
            for (unsigned read=0; read<2; ++read)
                for (unsigned s=0; s<3; ++s)
                    reject_without_effect(&m, &c, slot, unsupported[f], false,
                                          read != 0, sizes[s], P4000_ERR_UNSUPPORTED);
    PASS("reserved_and_CPU_space_all_sizes_both_slots_no_IO");

    /* After a denied IACK the same context must still execute an ordinary
     * read or write, with its exact FC retained in the emitted COMMIT. */
    for (unsigned f=0; f<4; ++f) for (unsigned read=0; read<2; ++read) {
        setup(&m, &c, true);
        reject_without_effect(&m, &c, 0, 7, false, true, P4000_SIZE_BYTE,
                              P4000_ERR_UNSUPPORTED);
        m.responses[0] = UINT32_C(0x76543210);
        CHECK(p4000_transfer(&c, f&1u, UINT32_C(0xabcdef08), UINT32_C(0x10203040),
                            P4000_SIZE_LONG, read != 0, false, (uint8_t)ordinary[f],
                            16, &out) == P4000_OK);
        CHECK(out.valid && out.result == P4000_RESULT_OK);
        CHECK(!read || (out.data_valid && out.data == UINT32_C(0x76543210)));
        CHECK(m.commits == 1 && m.exec_count == 1 && m.acknowledgments == 1);
        CHECK(m.executions[0].fc == ordinary[f]);
        CHECK(m.executions[0].address == UINT32_C(0xabcdef08));
        CHECK(!c.halted && !c.pending[0].present && !c.pending[1].present);
    }
    PASS("all_ordinary_FCs_read_write_still_complete_after_denied_IACK");

    /* A rejected second-slot request cannot steal the first slot or alter its
     * accepted sequence. It must remain possible to drain and ACK that read. */
    setup(&m, &c, true);
    m.hold = true;
    m.responses[0] = UINT32_C(0xfedcba98);
    CHECK(p4000_submit(&c, 0, UINT32_C(0x12345670), 0, P4000_SIZE_LONG,
                      true, false, 5, 8) == P4000_OK);
    CHECK(c.pending[0].present && c.pending[0].accepted && m.commits == 1);
    for (unsigned f=0; f<4; ++f)
        reject_without_effect(&m, &c, 1, unsupported[f], false, true,
                              P4000_SIZE_BYTE, P4000_ERR_UNSUPPORTED);
    m.hold = false;
    CHECK(p4000_wait(&c, 0, 16, &out) == P4000_OK);
    CHECK(out.valid && out.data_valid && out.data == UINT32_C(0xfedcba98));
    CHECK(p4000_ack_result(&c, 0, 8) == P4000_OK);
    CHECK(!c.halted && !c.pending[0].present && !c.pending[1].present);
    CHECK(m.commits == 1 && m.exec_count == 1 && m.acknowledgments == 1);
    PASS("denied_second_slot_IACK_preserves_and_drains_owned_request");

    setup(&m, &c, true);
    for (unsigned f=0; f<4; ++f)
        reject_without_effect(&m, &c, 0, ordinary[f], true, false,
                              P4000_SIZE_LONG, P4000_ERR_UNSUPPORTED);
    reject_without_effect(&m, &c, 0, 8, false, true, P4000_SIZE_BYTE, P4000_ERR_ARGUMENT);
    reject_without_effect(&m, &c, 0, 255, false, true, P4000_SIZE_BYTE, P4000_ERR_ARGUMENT);
    PASS("atomic_refusal_and_out_of_range_argument_semantics_unchanged");
    printf("FC_CONTRACT_PASS|scenarios=%u|assertions=%u\n", scenarios, assertions);
    return 0;
}
