// SPDX-License-Identifier: MIT
// Pistorm4000 V146 candidate frontend: GPIO adapter + draft-1 protocol core
// + the core's real quiesce barrier. This is NOT an Efinix board top-level.
// No m68k engine, PLL, I/O constraints, CPLD or approved bitstream is supplied.
// Follow p4000_gpio_register_adapter.v for the mandatory GPIO timing contract.
// commissioning_enable, engine interface and output-off feedback are synchronous
// to clk. Output-off feedback must describe actual disabled physical drivers.
`timescale 1ns/1ps
`default_nettype none
module p4000_frontend_candidate (
    input wire clk,
    input wire reset_n,
    input wire [2:0] PI_A,
    input wire [15:0] PI_D_IN,
    output wire [15:0] PI_D_OUT,
    output wire [15:0] PI_D_OE,
    input wire PI_WR,
    input wire PI_RD,
    output wire pi_txn_in_progress,
    output wire io_fault,

    input wire commissioning_enable,
    input wire hold_req_async,
    input wire new_cycle_permit_async,
    input wire addr_outputs_off,
    input wire data_outputs_off,
    input wire control_outputs_off,
    output wire quiescent_ack,
    output wire barrier_start_allowed,

    output wire engine_req_valid,
    input wire engine_req_ready,
    output wire engine_req_slot,
    output wire [15:0] engine_req_sequence,
    output wire [31:0] engine_req_address,
    output wire [31:0] engine_req_wdata,
    output wire [1:0] engine_req_size,
    output wire engine_req_read,
    output wire engine_req_iack,
    output wire engine_req_tas,
    output wire [2:0] engine_req_fc,
    input wire engine_done,
    input wire [2:0] engine_result,
    input wire [31:0] engine_rdata,
    output wire engine_active,
    output wire armed,
    output wire fatal,
    output wire [7:0] fatal_code
);
    wire reg_wr;
    wire [2:0] reg_addr;
    wire [15:0] reg_wdata;
    wire [15:0] reg_rdata;

    p4000_gpio_register_adapter gpio_adapter (
        .clk(clk), .reset_n(reset_n),
        .PI_A(PI_A), .PI_D_IN(PI_D_IN), .PI_D_OUT(PI_D_OUT), .PI_D_OE(PI_D_OE),
        .PI_WR(PI_WR), .PI_RD(PI_RD),
        .reg_wr(reg_wr), .reg_addr(reg_addr), .reg_wdata(reg_wdata), .reg_rdata(reg_rdata),
        .io_fault(io_fault)
    );

    p4000_protocol32_candidate protocol_core (
        .clk(clk), .reset_n(reset_n), .commissioning_enable(commissioning_enable),
        .io_fault(io_fault), .reg_wr(reg_wr), .reg_addr(reg_addr),
        .reg_wdata(reg_wdata), .reg_rdata(reg_rdata),
        .pi_txn_in_progress(pi_txn_in_progress),
        .hold_req_async(hold_req_async), .new_cycle_permit_async(new_cycle_permit_async),
        .addr_outputs_off(addr_outputs_off), .data_outputs_off(data_outputs_off),
        .control_outputs_off(control_outputs_off), .quiescent_ack(quiescent_ack),
        .barrier_start_allowed(barrier_start_allowed),
        .engine_req_valid(engine_req_valid), .engine_req_ready(engine_req_ready),
        .engine_req_slot(engine_req_slot), .engine_req_sequence(engine_req_sequence),
        .engine_req_address(engine_req_address), .engine_req_wdata(engine_req_wdata),
        .engine_req_size(engine_req_size), .engine_req_read(engine_req_read),
        .engine_req_iack(engine_req_iack),.engine_req_tas(engine_req_tas),
        .engine_req_fc(engine_req_fc), .engine_done(engine_done),
        .engine_result(engine_result), .engine_rdata(engine_rdata),
        .engine_active(engine_active), .armed(armed), .fatal(fatal), .fatal_code(fatal_code)
    );
endmodule
`default_nettype wire
