/* SPDX-License-Identifier: MIT */
#ifndef P4000_GPIO_BACKEND_H
#define P4000_GPIO_BACKEND_H
#include "p4000_transport.h"

/* BCM2837 GPIO registers, numeric little-endian peripheral values. The MMIO
 * callbacks perform byte conversion and ordering. They must not touch pins
 * outside their mask. Counter is monotonic modulo 2^64, at counter_hz. */
struct p4000_gpio_io {
    void *opaque;
    uint32_t (*read32)(void *opaque, unsigned offset);
    void (*write32)(void *opaque, unsigned offset, uint32_t value);
    uint64_t (*counter)(void *opaque);
    void (*barrier)(void *opaque);
    uint32_t counter_hz;
    unsigned max_counter_polls;
};

struct p4000_gpio {
    struct p4000_gpio_io io;
    uint64_t phase_ticks;
    bool initialized, busy, failed;
};

/* Only BCM6/7 (RD/WR), BCM8..23 (data), BCM24..26 (register address)
 * are owned. BCM0..5 and BCM27+ are preserved. The separate reset module
 * owns BCM0..2 (IPL inputs), BCM4 (/RESET sense input), BCM5 (reset request).
 * Every bundled-data phase lasts at least 1 us. The fabric clock must be
 * running and >=4 MHz, and its physical CDC timing still requires STA/test.
 * Init sets inactive strobe latches before changing their pin direction.
 * A failure puts data in input mode and strobes high; no write is retried.
 */
int p4000_gpio_init(struct p4000_gpio *gpio, const struct p4000_gpio_io *io,
                    struct p4000_backend *backend);
void p4000_gpio_release(struct p4000_gpio *gpio);

#endif
