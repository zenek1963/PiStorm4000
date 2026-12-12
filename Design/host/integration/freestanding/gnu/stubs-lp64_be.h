/* Upstream Emu68 README/CI uses the LP64 glibc feature-stub list for BE.
 * This is a header-only accommodation for the freestanding, -nostdlib target;
 * it does not provide or permit linking little-endian glibc into the image. */
#include <gnu/stubs-lp64.h>
