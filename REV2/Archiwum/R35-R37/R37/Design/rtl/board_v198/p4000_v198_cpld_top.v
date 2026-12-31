// SPDX-License-Identifier: MIT
// V198 concrete XC95144XL-10TQ100 top. Commissioning arm is real U20.39.
// CPURST disables bus banks/BG, but must NOT break the low-only Q40/Q41/Q42
// RESET driver while the FPGA holds its request. IFACE enables Q41 only;
// BG remains independently inhibited by the CPURST-qualified adapter output.
`default_nettype none
module p4000_v198_cpld_top (
input wire cpu_clk_3v3,
    input wire hw_power_good,
    input wire kel_cpurst_n,
    input wire commissioning_arm,
    input wire fpga_ready_async,
    input wire fpga_quiescent_async,
    input wire kel_br_n,
    input wire kel_bgack_n,
    input wire kel_as_n,
    input wire kel_ds_n,
    input wire kel_dsack0_n,
    input wire kel_dsack1_n,
    input wire kel_sterm_n,
    input wire fpga_addr_request_n,
    input wire fpga_data_request_n,
    input wire fpga_ctrl_request_n,
    output wire fpga_hold_req,
    output wire fpga_new_cycle_permit,
    output wire bg_assert,
    output wire addr_bank_enable,
    output wire data_bank_enable,
    output wire ctrl_bank_enable,
    output wire fault,
    output wire interface_enable
);
    (* ASYNC_REG="TRUE" *) reg [2:0] reset_release;
    wire safety_reset_n=hw_power_good && kel_cpurst_n;
    always @(posedge cpu_clk_3v3 or negedge safety_reset_n)
        if(!safety_reset_n) reset_release<=0;
        else reset_release<={reset_release[1:0],1'b1};
    wire unused_adapter_iface;
    p4000_v148_cpld_pad_adapter #(.ENABLE_BRIDGE(1'b1)) enabled_bridge (
        .cpu_clk_3v3(cpu_clk_3v3),
        .hw_power_good(hw_power_good),
        .kel_cpurst_n(safety_reset_n && reset_release[2]),
        .commissioning_arm(commissioning_arm),
        .fpga_ready_async(fpga_ready_async),
        .fpga_quiescent_async(fpga_quiescent_async),
        .kel_br_n(kel_br_n),
        .kel_bgack_n(kel_bgack_n),
        .kel_as_n(kel_as_n),
        .kel_ds_n(kel_ds_n),
        .kel_dsack0_n(kel_dsack0_n),
        .kel_dsack1_n(kel_dsack1_n),
        .kel_sterm_n(kel_sterm_n),
        .fpga_addr_request_n(fpga_addr_request_n),
        .fpga_data_request_n(fpga_data_request_n),
        .fpga_ctrl_request_n(fpga_ctrl_request_n),
        .fpga_hold_req(fpga_hold_req),
        .fpga_new_cycle_permit(fpga_new_cycle_permit),
        .bg_assert(bg_assert),
        .addr_bank_enable(addr_bank_enable),
        .data_bank_enable(data_bank_enable),
        .ctrl_bank_enable(ctrl_bank_enable),
        .fault(fault),
        .interface_enable(unused_adapter_iface));
    assign interface_enable=hw_power_good && commissioning_arm && fpga_ready_async;
endmodule
`default_nettype wire
