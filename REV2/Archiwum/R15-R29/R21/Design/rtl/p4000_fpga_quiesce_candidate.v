// Pistorm4000 V143, Efinix-side barrier, NOT an integrated PS32Lite bitstream.
// The host request must remain queued while start_allowed is low.
`default_nettype none
module p4000_fpga_quiesce_candidate (
    input wire clk, input wire reset_n,
    input wire hold_req_async, input wire new_cycle_permit_async,
    input wire cycle_active, input wire atomic_sequence_active,
    input wire atomic_continuation, // only a continuation of an ALREADY admitted lock
    input wire addr_outputs_off, input wire data_outputs_off,
    input wire control_outputs_off,
    output wire start_allowed, output reg quiescent_ack
);
    (* ASYNC_REG = "TRUE" *) reg [1:0] hold_sync, permit_sync;
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin hold_sync<=2'b11; permit_sync<=2'b00; end
        else begin
            hold_sync <= {hold_sync[0],hold_req_async};
            permit_sync <= {permit_sync[0],new_cycle_permit_async};
        end
    end
    // No combinatorial masking of an in-flight AS/DS. Finish it normally.
    assign start_allowed = reset_n && !quiescent_ack &&
        ((permit_sync[1] && !hold_sync[1]) ||
         (atomic_sequence_active && atomic_continuation));
    // A new atomic sequence must use the first arm only. Otherwise a stopped
    // read-modify-write could deadlock before its final write can complete.
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) quiescent_ack <= 1'b0;
        else if (!hold_sync[1]) quiescent_ack <= 1'b0;
        else if (!cycle_active && !atomic_sequence_active &&
                 addr_outputs_off && data_outputs_off && control_outputs_off)
            quiescent_ack <= 1'b1;
        // Ack remains latched throughout this request epoch. Once ack=1,
        // integration MUST hold all CPU outputs off until hold_req returns 0.
    end
endmodule
`default_nettype wire
