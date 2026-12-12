#!/usr/bin/env python3
"""Configure the real Efinity DesignAPI from the verified, board-specific manifest."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]


def configure(design, manifest):
    for row in manifest["rows"]:
        if row["ref"] != "U1":
            continue
        # Each physical GPIO is a scalar block. Its fabric signal can be a bus bit.
        # Registration and direction properties then belong to the block itself.
        direction = row["direction"]
        name = row["port"] if direction == "pll_input" else "pad_" + row["pin"]
        if direction == "pll_input":
            design.create_pll_input_clock_gpio(name)
        elif direction == "inout" or row["oe_pin"]:
            design.create_inout_gpio(name)
        elif direction == "input":
            design.create_input_gpio(name)
        elif direction == "output":
            design.create_output_gpio(name)
        else:
            raise ValueError(f"Unsupported direction: {direction}")
        design.assign_pkg_pin(name, row["pin"])
        design.set_property(name, "IO_STANDARD", row["io_standard"])
        if direction in ("input", "inout", "pll_input") or row["oe_pin"]:
            design.set_property(name, "PULL_OPTION", "NONE")
        if direction == "pll_input":
            if row["in_pin"] or row["out_pin"] or row["oe_pin"]:
                raise ValueError("The dedicated external PLL reference must not create a fabric port")
            continue
        if direction in ("input", "inout") or row["oe_pin"]:
            design.set_property(name, "IN_PIN", row["in_pin"])
            design.set_property(name, "IN_REG", "BYPASS")
        if direction in ("output", "inout"):
            design.set_property(name, "OUT_PIN", row["out_pin"])
            design.set_property(name, "OUT_REG", "BYPASS")
            design.set_property(name, "DRIVE_STRENGTH", "1")
        if row["oe_pin"]:
            design.set_property(name, "OE_PIN", row["oe_pin"])
            design.set_property(name, "OE_REG", "BYPASS")
    for row in manifest["unused_fpga_gpio_input_only"]:
        name = "unused_pad_" + row["pin"]
        design.create_unused_gpio(name)
        design.assign_pkg_pin(name, row["pin"])

    pll = manifest["pll"]
    design.create_block("bus_pll", "PLL")
    design.assign_resource("bus_pll", pll["resource"], "PLL")
    properties = {
        "REFCLK_SOURCE": "EXTERNAL", "EXT_CLK": pll["external_reference"],
        "REFCLK_FREQ": str(float(pll["reference_mhz"])), "FEEDBACK_MODE": pll["feedback"],
        "FEEDBACK_CLK": pll["feedback_clock"], "M": pll["M"], "N": pll["N"], "O": pll["O"],
        "CLKOUT0_EN": 1, "CLKOUT1_EN": 1, "CLKOUT2_EN": 0,
        "LOCKED_PIN": pll["locked_pin"], "RSTN_PIN": pll["reset_pin"], "DYNAMIC_CFG_EN": 0,
    }
    for key in ("CLKOUT0_DIV", "CLKOUT0_PIN", "CLKOUT0_PHASE", "CLKOUT1_DIV", "CLKOUT1_PIN", "CLKOUT1_PHASE"):
        properties[key] = pll[key]
    for key, value in properties.items():
        design.set_property("bus_pll", key, str(value), "PLL")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output.resolve()
    manifest = json.loads((ROOT / "evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    home = os.environ.get("EFXPT_HOME")
    if not home:
        sys.exit("BLOCKED: initialize the Efinity environment (EFXPT_HOME is unset).")
    sys.path.insert(0, str(Path(home) / "bin"))
    from api_service.design import DesignAPI
    output.mkdir(parents=True, exist_ok=True)
    design = DesignAPI(True)
    design.create("p4000_v198", "T8Q144", str(output))
    configure(design, manifest)
    if not design.check_design():
        sys.exit("FAIL: Efinity Interface Designer rejected the design.")
    design.generate(enable_bitstream=False)
    design.save()
    if not (output / "p4000_v198.peri.xml").is_file():
        sys.exit("FAIL: Efinity did not save p4000_v198.peri.xml")
    result = {"result": "VENDOR_PERIPHERY_CHECK_PASS", "bitstream_generated": False,
              "source_pcb_sha256": manifest["pcb_sha256"]}
    (output / "periphery_generation_result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
