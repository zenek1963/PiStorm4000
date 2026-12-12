/* SPDX-License-Identifier: MIT */
#include "p4000_fpga_boot.h"

#define PIN(n) (1u << (n))
#define RESET_PAIR (PIN(6) | PIN(7))
#define CLOCK PIN(22)
#define DATA PIN(10)
#define SELECT PIN(23)
#define SS_N PIN(24)
#define STATUS PIN(27)
#define WIDTH_X1 (PIN(14) | PIN(15) | PIN(18))
#define TEST_N PIN(17)
#define CONFIG_OUTPUTS (CLOCK | DATA | SELECT | SS_N | WIDTH_X1 | TEST_N)
#define SET0 0x1cu
#define CLR0 0x28u
#define LEVEL0 0x34u

static uint32_t read_be32(const uint8_t *p)
{
    return (uint32_t)p[0]<<24 | (uint32_t)p[1]<<16 | (uint32_t)p[2]<<8 | p[3];
}

static uint32_t checksum(const uint8_t *p, uint32_t n)
{
    uint32_t crc = ~0u;
    for (uint32_t i=0; i<n; ++i) {
        crc ^= p[i];
        for (unsigned b=0; b<8; ++b)
            crc = (crc>>1) ^ ((0u-(crc&1u)) & 0xedb88320u);
    }
    return ~crc;
}

int p4000_boot_decode(const uint8_t *data, size_t size, struct p4000_boot_image *image)
{
    const uint8_t magic[] = "P4T8V200";
    if (!image) return -1;
    *image = (struct p4000_boot_image){0};
    if (!data || size < P4000_BOOT_HEADER || size > P4000_BOOT_MAX) return -1;
    for (unsigned i=0; i<8; ++i) if (data[i]!=magic[i]) return -1;
    uint32_t fw=read_be32(data+8), rom=read_be32(data+12);
    if (!fw || fw>P4000_FPGA_MAX_BYTES ||
        (rom && rom!=262144 && rom!=524288 && rom!=1048576 && rom!=2097152) ||
        size!=P4000_BOOT_HEADER+fw+rom) return -1;
    const uint8_t *bits=data+P4000_BOOT_HEADER, *kick=bits+fw;
    if (checksum(bits,fw)!=read_be32(data+16) || checksum(kick,rom)!=read_be32(data+20)) return -1;
    *image=(struct p4000_boot_image){bits,kick,fw,rom};
    return 0;
}

static void write_reg(const struct p4000_gpio_io *io,unsigned reg,uint32_t value)
{
    io->write32(io->opaque,reg,value);
    io->barrier(io->opaque);
}

static uint32_t read_reg(const struct p4000_gpio_io *io,unsigned reg)
{
    io->barrier(io->opaque);
    uint32_t value=io->read32(io->opaque,reg);
    io->barrier(io->opaque);
    return value;
}

static void outputs(const struct p4000_gpio_io *io,uint32_t pins,bool enable)
{
    for (unsigned block=0;block<3;++block) {
        uint32_t mask=0,value=0;
        for (unsigned j=0;j<10;++j) {
            if (!(pins & PIN(block*10+j))) continue;
            mask|=7u<<(j*3);
            if (enable) value|=1u<<(j*3);
        }
        if (mask) write_reg(io,block*4,(read_reg(io,block*4)&~mask)|value);
    }
}

static bool wait_us(const struct p4000_gpio_io *io,unsigned us)
{
    uint64_t needed=((uint64_t)io->counter_hz*us+999999u)/1000000u;
    uint64_t start=io->counter(io->opaque);
    for (unsigned i=0;i<io->max_counter_polls;++i)
        if (io->counter(io->opaque)-start>=needed) return true;
    return false;
}

void p4000_fpga_hold_reset(const struct p4000_gpio_io *io)
{
    // Both strobes low discharges C23 through R8. Keep the SPI pins inputs
    // after asserting reset, so a preceding live user design cannot contend.
    write_reg(io,CLR0,RESET_PAIR | PIN(5));
    outputs(io,RESET_PAIR | PIN(5),true);
    outputs(io,CONFIG_OUTPUTS | STATUS,false);
}

static bool clock_bit(const struct p4000_gpio_io *io,bool bit)
{
    /* SPI mode 3: idle HIGH, shift after falling edge, sample on rising. */
    write_reg(io,CLR0,CLOCK);
    write_reg(io,bit?SET0:CLR0,DATA);
    if (!wait_us(io,1)) return false;
    write_reg(io,SET0,CLOCK);
    return wait_us(io,1);
}

int p4000_fpga_configure(const struct p4000_gpio_io *io,const struct p4000_boot_image *image)
{
    if (!io || !io->read32 || !io->write32 || !io->barrier || !io->counter ||
        !io->max_counter_polls || !io->counter_hz) return -1;
    p4000_fpga_hold_reset(io);
    if (!image || !image->bitstream || !image->bitstream_bytes ||
        image->bitstream_bytes>P4000_FPGA_MAX_BYTES) return -1;
    // Ten separate waits keep the stopped-counter bound independent of the
    // longest single wait. 10 ms exceeds the reset RC discharge time.
    for (unsigned i=0;i<10;++i) if (!wait_us(io,1000)) goto failed;
    if (read_reg(io,LEVEL0)&STATUS) goto failed;
    write_reg(io,CLR0,SS_N | DATA);
    write_reg(io,SET0,WIDTH_X1 | SELECT | TEST_N | CLOCK);
    outputs(io,CONFIG_OUTPUTS,true);
    if (!wait_us(io,5)) goto failed;
    write_reg(io,SET0,RESET_PAIR);
    if (!wait_us(io,1000) || (read_reg(io,LEVEL0)&STATUS)) goto failed;
    for (uint32_t i=0;i<image->bitstream_bytes;++i)
        for (unsigned mask=0x80;mask;mask>>=1)
            if (!clock_bit(io,(image->bitstream[i]&mask)!=0)) goto failed;
    // T8 AN006 requires at least 100 trailing CCK periods. Pin 33 drives
    // completion during configuration, then continues high from user logic.
    for (unsigned i=0;i<128;++i) if (!clock_bit(io,false)) goto failed;
    if (!wait_us(io,1000) || !(read_reg(io,LEVEL0)&STATUS)) goto failed;
    outputs(io,CONFIG_OUTPUTS,false);
    return 0;
failed:
    p4000_fpga_hold_reset(io);
    return -1;
}
