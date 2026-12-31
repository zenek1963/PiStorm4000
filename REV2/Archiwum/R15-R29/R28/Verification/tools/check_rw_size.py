"""Verify R/W and SIZ from FPGA to the KEL contacts."""
from check_switched_outputs import verify_channels


# FPGA net, FPGA port, drive pins, KEL net and switched pins.
CHANNELS = (
    ("P32SRC_RW", "MC_RW_OUT", ("U1.97", "U6.2"), "P32SRC_P93", ("U6.3", "J400.5")),
    ("P32SRC_SIZ0", "MC_SIZE_OUT[0]", ("U1.100", "U6.9"), "P32SRC_P90", ("U6.8", "J400.121")),
    ("P32SRC_SIZ1", "MC_SIZE_OUT[1]", ("U1.101", "U6.10"), "P32SRC_P89", ("U6.11", "J400.129")),
)


if __name__ == "__main__":
    verify_channels(CHANNELS, "U6", __doc__)
