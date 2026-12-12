// Normalized sampled-cycle classification ONLY; not a bus waveform generator.
// st, dsack and AVEC inputs must be sampled at the correct MC68030 phase.
// STERM is not wired together with DSACK on the physical board.
`default_nettype none
module p4000_termination_candidate (
    input wire active, input wire cpu_reset, input wire berr,
    input wire iack_cycle, input wire avec,
    input wire sterm_valid, input wire [1:0] dsack_n,
    output reg done, output reg [2:0] result,
    output reg [1:0] width_code
);
    // result: 0=none,1=data,2=autovector,3=bus-error,4=reset,
    //         5=unsupported simultaneous synchronous/asynchronous response.
    // width: 0=none,1=8 bits,2=16 bits,3=32 bits.
    always @* begin
        done=1'b0; result=3'd0; width_code=2'd0;
        if (active) begin
            if (cpu_reset) begin done=1'b1; result=3'd4; end
            else if (berr) begin done=1'b1; result=3'd3; end
            else if (iack_cycle && avec) begin done=1'b1; result=3'd2; end
            else if (sterm_valid && dsack_n!=2'b11) begin
                done=1'b1; result=3'd5;
            end
            else if (sterm_valid) begin
                done=1'b1; result=3'd1; width_code=2'd3;
            end
            else case (dsack_n)
                2'b10: begin done=1'b1; result=3'd1; width_code=2'd1; end
                2'b01: begin done=1'b1; result=3'd1; width_code=2'd2; end
                2'b00: begin done=1'b1; result=3'd1; width_code=2'd3; end
                default: begin done=1'b0; result=3'd0; width_code=2'd0; end
            endcase
        end
    end
endmodule
`default_nettype wire
