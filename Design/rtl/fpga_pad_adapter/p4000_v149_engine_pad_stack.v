// SPDX-License-Identifier: MIT
// Pistorm4000 V149 logical engine + physical-bus adapter integration. HOLD.
// Not a vendor board top: reset/PLL/phase normalization and I/O primitives
// remain external contracts. Parameters deliberately disable live operation.
// Every phase_rise / phase_fall reaches the engine unchanged. Only pre-S0
// state transitions wait for pad_cycle_ready, including dynamic split beats.
`timescale 1ns/1ps
`default_nettype none
module p4000_v149_engine_pad_stack #(
    parameter ENABLE_STACK = 1'b0,
    parameter integer CONNECT_TICKS = 4,
    parameter integer RELEASE_TICKS = 4
) (
    input wire clk, input wire reset_n,
    input wire phase_rise, input wire phase_fall,
    input wire req_valid, output wire req_ready,
    input wire req_slot, input wire [15:0] req_sequence,
    input wire [31:0] req_address, input wire [31:0] req_wdata,
    input wire [1:0] req_size, input wire req_read, input wire [2:0] req_fc,
    input wire req_iack, // V198 explicit dedicated opcode, never inferred from FC alone
    input wire req_tas,
    output reg done, output reg [2:0] result, output reg [31:0] rdata,
    output wire active, output wire sticky_fault, output wire [7:0] error_reason,
    output wire [2:0] completed_bytes, output wire [2:0] completed_subcycles,
    input wire [1:0] bus_dsack_n,
    input wire bus_sterm_n, input wire bus_berr_n, input wire bus_halt_n,
    input wire bus_avec_n, input wire bus_reset_n,
    input wire [31:0] DA_IN,
    output wire [31:0] DA_OUT, output wire [31:0] DA_OE,
    output wire ADDR_LE, output wire ADDR_REQUEST_N,
    output wire DATA_REQUEST_N, output wire CTRL_REQUEST_N,
    output wire CTRL_PAD_OE,
    output wire MC_AS_N_OUT, output wire MC_DS_N_OUT,
    output wire MC_RW_OUT, output wire [1:0] MC_SIZE_OUT,
    output wire [2:0] MC_FC_OUT,
    output wire MC_RMC_N_OUT, output wire MC_CIOUT_N_OUT,
    output wire outputs_released,
    output wire [3:0] engine_state, output wire [3:0] pad_state,
    output wire [31:0] debug_logical_address,
    output wire engine_write_drive_intent
);
    wire e_ready,e_done,e_active,e_addr_oe,e_ctrl_oe;
    wire [2:0] e_result;
    wire [31:0] e_rdata,e_wdata,pad_rdata;
    wire prepare,pad_ready,pad_busy;
    wire unused_cbreq;
    reg completion_pending;
    reg [2:0] result_q;
    reg [31:0] rdata_q;
    assign req_ready = e_ready && outputs_released && !completion_pending;
    assign active = e_active || pad_busy || completion_pending;

    p4000_v149_cycle_engine_candidate #(.ENABLE_ENGINE(ENABLE_STACK)) engine (
        .clk(clk),.reset_n(reset_n),.phase_rise(phase_rise),.phase_fall(phase_fall),
        .pad_cycle_ready(pad_ready),.pad_prepare(prepare),
        .req_valid(req_valid && outputs_released && !completion_pending),.req_ready(e_ready),
        .req_slot(req_slot),.req_sequence(req_sequence),.req_address(req_address),
        .req_wdata(req_wdata),.req_size(req_size),.req_read(req_read),.req_fc(req_fc),.req_iack(req_iack),.req_tas(req_tas),
        .done(e_done),.result(e_result),.rdata(e_rdata),.active(e_active),
        .sticky_fault(sticky_fault),.error_reason(error_reason),.debug_state(engine_state),
        .completed_bytes(completed_bytes),.completed_subcycles(completed_subcycles),
        .bus_dsack_n(bus_dsack_n),.bus_sterm_n(bus_sterm_n),.bus_berr_n(bus_berr_n),
        .bus_halt_n(bus_halt_n),.bus_avec_n(bus_avec_n),.bus_reset_n(bus_reset_n),
        .bus_rdata(pad_rdata),.bus_address(debug_logical_address),.bus_wdata(e_wdata),
        .bus_size(MC_SIZE_OUT),.bus_fc(MC_FC_OUT),.bus_read(MC_RW_OUT),
        .bus_as_n(MC_AS_N_OUT),.bus_ds_n(MC_DS_N_OUT),
        .bus_rmc_n(MC_RMC_N_OUT),.bus_cbreq_n(unused_cbreq),.bus_ciout_n(MC_CIOUT_N_OUT),
        .bus_addr_oe(e_addr_oe),.bus_data_oe(engine_write_drive_intent),.bus_ctrl_oe(e_ctrl_oe)
    );
    p4000_v149_da_pad_adapter #(.ENABLE_ADAPTER(ENABLE_STACK),
        .CONNECT_TICKS(CONNECT_TICKS),.RELEASE_TICKS(RELEASE_TICKS)) pads (
        .clk(clk),.reset_n(reset_n),.prepare(prepare),.cycle_drive(e_addr_oe && e_ctrl_oe),
        .control_hold(!MC_RMC_N_OUT),
        .engine_address(debug_logical_address),.engine_wdata(e_wdata),.engine_read(MC_RW_OUT),
        .DA_IN(DA_IN),.DA_OUT(DA_OUT),.DA_OE(DA_OE),.engine_rdata(pad_rdata),
        .ADDR_LE(ADDR_LE),.ADDR_REQUEST_N(ADDR_REQUEST_N),.DATA_REQUEST_N(DATA_REQUEST_N),
        .CTRL_REQUEST_N(CTRL_REQUEST_N),.CTRL_PAD_OE(CTRL_PAD_OE),
        .cycle_ready(pad_ready),.outputs_released(outputs_released),.busy(pad_busy),.debug_state(pad_state)
    );
    // Host completion cannot retire before the command-based pad-release
    // interval. The protocol's quiesce barrier independently checks this flag.
    always @(posedge clk or negedge reset_n) begin
        if(!reset_n) begin
            done<=0; result<=0; rdata<=0; completion_pending<=0; result_q<=0; rdata_q<=0;
        end else begin
            done<=0;
            if(e_done) begin
                completion_pending<=1; result_q<=e_result; rdata_q<=e_rdata;
            end
            if(completion_pending && outputs_released) begin
                done<=1; result<=result_q; rdata<=rdata_q; completion_pending<=0;
            end
        end
    end
endmodule
`default_nettype wire
