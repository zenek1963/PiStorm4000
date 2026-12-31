// SPDX-License-Identifier: MIT
// V149 candidate PG supervision. HOLD: no Efinix fit/STA or boot image.
// common_reset_n resets the frontend separately. A PG loss resets ONLY the
// backend, preserving accepted/completed counters and fault visibility to Pi.
// Once qualified, ANY PG falling pulse asynchronously latches a fault. PG
// recovery alone cannot release the backend or replay a queued descriptor.
`timescale 1ns/1ps
`default_nettype none
module p4000_v149_power_guard #(
    parameter ENABLE_GUARD = 1'b0,
    parameter integer RELEASE_TICKS = 4
) (
    input wire clk,
    input wire common_reset_n,
    input wire pg_async,
    input wire frontend_active,
    input wire backend_done,
    input wire [2:0] backend_result,
    input wire [31:0] backend_rdata,
    input wire backend_released,
    output wire backend_reset_n,
    output wire power_qualified,
    output wire power_fault,
    output wire fpga_ready,
    output wire frontend_done,
    output wire [2:0] frontend_result,
    output wire [31:0] frontend_rdata,
    output wire frontend_released,
    output wire fault_release_settled
);
    // Async assert / three-stage synchronous release for this fabric clock
    // domain. Placement/CDC and reset-network timing still require vendor STA.
    (* ASYNC_REG = "TRUE" *) reg [2:0] pg_release;
    reg monitor_armed;
    reg pg_history_good;
    integer release_count;
    reg abort_sent, abort_done, fault_seen;
    // synthesis translate_off
    initial if(RELEASE_TICKS<1 || RELEASE_TICKS>65535)
        $fatal(1,"V149 PG release ticks must be in 1..65535");
    // synthesis translate_on

    // V198: one physical asynchronous-clear expression, synthesizable by
    // both generic and vendor synthesis. Boolean behavior is unchanged.
    wire pg_release_reset_n = common_reset_n && pg_async;
    always @(posedge clk or negedge pg_release_reset_n) begin
        if (!pg_release_reset_n) pg_release <= 3'b000;
        else pg_release <= {pg_release[1:0], 1'b1};
    end
    always @(posedge clk or negedge common_reset_n) begin
        if (!common_reset_n) monitor_armed <= 1'b0;
        else if (pg_release[2]) monitor_armed <= 1'b1;
    end
    // Single asynchronous clear, synchronous rearm only BEFORE monitoring.
    // This records even a PG pulse shorter than a fabric period. A common
    // reset drops monitor_armed; PG must then qualify afresh before release.
    always @(posedge clk or negedge pg_async) begin
        if (!pg_async) pg_history_good <= 1'b0;
        else if (!monitor_armed) pg_history_good <= 1'b1;
    end
    assign power_fault = monitor_armed && !pg_history_good;
    assign power_qualified = ENABLE_GUARD && common_reset_n && pg_async &&
                             pg_release[2] && monitor_armed && pg_history_good;
    assign backend_reset_n = power_qualified;
    // Ordinary protocol fatal does not touch READY. A physical power fault
    // legitimately withdraws READY and keeps all external guards disabled.
    assign fpga_ready = power_qualified;

    always @(posedge clk or negedge common_reset_n) begin
        if (!common_reset_n) begin
            release_count <= 0; abort_sent <= 1'b0; abort_done <= 1'b0; fault_seen <= 1'b0;
        end else begin
            abort_done <= 1'b0;
            if (!power_fault) begin release_count <= 0; fault_seen <= 1'b0; end
            // First observation anchors the interval. Counting it as a full
            // tick would certify release after only (N-1)*T + epsilon from an
            // asynchronous PG edge. Require N complete periods thereafter.
            else if (!fault_seen) begin fault_seen <= 1'b1; release_count <= 0; end
            else if (release_count < RELEASE_TICKS) release_count <= release_count + 1;
            if (power_fault && fault_release_settled && frontend_active && !abort_sent) begin
                abort_done <= 1'b1;
                abort_sent <= 1'b1;
            end
        end
    end
    // Like the normal DA release flag, this is a bounded COMMAND certificate,
    // not physical /OE feedback. Its 4-tick default is not an analog guarantee.
    assign fault_release_settled = power_fault && release_count >= RELEASE_TICKS;
    assign frontend_released = power_fault ? fault_release_settled :
                               (power_qualified && backend_released);
    assign frontend_done = power_fault ? abort_done : (power_qualified && backend_done);
    assign frontend_result = power_fault ? 3'd4 : backend_result;
    assign frontend_rdata = power_qualified && !power_fault ? backend_rdata : 32'd0;
endmodule
`default_nettype wire
