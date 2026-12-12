/* SPDX-License-Identifier: MIT */
#include "p4000_gpio_bcm2837.h"
#if !defined(__aarch64__)
#error "This MMIO binding requires AArch64; use p4000_gpio_backend with fake I/O for native tests"
#endif
static uint32_t le32(uint32_t value)
{
#if __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
    return __builtin_bswap32(value);
#else
    return value;
#endif
}
static uint32_t read32(void *opaque, unsigned offset)
{
    struct p4000_bcm2837 *p = opaque;
    return le32(p->gpio_base[offset / 4u]);
}
static void write32(void *opaque, unsigned offset, uint32_t value)
{
    struct p4000_bcm2837 *p = opaque;
    p->gpio_base[offset / 4u] = le32(value);
}
static uint64_t counter(void *opaque)
{
    uint64_t value;
    (void)opaque;
    __asm__ volatile("isb; mrs %0, cntpct_el0" : "=r"(value) :: "memory");
    return value;
}
static void barrier(void *opaque)
{
    (void)opaque;
    __asm__ volatile("dsb sy" ::: "memory");
}
int p4000_bcm2837_io(struct p4000_bcm2837 *p, volatile uint32_t *mapped_gpio,
                     struct p4000_gpio_io *io)
{
    uint64_t frequency;
    if (!p || !mapped_gpio || !io) return P4000_ERR_ARGUMENT;
    __asm__ volatile("mrs %0, cntfrq_el0" : "=r"(frequency));
    p->gpio_base = mapped_gpio;
    *io = (struct p4000_gpio_io){p, read32, write32, counter, barrier,
                                (uint32_t)frequency, 1000000u};
    /* Preserve the MMIO callbacks so a failed clock can still hold CRESET low. */
    return frequency && frequency <= UINT32_MAX ? P4000_OK : P4000_ERR_ARGUMENT;
}
uint64_t p4000_bcm2837_critical_enter(void)
{
    uint64_t saved;
    __asm__ volatile("mrs %0, daif; msr daifset, #15; isb"
                     : "=r"(saved) :: "memory");
    return saved;
}
void p4000_bcm2837_critical_leave(uint64_t saved)
{
    __asm__ volatile("msr daif, %0; isb" :: "r"(saved) : "memory");
}
