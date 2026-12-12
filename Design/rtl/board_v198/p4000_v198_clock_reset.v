// SPDX-License-Identifier: MIT
// Related PLL clocks: 25 MHz phase 0 and 100 MHz phase +90 degrees.
// The 25 MHz marker is NOT an asynchronous clock-domain crossing.
// A stopped reference can leave LOCKED high (Trion Interfaces UG Table 92).
// This monitor detects malformed marker edges while clk100 runs, not total
// clock loss. It cannot replace an independently clocked hardware watchdog.
`default_nettype none
module p4000_v198_clock_reset (
    input wire clk100, input wire cpu25, input wire pll_locked,
    output wire reset_n, output wire phase_rise, output wire phase_fall,
    output reg qualified, output reg phase_fault
);
    (* ASYNC_REG="TRUE" *) reg [2:0] release_pipe;
    reg previous, seen_edge;
    reg [2:0] gap;
    reg [3:0] good_edges;
    always @(posedge clk100 or negedge pll_locked)
        if (!pll_locked) release_pipe <= 3'b000;
        else release_pipe <= {release_pipe[1:0],1'b1};
    assign reset_n = pll_locked && release_pipe[2];
    wire edge_now = cpu25 != previous;
    assign phase_rise = reset_n && qualified && cpu25 && !previous;
    assign phase_fall = reset_n && qualified && !cpu25 && previous;
    always @(posedge clk100 or negedge reset_n) begin
        if (!reset_n) begin
            previous<=0;seen_edge<=0;gap<=0;good_edges<=0;
            qualified<=0;phase_fault<=0;
        end else begin
            previous<=cpu25;
            if (gap!=7) gap<=gap+1'b1;
            if (edge_now) begin
                gap<=0;seen_edge<=1;
                if (!seen_edge) good_edges<=0;
                else if (gap==1) begin
                    if (good_edges!=15) good_edges<=good_edges+1'b1;
                    if (good_edges==7 && !phase_fault) qualified<=1;
                end else begin
                    good_edges<=0;
                    if (qualified) begin phase_fault<=1;qualified<=0;end
                end
            end else if (qualified && gap>=2) begin phase_fault<=1;qualified<=0;end
        end
    end
endmodule
`default_nettype wire
