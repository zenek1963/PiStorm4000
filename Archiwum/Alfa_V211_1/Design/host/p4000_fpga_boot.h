/* SPDX-License-Identifier: MIT */
#ifndef P4000_FPGA_BOOT_H
#define P4000_FPGA_BOOT_H
#include <stddef.h>
#include "p4000_gpio_backend.h"

#define P4000_FPGA_MAX_BYTES (5255968u / 8u)
#define P4000_BOOT_HEADER 24u
#define P4000_BOOT_MAX (P4000_BOOT_HEADER + P4000_FPGA_MAX_BYTES + 2097152u)
struct p4000_boot_image {
    const uint8_t *bitstream, *rom;
    uint32_t bitstream_bytes, rom_bytes;
};
int p4000_boot_decode(const uint8_t *data, size_t size, struct p4000_boot_image *image);
void p4000_fpga_hold_reset(const struct p4000_gpio_io *io);
int p4000_fpga_configure(const struct p4000_gpio_io *io, const struct p4000_boot_image *image);
#endif
