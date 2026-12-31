"""Check the released J2 footprint, its Pi 3A+ mating direction and the spacer choice."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import pcbnew as k

MPN = "PM254-2-20-S-8.5"
PI_PINS = (
    "3V3 5V BCM2 5V BCM3 GND BCM4 BCM14 GND BCM15 BCM17 BCM18 BCM27 GND "
    "BCM22 BCM23 3V3 BCM24 BCM10 GND BCM9 BCM25 BCM11 BCM8 GND BCM7 BCM0 "
    "BCM1 BCM5 GND BCM6 BCM12 BCM13 GND BCM19 BCM16 BCM26 BCM20 GND BCM21"
).split()


def xy(item):
    return tuple(value / 1e6 for value in item.GetPosition())


def expected_net(number, signal):
    if number == 1:
        return "unconnected-(J2-PIN1-Pad1)"
    if signal.startswith("BCM"):
        return "P32SRC_GPIO" + signal.removeprefix("BCM")
    return {"3V3": "P32SRC_VCC_3.3", "5V": "P32SRC_+5", "GND": "P32SRC_GND"}[signal]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    board = k.LoadBoard(str(args.board.resolve()))
    socket = board.FindFootprintByReference("J2")
    holes = sorted(xy(board.FindFootprintByReference(f"HPI{i}")) for i in range(1, 5))
    left, top = holes[0]
    assert holes == [(left, top), (left, top + 49), (left + 58, top), (left + 58, top + 49)]
    assert socket.GetValue() == MPN and socket.GetLayer() == k.F_Cu
    assert len(list(socket.Pads())) == len(PI_PINS) == 40
    rows = []
    for pin, signal in enumerate(PI_PINS, 1):
        # The component side faces down. Viewed from above, J8 pin 1 is at lower right.
        x = left + 58 - 4.87 - 2.54 * ((pin - 1) // 2)
        direction = 1 if pin % 2 else -1
        contact_y = top + direction * 1.27
        land_y = top + direction * 2.605
        pad = socket.FindPadByNumber(str(pin))
        actual_x, actual_y = xy(pad)
        assert abs(actual_x - x) < .001 and abs(actual_y - land_y) < .001, pin
        assert pad.GetSize() == k.VECTOR2I(k.FromMM(1.27), k.FromMM(3.43)), pin
        assert pad.GetNetname() == expected_net(pin, signal), pin
        assert all(pad.IsOnLayer(layer) for layer in (k.F_Cu, k.F_Mask, k.F_Paste))
        assert pad.GetShape() == k.PAD_SHAPE_RECT
        # The HCTL drawing numbers columns from the left. The Pi pinout numbers them from the right.
        drawing_pin = 2 * (19 - (pin - 1) // 2) + (1 if pin % 2 else 2)
        dx, dy = pad.GetSize().x / 2e6, pad.GetSize().y / 2e6
        land_inner = abs(actual_y - top) - dy
        land_outer = abs(actual_y - top) + dy
        # Recommended 8 mm land pattern: 1.02 mm wide, 2.20 mm between banks.
        assert abs(actual_x - x) + 1.02 / 2 <= dx
        assert land_inner <= 2.20 / 2 and land_outer >= 8.00 / 2
        toe_margin = land_outer - (7.10 + .25) / 2
        assert toe_margin >= .6449
        rows.append((pin, signal, pad.GetNumber(), pad.GetNetname(), round(x, 3),
                     round(contact_y, 3), round(land_y, 3), drawing_pin, round(toe_margin, 3)))

    assert {row[-2] for row in rows} == set(range(1, 41))
    socket_height, pin_height, spacing = 9.10, 8.50, 13.00
    engagement = round(socket_height + pin_height - spacing, 2)
    assert engagement == 4.60
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "J2_40.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("Pi_pin", "Pi_signal", "J2_pad", "actual_net", "x_mm",
                         "J8_contact_y_mm", "SMT_land_y_mm", "HCTL_drawing_contact", "toe_copper_margin_mm"))
        writer.writerows(rows)
    report = {
        "board_sha256": hashlib.sha256(args.board.read_bytes()).hexdigest(),
        "matches": len(rows), "standoff_centres_mm": holes, "socket_MPN": MPN,
        "installed_socket_height_mm": socket_height, "Pi_J8_height_mm": pin_height,
        "spacer_height_mm": spacing, "nominal_engagement_mm": engagement,
        "socket_height_tolerance_mm": 0.25, "engagement_socket_tolerance_only_mm": [4.35, 4.85],
        "minimum_effective_mating_depth_specified_by_HCTL": False, "physical_fit_measured": False,
        "package": "No posts, vertical SMT", "PCB_land_mm": [1.27, 3.43],
        "drawing_land_span_options_mm": [8.00, 9.00], "fully_contained_pattern_span_mm": 8.00,
        "actual_copper_span_mm": 8.64, "terminal_span_max_mm": 7.35,
        "centred_toe_margin_per_side_mm": 0.645,
    }
    (args.output / "J2.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(rows)}/40 J2 pins verified. Nominal insertion {engagement:.2f} mm.")


if __name__ == "__main__":
    main()
