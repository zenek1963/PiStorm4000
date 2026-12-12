/* SPDX-License-Identifier: MIT */
#ifndef P4000_GPIO_RESET_H
#define P4000_GPIO_RESET_H
#include "p4000_gpio_backend.h"
/* V198 board-top contract: GPIO5 request active HIGH, GPIO4 /RESET sense.
 * GPIO5 is not available for old PiStorm debug serial in this target.
 * Caller must own the complete transport and GPIO bus exclusively.
 * Common FPGA/frontend stays alive across own CPU reset. No queue is flushed.
 */
int p4000_gpio_reset_setup(struct p4000_gpio *gpio);
int p4000_gpio_reset_cpu(struct p4000_gpio *gpio,
                         struct p4000_transport *transport);
#endif
