"""Compose a PiStorm4000 V200 initramfs from a board-matched Efinity SPI result."""
from pathlib import Path
import struct
from zlib import crc32

MAGIC = b"P4T8V200"
MAX_FPGA = 5255968 // 8
ROM_SIZES = (0, 262144, 524288, 1048576, 2097152)
PROJECT = "p4000_v198"

def encode(fpga, rom=b""):
    if not 0 < len(fpga) <= MAX_FPGA or len(rom) not in ROM_SIZES:
        raise ValueError("Unsupported T8Q144 image or Kickstart length")
    return struct.pack(">8s4I", MAGIC, len(fpga), len(rom), crc32(fpga), crc32(rom)) + fpga + rom

def decode(bundle):
    if len(bundle) < 24:
        raise ValueError("Truncated configuration bundle")
    magic, nf, nr, cf, cr = struct.unpack_from(">8s4I", bundle)
    if magic!=MAGIC or not 0<nf<=MAX_FPGA or nr not in ROM_SIZES or len(bundle)!=24+nf+nr:
        raise ValueError("Incompatible configuration bundle")
    fpga, rom = bundle[24:24+nf], bundle[24+nf:]
    if crc32(fpga)!=cf or crc32(rom)!=cr:
        raise ValueError("Configuration bundle integrity check failed")
    return fpga, rom

def read_implementation(run_dir, design):
    # Load the verifier from this exact Design tree. Sharing a global module
    # import can accidentally reuse another project's build_vendor module.
    import importlib.util
    path = design / "tools/v198/firmware/build_vendor.py"
    spec = importlib.util.spec_from_file_location("p4000_selected_build_vendor", path)
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    checked = verifier.verify_fpga_result(design, run_dir)
    return Path(checked["raw_spi_binary"]).read_bytes()
