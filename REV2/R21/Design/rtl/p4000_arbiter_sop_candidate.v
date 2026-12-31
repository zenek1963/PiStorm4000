// Pistorm4000 V143 - GENERATED NORMALIZED FSM - EXPERIMENTAL / HOLD
// Source: tools/spec.py. Inputs MUST already be synchronized.
// No timing, fitting, I/O voltage, or physical-bus validation is implied.
// bridge_enable defaults to disabled at the wrapper. Do not program hardware.
`default_nettype none
module p4000_arbiter_sop_candidate (
    input wire clk,
    input wire reset_n,
    input wire enabled, input wire ready, input wire ack,
    input wire br, input wire bgack, input wire idle,
    output wire hold_req, output wire new_cycle_permit,
    output wire drive_permission, output wire bg_assert,
    output wire fault, output wire [3:0] debug_state
);
    reg [3:0] state;
    reg [8:0] decision;
    wire [9:0] key = {state,enabled,ready,ack,br,bgack,idle};
    wire [5:0] inp = {enabled,ready,ack,br,bgack,idle};
    // State-local SOP, exhaustive binary equivalence to the full table.
    always @* begin
        decision = 9'h1f1;
        case (state)
            4'd0: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = ((inp & 6'h30) == 6'h30);
                decision[6] = 1'b0;
                decision[7] = 1'b0;
                decision[8] = 1'b0;
            end
            4'd1: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(1'b0);
                decision[6] = !(((inp & 6'h32) == 6'h30));
                decision[7] = !(((inp & 6'h3a) == 6'h30) || ((inp & 6'h33) == 6'h30));
                decision[8] = !(((inp & 6'h32) == 6'h30));
            end
            4'd2: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(((inp & 6'h30) == 6'h30));
                decision[5] = !(((inp & 6'h3e) == 6'h38) || ((inp & 6'h37) == 6'h30));
                decision[6] = !(((inp & 6'h36) == 6'h34));
                decision[7] = !(((inp & 6'h32) == 6'h30));
                decision[8] = !(((inp & 6'h32) == 6'h30));
            end
            4'd3: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = ((inp & 6'h32) == 6'h30);
                decision[3] = ((inp & 6'h32) == 6'h30);
                decision[4] = !(((inp & 6'h30) == 6'h30));
                decision[5] = !(((inp & 6'h3e) == 6'h34));
                decision[6] = !(((inp & 6'h3e) == 6'h34));
                decision[7] = !(((inp & 6'h3e) == 6'h30));
                decision[8] = !(((inp & 6'h3a) == 6'h30));
            end
            4'd4: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = ((inp & 6'h32) == 6'h30);
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3a) == 6'h30) || ((inp & 6'h33) == 6'h30));
                decision[6] = !(((inp & 6'h32) == 6'h30));
                decision[7] = !(1'b0);
                decision[8] = !(((inp & 6'h32) == 6'h30));
            end
            4'd5: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3b) == 6'h39));
                decision[6] = !(((inp & 6'h3b) == 6'h38));
                decision[7] = !(1'b0);
                decision[8] = !(((inp & 6'h3a) == 6'h38));
            end
            4'd6: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3f) == 6'h39));
                decision[6] = !(((inp & 6'h3b) == 6'h38));
                decision[7] = !(((inp & 6'h3f) == 6'h39));
                decision[8] = !(((inp & 6'h3a) == 6'h38));
            end
            4'd7: begin
                decision[0] = 1'b0;
                decision[1] = ((inp & 6'h30) == 6'h30);
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3a) == 6'h3a));
                decision[6] = !(((inp & 6'h3a) == 6'h3a) || ((inp & 6'h3c) == 6'h38));
                decision[7] = !(((inp & 6'h3e) == 6'h38));
                decision[8] = !(((inp & 6'h3e) == 6'h3c));
            end
            4'd8: begin
                decision[0] = 1'b0;
                decision[1] = ((inp & 6'h34) == 6'h34);
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3a) == 6'h3a));
                decision[6] = !(((inp & 6'h38) == 6'h38));
                decision[7] = !(((inp & 6'h3a) == 6'h3a) || ((inp & 6'h3c) == 6'h38));
                decision[8] = !(((inp & 6'h3e) == 6'h3c));
            end
            4'd9: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3a) == 6'h3a) || ((inp & 6'h3d) == 6'h39));
                decision[6] = !(((inp & 6'h3a) == 6'h3a) || ((inp & 6'h3c) == 6'h3c) || ((inp & 6'h39) == 6'h38));
                decision[7] = !(((inp & 6'h3e) == 6'h38));
                decision[8] = !(((inp & 6'h3e) == 6'h3c));
            end
            4'd10: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3a) == 6'h3a));
                decision[6] = !(((inp & 6'h3a) == 6'h3a) || ((inp & 6'h3c) == 6'h3c) || ((inp & 6'h39) == 6'h38));
                decision[7] = !(((inp & 6'h3e) == 6'h38));
                decision[8] = !(((inp & 6'h3e) == 6'h3c));
            end
            4'd11: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3a) == 6'h3a) || ((inp & 6'h3d) == 6'h39));
                decision[6] = !(((inp & 6'h3a) == 6'h3a) || ((inp & 6'h3c) == 6'h3c) || ((inp & 6'h39) == 6'h38));
                decision[7] = !(((inp & 6'h3e) == 6'h38));
                decision[8] = !(((inp & 6'h3e) == 6'h3c) || ((inp & 6'h3b) == 6'h39));
            end
            4'd12: begin
                decision[0] = 1'b0;
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(((inp & 6'h3a) == 6'h3a));
                decision[6] = !(((inp & 6'h38) == 6'h38));
                decision[7] = !(((inp & 6'h38) == 6'h38));
                decision[8] = !(1'b0);
            end
            4'd13: begin
                decision[0] = !(1'b0);
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(1'b0);
                decision[6] = !(1'b0);
                decision[7] = !(1'b0);
                decision[8] = !(1'b0);
            end
            4'd14: begin
                decision[0] = !(1'b0);
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(1'b0);
                decision[6] = !(1'b0);
                decision[7] = !(1'b0);
                decision[8] = !(1'b0);
            end
            4'd15: begin
                decision[0] = !(1'b0);
                decision[1] = 1'b0;
                decision[2] = 1'b0;
                decision[3] = 1'b0;
                decision[4] = !(1'b0);
                decision[5] = !(1'b0);
                decision[6] = !(1'b0);
                decision[7] = !(1'b0);
                decision[8] = !(1'b0);
            end
            default: decision=9'h1f1;
        endcase
    end
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) state <= 4'd0;
        else state <= decision[8:5];
    end
    // External reset masks pins even before the first clock edge.
    assign hold_req = !reset_n | decision[4];
    assign new_cycle_permit = reset_n & decision[3];
    assign drive_permission = reset_n & decision[2];
    assign bg_assert = reset_n & decision[1];
    assign fault = reset_n & decision[0];
    assign debug_state = state;
endmodule
`default_nettype wire
