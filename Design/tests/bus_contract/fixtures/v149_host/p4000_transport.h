/* SPDX-License-Identifier: MIT
 * P4000 ABI v1 DRAFT candidate. No GPIO timing or firmware loader is implied.
 */
#ifndef P4000_TRANSPORT_H
#define P4000_TRANSPORT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum {
    P4000_REG_DATA_LO = 0, P4000_REG_DATA_HI = 1,
    P4000_REG_ADDR_LO = 2, P4000_REG_COMMIT = 3,
    P4000_REG_STATUS = 4, P4000_REG_SLOT = 5,
    P4000_REG_EXT = 6, P4000_REG_META = 7,
    P4000_PAGE_ID = 0, P4000_PAGE_ABI = 1, P4000_PAGE_CAPS = 2,
    P4000_PAGE_GLOBAL = 3, P4000_PAGE_FATAL = 4,
    P4000_PAGE_SLOT = 5, P4000_PAGE_ACCEPTED = 6,
    P4000_PAGE_COMPLETED = 7, P4000_PAGE_QUEUE = 8,
    P4000_ID = 0x5034, P4000_ABI_DRAFT1 = 0x0001,
    P4000_CAPS_DRAFT1 = 0x007f,
    P4000_CMD_ARM = 0xa101, P4000_CMD_DISARM = 0xa100,
    P4000_CMD_ACK_RESULT = 0xa102,
    P4000_GLOBAL_ARMED = 1u << 0, P4000_GLOBAL_FATAL = 1u << 1,
    P4000_GLOBAL_ENGINE_ACTIVE = 1u << 2,
    P4000_GLOBAL_QUIESCENT = 1u << 3,
    P4000_GLOBAL_START_ALLOWED = 1u << 4,
    P4000_GLOBAL_ENGINE_READY = 1u << 5,
    P4000_GLOBAL_COMMISSIONING = 1u << 14,
    P4000_SLOT_BUSY = 1u << 0, P4000_SLOT_DONE = 1u << 1
};

enum p4000_size {
    P4000_SIZE_BYTE = 0, P4000_SIZE_WORD = 1, P4000_SIZE_LONG = 3
};

enum p4000_result {
    P4000_RESULT_NONE = 0, P4000_RESULT_OK = 1,
    P4000_RESULT_BERR = 2, P4000_RESULT_RESET = 3,
    P4000_RESULT_ENGINE = 4
};

enum p4000_error {
    P4000_OK = 0,
    P4000_ERR_ARGUMENT = -1,
    P4000_ERR_IO = -2,
    P4000_ERR_ABI = -3,
    P4000_ERR_NOT_COMMISSIONED = -4,
    P4000_ERR_STATE = -5,
    P4000_ERR_BUSY = -6,
    P4000_ERR_TIMEOUT = -7,
    P4000_ERR_FATAL = -8,
    P4000_ERR_RESET = -9,
    P4000_ERR_TERMINATION = -10,
    P4000_ERR_COUNTER = -11,
    P4000_ERR_HALTED = -12,
    P4000_ERR_UNSUPPORTED = -13
};

/* Each callback completes ONE serialized register transaction, including its
 * transport handshake. Values are numeric 16-bit words, not byte buffers.
 * The caller owns this bus exclusively; IRQs/other cores may not interleave.
 * Return zero on success. A failed write may already have reached the FPGA.
 * progress() only yields/ticks the backend; it must never retry a register write.
 */
struct p4000_backend {
    void *opaque;
    int (*write_reg)(void *opaque, uint8_t reg, uint16_t word);
    int (*read_reg)(void *opaque, uint8_t reg, uint16_t *word);
    void (*progress)(void *opaque);
};

struct p4000_completion {
    bool valid;
    bool data_valid;
    uint8_t result;
    uint16_t sequence;
    uint32_t data;
};

struct p4000_pending {
    bool present;
    bool accepted;
    bool completion_observed;
    bool read;
    uint8_t size;
    uint16_t previous_sequence;
    uint16_t expected_sequence;
    struct p4000_completion completion;
};

struct p4000_transport {
    struct p4000_backend backend;
    bool initialized;
    bool armed;
    bool halted;
    uint16_t last_fatal;
    struct p4000_pending pending[2];
};

/* init only initializes software; it does NOT reset/flush hardware. A caller
 * must not use a fresh context to retry an indeterminate outstanding transfer.
 */
int p4000_init(struct p4000_transport *ctx, const struct p4000_backend *backend);
int p4000_probe_and_arm(struct p4000_transport *ctx);

/* One explicit slot, one fresh frame. Every write sends both data halves, and
 * every read/write sends EXT even when A31..24 == 0. No reg4 control is sent.
 * acceptance_polls > 0: bounded polling of a new accepted counter, not TXN.
 * A timeout/IO/fatal leaves the outstanding state intact; never auto-retry.
 */
int p4000_submit(struct p4000_transport *ctx, unsigned slot, uint32_t address,
                 uint32_t data, enum p4000_size size, bool read, bool atomic, uint8_t fc,
                 unsigned acceptance_polls);

/* wait does not ACK the result. It can inspect retirement in quarantine.
 * On any failure out->data_valid remains false. A known BERR/RESET/ENGINE is
 * returned as ERR_TERMINATION with out->valid=true and its explicit result.
 */
int p4000_wait(struct p4000_transport *ctx, unsigned slot, unsigned polls,
               struct p4000_completion *out);
int p4000_ack_result(struct p4000_transport *ctx, unsigned slot, unsigned polls);

/* Convenience path: success is submitted, completed OK, ACKed, and the final
 * host context is not halted. A new fatal during ACK returns ERR_FATAL with
 * data_valid=false; valid/result may retain the actual terminal diagnostics.
 * Error results are retained for explicit inspection/ACK and no write is retried.
 */
int p4000_transfer(struct p4000_transport *ctx, unsigned slot, uint32_t address,
                   uint32_t data, enum p4000_size size, bool read, bool atomic, uint8_t fc,
                   unsigned polls, struct p4000_completion *out);

/* Big-endian memory order is represented explicitly as longword[0] at address.
 * These helpers serialize beats and recompute EXT after every +4. They are not
 * atomic 64/128-bit bus operations. completed counts only fully successful
 * helper beats. On error an additional beat may already have physically
 * completed; this count never authorizes retry of the remaining range.
 */
int p4000_write_longwords(struct p4000_transport *ctx, uint32_t address,
                          const uint32_t *words, size_t count, uint8_t fc,
                          unsigned polls, size_t *completed);
int p4000_read_longwords(struct p4000_transport *ctx, uint32_t address,
                         uint32_t *words, size_t count, uint8_t fc,
                         unsigned polls, size_t *completed);

#endif
