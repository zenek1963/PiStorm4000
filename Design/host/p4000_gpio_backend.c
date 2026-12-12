/* SPDX-License-Identifier: MIT */
#include "p4000_gpio_backend.h"

#define RD (1u << 6)
#define WR (1u << 7)
#define DATA (0xffffu << 8)
#define ADDR (7u << 24)
#define SET0 0x1cu
#define CLR0 0x28u
#define LEVEL0 0x34u

static void wr(struct p4000_gpio *g, unsigned reg, uint32_t value)
{
    g->io.write32(g->io.opaque, reg, value);
    g->io.barrier(g->io.opaque);
}

static uint32_t rd(struct p4000_gpio *g, unsigned reg)
{
    uint32_t value;
    g->io.barrier(g->io.opaque);
    value = g->io.read32(g->io.opaque, reg);
    g->io.barrier(g->io.opaque);
    return value;
}

/* Preserve all non-owned GPFSEL bits; do not replace whole words with the
 * old PiStorm fixed masks (those also change serial/clock/status pins). */
static void direction(struct p4000_gpio *g, unsigned first, unsigned last,
                       bool output)
{
    for (unsigned block = first / 10u; block <= last / 10u; ++block) {
        uint32_t mask = 0, value = 0;
        for (unsigned pin = first; pin <= last; ++pin) {
            if (pin / 10u != block) continue;
            unsigned shift = (pin % 10u) * 3u;
            mask |= 7u << shift;
            if (output) value |= 1u << shift;
        }
        wr(g, block * 4u, (rd(g, block * 4u) & ~mask) | value);
    }
}

static bool delay(struct p4000_gpio *g)
{
    const uint64_t start = g->io.counter(g->io.opaque);
    for (unsigned i = 0; i < g->io.max_counter_polls; ++i)
        if (g->io.counter(g->io.opaque) - start >= g->phase_ticks) return true;
    return false;
}

void p4000_gpio_release(struct p4000_gpio *g)
{
    if (!g || !g->io.write32 || !g->io.read32 || !g->io.barrier) return;
    wr(g, SET0, RD | WR);
    direction(g, 8, 23, false);
    g->initialized = false;
}

static int failed(struct p4000_gpio *g)
{
    /* A strobe may already have been recognized. Release is not cancellation. */
    g->failed = true;
    p4000_gpio_release(g);
    g->busy = false;
    return P4000_ERR_IO;
}

static int write_reg(void *opaque, uint8_t reg, uint16_t word)
{
    struct p4000_gpio *g = opaque;
    if (!g || !g->initialized || g->failed || g->busy || reg > 7)
        return P4000_ERR_STATE;
    g->busy = true;
    wr(g, SET0, RD | WR);
    direction(g, 8, 23, false);
    if (!delay(g)) return failed(g); /* Read turnaround / inactive strobes. */
    wr(g, CLR0, ADDR | DATA);
    wr(g, SET0, ((uint32_t)reg << 24) | ((uint32_t)word << 8));
    direction(g, 8, 23, true);
    if (!delay(g)) return failed(g); /* Data/address setup. */
    wr(g, CLR0, WR);
    if (!delay(g)) return failed(g); /* Single active-low write pulse. */
    wr(g, SET0, WR);
    if (!delay(g)) return failed(g); /* Data/address hold. */
    direction(g, 8, 23, false);
    g->busy = false;
    return 0;
}

static int read_reg(void *opaque, uint8_t reg, uint16_t *word)
{
    struct p4000_gpio *g = opaque;
    uint16_t sample;
    if (!g || !word || !g->initialized || g->failed || g->busy || reg > 7)
        return P4000_ERR_STATE;
    g->busy = true;
    wr(g, SET0, RD | WR);
    direction(g, 8, 23, false);
    if (!delay(g)) return failed(g);
    wr(g, CLR0, ADDR);
    wr(g, SET0, (uint32_t)reg << 24);
    if (!delay(g)) return failed(g); /* Combinational address selection. */
    wr(g, CLR0, RD);
    if (!delay(g)) return failed(g); /* FPGA output enable and read settling. */
    sample = (uint16_t)(rd(g, LEVEL0) >> 8);
    wr(g, SET0, RD);
    if (!delay(g)) return failed(g); /* FPGA output release. */
    *word = sample;
    g->busy = false;
    return 0;
}

static void progress(void *opaque)
{
    struct p4000_gpio *g = opaque;
    if (g && g->initialized && !g->failed && !g->busy && !delay(g)) failed(g);
}

int p4000_gpio_init(struct p4000_gpio *g, const struct p4000_gpio_io *io,
                    struct p4000_backend *backend)
{
    if (!g || !io || !backend || !io->read32 || !io->write32 ||
        !io->counter || !io->barrier || !io->counter_hz ||
        !io->max_counter_polls) return P4000_ERR_ARGUMENT;
    *g = (struct p4000_gpio){0};
    g->io = *io;
    g->phase_ticks = ((uint64_t)io->counter_hz + 999999u) / 1000000u;
    wr(g, SET0, RD | WR); /* Never initialize by pulling RD and WR low. */
    direction(g, 8, 23, false);
    direction(g, 6, 7, true);
    wr(g, CLR0, ADDR);
    direction(g, 24, 26, true);
    if (!delay(g)) return failed(g);
    g->initialized = true;
    *backend = (struct p4000_backend){g, write_reg, read_reg, progress};
    return P4000_OK;
}
