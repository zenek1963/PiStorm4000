// Pistorm4000 V143, experimental primary bus arbiter integration shell.
// NO PIN LOCK, NO JEDEC IMAGE, NO FIT OR TIMING SIGN-OFF. Do not program.
`default_nettype none
module p4000_cpld_bridge_candidate #(
    parameter ENABLE_BRIDGE = 1'b0  // production build deliberately inhibited
) (
    input wire cpu_clk_3v3,
    input wire safety_reset_n, // supervisor + configuration-loss hardware interlock
    input wire commissioning_arm,
    input wire fpga_ready_async, input wire fpga_quiescent_async,
    input wire kel_br_n, input wire kel_bgack_n,
    input wire kel_as_n, input wire kel_ds_n,
    input wire kel_dsack0_n, input wire kel_dsack1_n, input wire kel_sterm_n,
    input wire fpga_addr_oe_n, input wire fpga_data_oe_n,
    output wire fpga_hold_req, output wire fpga_new_cycle_permit,
    output wire addr_bank_oe_n, output wire data_bank_oe_n,
    output wire control_output_bank_oe_n,
    output wire kel_bg_assert, output wire fault,
    output wire interface_output_enable,
    output wire [3:0] debug_state
);
    // Independently synchronize each asynchronous level. This does not model
    // metastability, nor replace CDC constraints or analog/timing review.
    (* ASYNC_REG = "TRUE" *) reg [9:0] sync1, sync2;
    wire [9:0] raw = {commissioning_arm, fpga_ready_async,
        fpga_quiescent_async, !kel_br_n, !kel_bgack_n,
        kel_as_n,kel_ds_n,kel_dsack0_n,kel_dsack1_n,kel_sterm_n};
    always @(posedge cpu_clk_3v3 or negedge safety_reset_n) begin
        if (!safety_reset_n) begin sync1 <= 10'b0; sync2 <= 10'b0; end
        else begin sync1 <= raw; sync2 <= sync1; end
    end
    wire enabled = ENABLE_BRIDGE && sync2[9];
    wire all_bus_idle = &sync2[4:0];
    wire drive_raw, hold_raw, permit_raw, grant_raw, fault_raw;
    reg drive_registered, hold_registered, permit_registered, grant_registered, fault_registered;
    // Register every outward control: binary FSM decode must not directly
    // drive bus buffers. Discrete model tests include this one-clock latency.
    always @(posedge cpu_clk_3v3 or negedge safety_reset_n) begin
        if (!safety_reset_n) begin
            drive_registered<=1'b0; hold_registered<=1'b1;
            permit_registered<=1'b0; grant_registered<=1'b0; fault_registered<=1'b0;
        end else begin
            drive_registered<=drive_raw; hold_registered<=hold_raw;
            permit_registered<=permit_raw; grant_registered<=grant_raw; fault_registered<=fault_raw;
        end
    end
    assign fpga_hold_req = !safety_reset_n | hold_registered;
    assign fpga_new_cycle_permit = safety_reset_n & permit_registered;
    assign kel_bg_assert = safety_reset_n & grant_registered;
    assign fault = safety_reset_n & fault_registered;
    p4000_arbiter_sop_candidate arbiter (
        .clk(cpu_clk_3v3), .reset_n(safety_reset_n),
        .enabled(enabled), .ready(sync2[8]), .ack(sync2[7]),
        .br(sync2[6]), .bgack(sync2[5]), .idle(all_bus_idle),
        .hold_req(hold_raw), .new_cycle_permit(permit_raw),
        .drive_permission(drive_raw), .bg_assert(grant_raw),
        .fault(fault_raw), .debug_state(debug_state)
    );
    // Hard reset asynchronously isolates all CPU output banks. The clock,
    // interrupt inputs and reset input MUST remain on different input banks.
    wire live_drive = safety_reset_n && commissioning_arm &&
                      fpga_ready_async && drive_registered;
    assign addr_bank_oe_n = !live_drive | fpga_addr_oe_n;
    assign data_bank_oe_n = !live_drive | fpga_data_oe_n;
    assign control_output_bank_oe_n = !live_drive;
    // Board must use this to disable CPLD-to-FPGA physical output drivers
    // when the protocol is unarmed. Static series resistors are also required.
    assign interface_output_enable = ENABLE_BRIDGE && safety_reset_n && commissioning_arm;
endmodule
`default_nettype wire
