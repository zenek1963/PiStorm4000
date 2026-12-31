/* SPDX-License-Identifier: MIT */
#ifndef P4000_GPIO_BCM2837_H
#define P4000_GPIO_BCM2837_H
#include "p4000_gpio_backend.h"
/* gpio_base is an already mapped Device memory region. Emu68 maps the Pi3
 * GPIO controller at virtual0xf2200000; Linux users must pass an mmap pointer.
 * This module does not program MMU, GPCLK, firmware, or FPGA bitstreams.
 * EL1+ and exclusive single-core bus ownership are required. */
struct p4000_bcm2837 { volatile uint32_t *gpio_base; };
int p4000_bcm2837_io(struct p4000_bcm2837 *platform,
                     volatile uint32_t *mapped_gpio,
                     struct p4000_gpio_io *io);
uint64_t p4000_bcm2837_critical_enter(void);
void p4000_bcm2837_critical_leave(uint64_t saved_daif);
#endif
