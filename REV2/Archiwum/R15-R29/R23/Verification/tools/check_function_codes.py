"""Verify FC0, FC1 and FC2 from FPGA to the KEL contacts."""
from check_switched_outputs import verify_channels


CHANNELS = (
    ("P32SRC_FC0", "MC_FC_OUT[0]", ("U1.113", "U7.6"), "P32SRC_P105", ("U7.7", "J400.20")),
    ("P32SRC_FC1", "MC_FC_OUT[1]", ("U1.114", "U7.9"), "P32SRC_P104", ("U7.8", "J400.24")),
    ("P32SRC_FC2", "MC_FC_OUT[2]", ("U1.115", "U7.10"), "P32SRC_P103", ("U7.11", "J400.125")),
)


if __name__ == "__main__":
    verify_channels(CHANNELS, "U7", __doc__)
