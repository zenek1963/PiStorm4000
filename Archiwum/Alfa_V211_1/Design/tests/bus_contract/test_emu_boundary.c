/* SPDX-License-Identifier: MIT
 * Contract/adversarial tests of the actual boundary + actual transport C.
 * The underlying register device is an independent test double, not RTL.
 */
#include "p4000_emu_boundary.h"
#include <inttypes.h>
#include <limits.h>
#include <setjmp.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static unsigned assertions, scenarios;
#define CHECK(x) do { ++assertions; if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); exit(1); } } while (0)
#define PASS(name) do { ++scenarios; printf("PASS B%02u %s\n", scenarios, name); } while (0)
#include "register_test_backend.h"

/* Static storage avoids indeterminate automatic values after longjmp. */
static struct mock device;
static struct p4000_transport transport;
static struct p4000_emu_boundary boundary;
static struct p4000_emu_value output;
static struct p4000_emu_fault observed;
static unsigned stops;
static jmp_buf escape;
static bool escape_armed;

static void capture_stop(void *opaque, const struct p4000_emu_fault *fault)
{
    CHECK(opaque == &stops);
    CHECK(escape_armed);
    observed = *fault;
    ++stops;
    longjmp(escape, 1); /* Harness only; production must not resume this access. */
}

#define EXPECT_STOP(call) do { \
    unsigned previous_stops = stops; \
    escape_armed = true; \
    if (setjmp(escape) == 0) { call; CHECK(!"Access returned on error"); } \
    escape_armed = false; \
    CHECK(stops == previous_stops + 1u); \
    CHECK(boundary.stopped && transport.halted); \
} while (0)

static const struct p4000_emu_context user_data = {
    .cycle = P4000_EMU_CYCLE_ORDINARY, .fc = 1,
    .pc_valid = true, .sr_valid = true, .guest_pc = 0x00f81234, .guest_sr = 0x0015
};
/* These are laboratory fixture ranges, NOT a proposed A4000 memory map. */
static const struct p4000_emu_region fixture_regions[] = {
    {0x00001000, 0x00001fff, 0x66, 7},
    {0x00fffff0, 0x0100001f, 0x66, 7},
    {0x12345000, 0x12345fff, 0x66, 7},
    {0xfffffff0, 0xffffffff, 0x66, 7}
};

static struct p4000_emu_config configuration(void)
{
    return (struct p4000_emu_config){
        &transport, fixture_regions,
        sizeof fixture_regions / sizeof fixture_regions[0], 32, capture_stop, &stops
    };
}

static void fresh(void)
{
    struct p4000_emu_config config;
    setup(&device, &transport, true);
    config = configuration();
    CHECK(p4000_emu_init(&boundary, &config) == P4000_OK);
    output = (struct p4000_emu_value){UINT64_C(0xfeedfacecafef00d), UINT64_C(0x0123456789abcdef)};
    observed = (struct p4000_emu_fault){0};
    stops = 0;
}

static void check_output_untouched(void)
{
    CHECK(output.hi == UINT64_C(0xfeedfacecafef00d));
    CHECK(output.lo == UINT64_C(0x0123456789abcdef));
}

static void check_execution(unsigned index, uint32_t address, unsigned size,
                             bool read, unsigned fc, uint32_t data)
{
    CHECK(index < device.exec_count);
    CHECK(device.executions[index].address == address);
    CHECK(device.executions[index].size == size);
    CHECK(device.executions[index].read == (unsigned)read);
    CHECK(device.executions[index].fc == fc);
    CHECK(device.executions[index].wdata == data);
    CHECK(device.writes[4] == 0);
}

static void init_contract(void)
{
    struct p4000_emu_config c;
    struct p4000_emu_region invalid[2];
    volatile unsigned io;
    fresh(); c = configuration(); io = device.io_calls;
    c.fail_stop = NULL;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    CHECK(!boundary.initialized);
    c = configuration(); c.polls = 0;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    c = configuration(); c.regions = NULL;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    c = configuration(); c.region_count = P4000_EMU_MAX_REGIONS + 1u;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    c = configuration(); c.regions = invalid; c.region_count = 1;
    invalid[0] = (struct p4000_emu_region){0x2000, 0x1000, 0x66, 7};
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    invalid[0] = (struct p4000_emu_region){0x1000, 0x2000, 0x67, 7};
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    invalid[0].fc_mask = 0;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    invalid[0].fc_mask = 0x66; invalid[0].permissions = 4;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    invalid[0].permissions = 0xff;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    invalid[0].permissions = 7;
    invalid[1] = (struct p4000_emu_region){0x2000, 0x3000, 0x66, 7};
    c.region_count = 2;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    invalid[1] = (struct p4000_emu_region){0x0000, 0x0fff, 0x66, 7};
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_ARGUMENT);
    c = configuration(); transport.pending[1].present = true;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_STATE);
    transport.pending[1].present = false; transport.armed = false;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_STATE);
    transport.armed = true; transport.halted = true;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_ERR_STATE);
    CHECK(device.io_calls == io);
    PASS("configuration requires fail-stop, armed idle transport, valid disjoint explicit ranges");
}

static void deny_all_and_map(void)
{
    struct p4000_emu_config c;
    struct p4000_emu_region r = {0x1000, 0x1003, 0x66, 7};
    volatile unsigned io;
    fresh(); c = configuration(); c.regions = NULL; c.region_count = 0;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_OK);
    io = device.io_calls;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x1000, 4, &output));
    CHECK(observed.reason == P4000_EMU_FAULT_MAP && !observed.effects_possible);
    CHECK(device.io_calls == io); check_output_untouched();
    fresh(); io = device.io_calls;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0xff000000, 4, &output));
    CHECK(observed.reason == P4000_EMU_FAULT_MAP && device.io_calls == io);
    fresh(); c = configuration(); c.regions = &r; c.region_count = 1;
    CHECK(p4000_emu_init(&boundary, &c) == P4000_OK);
    r.last = 0xffffffff; /* The caller cannot widen the installed copy. */
    io = device.io_calls;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x1004, 4, &output));
    CHECK(observed.reason == P4000_EMU_FAULT_MAP && device.io_calls == io);
    PASS("deny-all defaults, no implicit high-A32 routing, copied whitelist");
}

static void scalar_and_fc(void)
{
    const unsigned fc[4] = {1, 2, 5, 6};
    for (unsigned i = 0; i < 4; ++i) {
        struct p4000_emu_context context = user_data;
        struct p4000_emu_value value;
        fresh(); context.fc = (uint8_t)fc[i];
        device.responses[0] = UINT32_C(0x123456d7);
        value = p4000_emu_read(&boundary, &context, 0x12345003, 1);
        CHECK(value.hi == 0 && value.lo == 0xd7);
        check_execution(0, 0x12345003, 0, true, fc[i], 0);
        device.responses[1] = UINT32_C(0x1234fedc);
        value = p4000_emu_read(&boundary, &context, 0x12345002, 2);
        CHECK(value.hi == 0 && value.lo == 0xfedc);
        check_execution(1, 0x12345002, 1, true, fc[i], 0);
        device.responses[2] = UINT32_C(0x89abcdef);
        value = p4000_emu_read(&boundary, &context, 0x12345000, 4);
        CHECK(value.hi == 0 && value.lo == UINT32_C(0x89abcdef));
        check_execution(2, 0x12345000, 3, true, fc[i], 0);
        p4000_emu_write(&boundary, &context, 0x12345001, 1,
                        (struct p4000_emu_value){0, UINT64_C(0x11223344556677fe)});
        check_execution(3, 0x12345001, 0, false, fc[i], 0xfe);
        p4000_emu_write(&boundary, &context, 0x12345002, 2,
                        (struct p4000_emu_value){0, UINT64_C(0x112233445566fedc)});
        check_execution(4, 0x12345002, 1, false, fc[i], 0xfedc);
        p4000_emu_write(&boundary, &context, 0x12345000, 4,
                        (struct p4000_emu_value){0, UINT32_C(0x89abcdef)});
        check_execution(5, 0x12345000, 3, false, fc[i], UINT32_C(0x89abcdef));
        CHECK(device.acknowledgments == 6 && !boundary.stopped);
    }
    PASS("all ordinary FC1/2/5/6, numeric byte/word/long, exact A31..0, no reg4");
}

static void wide_order_and_carry(void)
{
    struct p4000_emu_value value;
    fresh();
    device.responses[0] = 0x01234567; device.responses[1] = 0x89abcdef;
    value = p4000_emu_read(&boundary, &user_data, 0x00fffffc, 8);
    CHECK(value.hi == 0 && value.lo == UINT64_C(0x0123456789abcdef));
    check_execution(0, 0x00fffffc, 3, true, 1, 0);
    check_execution(1, 0x01000000, 3, true, 1, 0);
    fresh();
    device.responses[0] = 0x01234567; device.responses[1] = 0x89abcdef;
    device.responses[2] = 0xfedcba98; device.responses[3] = 0x76543210;
    p4000_emu_read_into(&boundary, &user_data, 0x12345000, 16, &output);
    CHECK(output.hi == UINT64_C(0x0123456789abcdef));
    CHECK(output.lo == UINT64_C(0xfedcba9876543210));
    CHECK(device.commits == 4 && device.acknowledgments == 4);
    fresh();
    p4000_emu_write(&boundary, &user_data, 0x00fffffc, 8,
                    (struct p4000_emu_value){0, UINT64_C(0x0123456789abcdef)});
    check_execution(0, 0x00fffffc, 3, false, 1, 0x01234567);
    check_execution(1, 0x01000000, 3, false, 1, 0x89abcdef);
    fresh();
    p4000_emu_write(&boundary, &user_data, 0x12345000, 16,
                    (struct p4000_emu_value){UINT64_C(0x0123456789abcdef), UINT64_C(0xfedcba9876543210)});
    check_execution(0, 0x12345000, 3, false, 1, 0x01234567);
    check_execution(1, 0x12345004, 3, false, 1, 0x89abcdef);
    check_execution(2, 0x12345008, 3, false, 1, 0xfedcba98);
    check_execution(3, 0x1234500c, 3, false, 1, 0x76543210);
    PASS("64/128-bit big-endian sequence and explicit EXT carry across 16 MiB");
}

static void high_end_span(void)
{
    struct p4000_emu_value value;
    volatile unsigned io;
    fresh(); device.responses[0] = 0xab;
    value = p4000_emu_read(&boundary, &user_data, UINT32_MAX, 1);
    CHECK(value.lo == 0xab); check_execution(0, UINT32_MAX, 0, true, 1, 0);
    device.responses[1] = 0x12345678;
    value = p4000_emu_read(&boundary, &user_data, 0xfffffffc, 4);
    CHECK(value.lo == 0x12345678); check_execution(1, 0xfffffffc, 3, true, 1, 0);
    fresh(); io = device.io_calls;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0xfffffffc, 8, &output));
    CHECK(device.io_calls == io && observed.reason == P4000_EMU_FAULT_MAP);
    check_output_untouched();
    PASS("last A32 byte/long valid, crossing 4 GiB rejected without wrap or I/O");
}

static void context_rejection(void)
{
    static const uint8_t rejected_fc[] = {0, 3, 4, 7, 8, 255};
    struct p4000_emu_context context;
    volatile unsigned io;
    for (volatile unsigned i = 0; i < sizeof rejected_fc; ++i) {
        fresh(); context = user_data; context.fc = rejected_fc[i]; io = device.io_calls;
        EXPECT_STOP(p4000_emu_read_into(&boundary, &context, 0x1000, 4, &output));
        CHECK(observed.reason == P4000_EMU_FAULT_UNSUPPORTED);
        CHECK(device.io_calls == io && device.commits == 0);
        check_output_untouched();
    }
    for (volatile unsigned i = 0; i < 4; ++i) {
        fresh(); context = user_data;
        context.cycle = i == 0 ? P4000_EMU_CYCLE_UNKNOWN :
                        i == 1 ? P4000_EMU_CYCLE_ATOMIC :
                        i == 2 ? P4000_EMU_CYCLE_IACK : (enum p4000_emu_cycle)99;
        io = device.io_calls;
        EXPECT_STOP(p4000_emu_write(&boundary, &context, 0x1000, 4,
                                    (struct p4000_emu_value){0, 0x12345678}));
        CHECK(device.io_calls == io && device.commits == 0);
        CHECK(observed.reason == (i == 0 ? P4000_EMU_FAULT_CONTEXT : P4000_EMU_FAULT_UNSUPPORTED));
    }
    fresh(); io = device.io_calls;
    EXPECT_STOP(p4000_emu_read_into(&boundary, NULL, 0x1000, 4, &output));
    CHECK(observed.reason == P4000_EMU_FAULT_CONTEXT && device.io_calls == io);
    PASS("unknown context, atomic, IACK, reserved/CPU FC refused before any register I/O");
}

static void permissions_and_widths(void)
{
    const unsigned invalid_sizes[] = {0, 3, 5, 32, UINT_MAX};
    struct p4000_emu_region r[2] = {{0x1000, 0x1007, 0x02, 7}, {0x1008, 0x100f, 0x02, 7}};
    struct p4000_emu_config config;
    volatile unsigned io;
    for (volatile unsigned i = 0; i < sizeof invalid_sizes / sizeof invalid_sizes[0]; ++i) {
        fresh(); io = device.io_calls;
        EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x1000, invalid_sizes[i], &output));
        CHECK(observed.reason == P4000_EMU_FAULT_ARGUMENT && device.io_calls == io);
    }
    for (volatile unsigned mode = 0; mode < 5; ++mode) {
        fresh(); config = configuration(); config.regions = r;
        config.region_count = mode == 4 ? 2 : 1;
        r[0].permissions = mode == 0 ? 2 : mode == 1 ? 1 : mode == 2 ? 3 : 7;
        r[0].fc_mask = mode == 3 ? 0x20 : 0x02;
        CHECK(p4000_emu_init(&boundary, &config) == P4000_OK);
        io = device.io_calls;
        if (mode == 1) {
            EXPECT_STOP(p4000_emu_write(&boundary, &user_data, 0x1000, 4,
                                        (struct p4000_emu_value){0, 0}));
        } else {
            EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data,
                         mode == 4 ? 0x1004 : 0x1000, mode == 2 || mode == 4 ? 8 : 4, &output));
        }
        CHECK(observed.reason == P4000_EMU_FAULT_MAP && device.io_calls == io);
    }
    fresh(); io = device.io_calls;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x1000, 4, NULL));
    CHECK(observed.reason == P4000_EMU_FAULT_ARGUMENT && device.io_calls == io);
    PASS("read/write/FC/multibeat permissions, full-span whitelist, width and output validation");
}

static void misaligned_addresses(void)
{
    fresh(); device.responses[0] = 0x89ab; device.responses[1] = 0x12345678;
    p4000_emu_read_into(&boundary, &user_data, 0x1001, 2, &output);
    CHECK(output.hi == 0 && output.lo == 0x89ab);
    check_execution(0, 0x1001, 1, true, 1, 0);
    p4000_emu_read_into(&boundary, &user_data, 0x1002, 4, &output);
    CHECK(output.hi == 0 && output.lo == 0x12345678);
    check_execution(1, 0x1002, 3, true, 1, 0);
    fresh();
    p4000_emu_write(&boundary, &user_data, 0x00fffffb, 16,
                    (struct p4000_emu_value){UINT64_C(0x0123456789abcdef), UINT64_C(0xfedcba9876543210)});
    check_execution(0, 0x00fffffb, 3, false, 1, 0x01234567);
    check_execution(1, 0x00ffffff, 3, false, 1, 0x89abcdef);
    check_execution(2, 0x01000003, 3, false, 1, 0xfedcba98);
    check_execution(3, 0x01000007, 3, false, 1, 0x76543210);
    PASS("misaligned word/long/128 preserve exact addresses for engine splitting, including A24 carry");
}

static void terminal_errors(void)
{
    for (volatile unsigned result = 2; result <= 4; ++result) {
        volatile unsigned io;
        struct p4000_emu_fault first;
        fresh(); device.fail_completion_at = 1; device.failure_result = result;
        if (result == P4000_RESULT_BERR) {
            EXPECT_STOP(output = p4000_emu_read(&boundary, &user_data, 0x12345000, 4));
        } else {
            EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x12345000, 4, &output));
        }
        CHECK(observed.reason == P4000_EMU_FAULT_TRANSPORT);
        CHECK(observed.transport_error == P4000_ERR_TERMINATION);
        CHECK(observed.terminal.valid && observed.terminal.result == result);
        CHECK(!observed.terminal.data_valid && observed.terminal.sequence == 1);
        CHECK(observed.successful_beats == 0 && observed.effects_possible);
        CHECK(observed.pending_owned && observed.accepted_observed);
        CHECK(observed.context.guest_pc == user_data.guest_pc && observed.context.pc_valid);
        CHECK(device.commits == 1 && device.exec_count == 1 && device.acknowledgments == 0);
        check_output_untouched();
        first = observed; io = device.io_calls;
        EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x12345004, 4, &output));
        CHECK(first.reason == observed.reason && first.transport_error == observed.transport_error);
        CHECK(first.address == observed.address && first.beat_address == observed.beat_address);
        CHECK(first.terminal.result == observed.terminal.result && first.terminal.sequence == observed.terminal.sequence);
        CHECK(device.io_calls == io && device.commits == 1); check_output_untouched();
    }
    PASS("BERR/RESET/ENGINE exact terminal metadata, retained result, mandatory stop, no retry");
}

static void staged_read_errors(void)
{
    fresh(); device.fail_completion_at = 3;
    device.responses[0] = 0x01234567; device.responses[1] = 0x89abcdef;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x12345000, 16, &output));
    CHECK(observed.terminal.result == P4000_RESULT_BERR);
    CHECK(observed.beat_index == 2 && observed.beat_address == 0x12345008);
    CHECK(observed.successful_beats == 2 && observed.successful_bytes == 8);
    CHECK(device.commits == 3 && device.exec_count == 3 && device.acknowledgments == 2);
    check_output_untouched();
    fresh(); device.fail_completion_at = 2; device.failure_result = P4000_RESULT_RESET;
    device.responses[0] = 0x01234567;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x00fffffc, 8, &output));
    CHECK(observed.beat_index == 1 && observed.beat_address == 0x01000000);
    CHECK(observed.successful_beats == 1 && observed.successful_bytes == 4);
    CHECK(device.commits == 2 && device.acknowledgments == 1);
    check_output_untouched();
    PASS("failed 64/128 reads publish no partial scalar or vector output");
}

static void partial_write_error(void)
{
    fresh(); device.fail_completion_at = 3;
    EXPECT_STOP(p4000_emu_write(&boundary, &user_data, 0x12345000, 16,
                  (struct p4000_emu_value){UINT64_C(0x0123456789abcdef), UINT64_C(0xfedcba9876543210)}));
    CHECK(observed.beat_index == 2 && observed.successful_beats == 2 && observed.successful_bytes == 8);
    CHECK(observed.effects_possible && observed.terminal.result == P4000_RESULT_BERR && !observed.read);
    CHECK(device.commits == 3 && device.exec_count == 3 && device.acknowledgments == 2);
    check_execution(0, 0x12345000, 3, false, 1, 0x01234567);
    check_execution(1, 0x12345004, 3, false, 1, 0x89abcdef);
    check_execution(2, 0x12345008, 3, false, 1, 0xfedcba98);
    PASS("partial write keeps successful count and uncertain failing beat; no fourth beat or retry");
}

static void reset_io_timeout_and_late_fatal(void)
{
    fresh(); device.reset_after_data_lo = true;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x1000, 4, &output));
    CHECK(observed.transport_error == P4000_ERR_RESET && !observed.terminal.valid);
    CHECK(observed.effects_possible && observed.pending_owned); check_output_untouched();
    PASS("actual backend register reset during data read cannot publish stale success");

    fresh(); device.fail_commit_io = true;
    EXPECT_STOP(p4000_emu_write(&boundary, &user_data, 0x1000, 4,
                                (struct p4000_emu_value){0, 0x12345678}));
    CHECK(observed.transport_error == P4000_ERR_IO && observed.pending_owned);
    CHECK(observed.effects_possible && !observed.accepted_observed);
    CHECK(device.commits == 1 && observed.successful_beats == 0);
    PASS("lost commit acknowledgement keeps uncertain ownership and never retries write");

    fresh(); device.hold = true;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x1000, 4, &output));
    CHECK(observed.transport_error == P4000_ERR_TIMEOUT && observed.pending_owned);
    CHECK(observed.effects_possible && observed.accepted_observed);
    CHECK(device.commits == 1 && device.exec_count == 0); check_output_untouched();
    PASS("timeout after accepted admission is fail-stop, not cancellation");

    fresh(); device.fault_on_ack_at = 2;
    device.responses[0] = 0x11223344; device.responses[1] = 0x55667788;
    EXPECT_STOP(p4000_emu_read_into(&boundary, &user_data, 0x1000, 16, &output));
    CHECK(observed.transport_error == P4000_ERR_FATAL);
    CHECK(observed.terminal.valid && observed.terminal.result == P4000_RESULT_OK && !observed.terminal.data_valid);
    CHECK(observed.beat_index == 1 && observed.successful_beats == 1 && observed.successful_bytes == 4);
    CHECK(observed.effects_possible && !observed.pending_owned);
    CHECK(device.commits == 2 && device.exec_count == 2 && device.acknowledgments == 2);
    check_output_untouched();
    PASS("late fatal after ACK suppresses full output and count never claims all physical effects");
}

static void illegal_return(void *opaque, const struct p4000_emu_fault *fault)
{
    int fd = *(int *)opaque;
    unsigned char marker = (unsigned char)fault->reason;
    if (write(fd, &marker, 1) != 1) _exit(77);
    /* Deliberately violate the callback contract: adapter MUST trap. */
}

static void returning_callback_traps(void)
{
    int status, pipefd[2];
    unsigned char marker = 0;
    pid_t child;
    struct rlimit no_core = {0, 0};
    CHECK(setrlimit(RLIMIT_CORE, &no_core) == 0);
    CHECK(pipe(pipefd) == 0);
    fflush(NULL);
    child = fork(); CHECK(child >= 0);
    if (child == 0) {
        struct p4000_emu_config config;
        close(pipefd[0]);
        fresh(); config = configuration();
        config.fail_stop = illegal_return; config.fail_opaque = &pipefd[1];
        if (p4000_emu_init(&boundary, &config) != P4000_OK) _exit(78);
        output = p4000_emu_read(&boundary, &user_data, 0x80000000, 4);
        _exit(79); /* A fake read return is a test failure. */
    }
    CHECK(close(pipefd[1]) == 0);
    CHECK(read(pipefd[0], &marker, 1) == 1);
    CHECK(close(pipefd[0]) == 0);
    CHECK(waitpid(child, &status, 0) == child);
    CHECK(marker == P4000_EMU_FAULT_MAP);
    CHECK(WIFSIGNALED(status) && WTERMSIG(status) == SIGILL);
    PASS("returning mandatory callback is trapped (SIGILL), no fake successful read return");
}

int main(int argc, char **argv)
{
    FILE *result;
    CHECK(argc == 2);
    init_contract(); deny_all_and_map(); scalar_and_fc(); wide_order_and_carry();
    high_end_span(); context_rejection(); permissions_and_widths(); misaligned_addresses(); terminal_errors();
    staged_read_errors(); partial_write_error(); reset_io_timeout_and_late_fatal();
    returning_callback_traps();
    printf("PASS boundary scenarios=%u assertions=%u\n", scenarios, assertions);
    result = fopen(argv[1], "w");
    if (!result) { perror("result file"); return 1; }
    fprintf(result, "{\"status\":\"PASS\",\"scenarios\":%u,\"assertions\":%u,"
            "\"backend\":\"adversarial register test double, not RTL\","
            "\"full_emu68_build\":false,\"hardware_test\":false,\"no_return_fallback\":\"SIGILL observed\"}\n",
            scenarios, assertions);
    if (fclose(result) != 0) { perror("close result file"); return 1; }
    return 0;
}
