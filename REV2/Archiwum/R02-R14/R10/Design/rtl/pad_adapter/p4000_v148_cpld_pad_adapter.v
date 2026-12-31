// Pistorm4000 V148 -- XC95144XL TQ100 pad-level logical contract, HOLD.
// This is NOT an approved physical implementation or programming image.
// Uses the inherited V147/V143 bridge without editing its state machine.
// Actual external power guards, pin fit, CDC and timing remain separate gates.
`default_nettype none
module p4000_v148_cpld_pad_adapter #(
    parameter ENABLE_BRIDGE = 1'b0
) (
    input wire cpu_clk_3v3,           // U20.22, GCK1
    input wire hw_power_good,        // U20.99, GSR; external three-rail supervisor
    input wire kel_cpurst_n,         // U20.18; protected motherboard CPU reset
    input wire commissioning_arm,    // U20.39; external default LOW
    input wire fpga_ready_async,     // U20.25 <- U1.138, physical configuration ready
    input wire fpga_quiescent_async, // U20.24 <- U1.136, truthful released-pad ACK
    input wire kel_br_n,             // U20.6, translated 3.3 V input
    input wire kel_bgack_n,          // U20.7, translated 3.3 V input
    input wire kel_as_n,             // U20.40, translated bus monitor
    input wire kel_ds_n,             // U20.41, translated bus monitor
    input wire kel_dsack0_n,          // U20.16, translated 3.3 V input
    input wire kel_dsack1_n,          // U20.12, translated 3.3 V input
    input wire kel_sterm_n,           // U20.11, translated 3.3 V input
    input wire fpga_addr_request_n,   // U20.28 <- U1.90, LOW requests connection
    input wire fpga_data_request_n,   // U20.29 <- U1.92, LOW connects CBTD for READ or WRITE
    input wire fpga_ctrl_request_n,   // U20.30 <- U1.93, LOW requests connection
    output wire fpga_hold_req,       // U20.19 -> U1.135; HIGH inhibits admission
    output wire fpga_new_cycle_permit,// U20.20 -> U1.137; HIGH allows admission
    output wire bg_assert,           // U20.32; HIGH enables dedicated low-only BG driver
    output wire addr_bank_enable,    // U20.33; HIGH requests external guarded enable
    output wire data_bank_enable,    // U20.34; switch connection, NOT FPGA DA output drive
    output wire ctrl_bank_enable,    // U20.35; excludes always-receive and BG paths
    output wire fault,              // U20.36; diagnostic only
    output wire interface_enable    // U20.42; dedicated BG/reset driver permission
);
    wire core_hold, core_permit, core_bg, core_fault;
    wire core_addr_oe_n, core_data_oe_n, core_ctrl_oe_n;
    wire core_interface_enable;
    wire [3:0] debug_state; // internal simulation probe; no auto-assigned package pads
    // GSR-capable physical pad99 carries POWER_GOOD. CPURST is a separate
    // protected input and resets the inherited arbiter through this AND.
    wire bridge_reset_n = hw_power_good && kel_cpurst_n;
    // READY is the physical configured/operational-level contract. A protocol
    // error closes new-cycle admission in the FPGA; it MUST NOT masquerade as
    // loss of READY and asynchronously cut an already admitted bus cycle.
    // Asserting ARM/READY does not bypass the inherited acquire/barrier FSM.
    wire allowed = ENABLE_BRIDGE && bridge_reset_n && commissioning_arm &&
                   fpga_ready_async;

    // DATA_REQUEST_N controls a bidirectional CBTD switch. A read requires
    // DATA_REQUEST_N=0 while the FPGA DA output drivers remain Z. The V147
    // cycle engine's bus_data_oe is an active-HIGH WRITE-drive intent and stays
    // LOW on reads. Therefore DATA_REQUEST_N MUST NOT be wired to !bus_data_oe:
    // that would disconnect the read path. A separate FPGA DA/address-latch
    // pad adapter must sequence data connection, address loading and pad OE.
    // That FPGA adapter plus PLL/peripheral constraints are still HOLD; this
    // CPLD wrapper accepts ideal request levels, not a complete bus frontend.

    p4000_cpld_bridge_candidate #(.ENABLE_BRIDGE(ENABLE_BRIDGE)) bridge (
        .cpu_clk_3v3(cpu_clk_3v3), .safety_reset_n(bridge_reset_n),
        .commissioning_arm(commissioning_arm),
        .fpga_ready_async(fpga_ready_async),
        .fpga_quiescent_async(fpga_quiescent_async),
        .kel_br_n(kel_br_n), .kel_bgack_n(kel_bgack_n),
        .kel_as_n(kel_as_n), .kel_ds_n(kel_ds_n),
        .kel_dsack0_n(kel_dsack0_n), .kel_dsack1_n(kel_dsack1_n),
        .kel_sterm_n(kel_sterm_n),
        .fpga_addr_oe_n(fpga_addr_request_n),
        .fpga_data_oe_n(fpga_data_request_n), // inherited name; switch-connect request
        .fpga_hold_req(core_hold), .fpga_new_cycle_permit(core_permit),
        .addr_bank_oe_n(core_addr_oe_n), .data_bank_oe_n(core_data_oe_n),
        .control_output_bank_oe_n(core_ctrl_oe_n),
        .kel_bg_assert(core_bg), .fault(core_fault),
        .interface_output_enable(core_interface_enable), .debug_state(debug_state)
    );

    assign fpga_hold_req = !allowed || core_hold;
    assign fpga_new_cycle_permit = allowed && core_permit;
    assign addr_bank_enable = allowed && !core_addr_oe_n;
    assign data_bank_enable = allowed && !core_data_oe_n;
    assign ctrl_bank_enable = allowed && !core_ctrl_oe_n && !fpga_ctrl_request_n;
    // Grant is meaningful precisely when CPU banks have been isolated. Never
    // qualify it with CPU OWNED or any of the three output bank enables.
    assign bg_assert = allowed && core_bg;
    assign interface_enable = allowed;
    assign fault = bridge_reset_n && core_fault;
endmodule
`default_nettype wire
