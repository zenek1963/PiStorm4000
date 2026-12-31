"""Component references changed in R33, for comparisons with the R32 baseline."""

R32_TO_R33 = {"EXT": "J1", "JGPIO": "J2", "LED_FPGA": "D2", "LED_PI": "D3"}


def r33_board_names(source):
    """Update only footprint references, derived NC names and the J2 board note."""
    for old, new in R32_TO_R33.items():
        source = source.replace(f'(property "Reference" "{old}"', f'(property "Reference" "{new}"')
        source = source.replace(f'unconnected-({old}-', f'unconnected-({new}-')
    return source.replace('(gr_text "JGPIO /', '(gr_text "J2 /')
