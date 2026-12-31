// SPDX-License-Identifier: MIT
// Dedicated BCM5 reset request. Does not consume/alter the draft-1 register ABI.
// GPIO must first be observed LOW. An unsafe rising edge is rejected; the
// requester must return LOW and retry after DISARM and complete release.
// Accepted request stays asserted until synchronized GPIO LOW or safety reset.
`default_nettype none
module p4000_v198_reset_request (
    input wire clk, input wire reset_n, input wire request_async,
    input wire safe_to_assert, output reg request_out
);
    (* ASYNC_REG="TRUE" *) reg [1:0] request_sync;
    reg previous, seen_low;
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin request_sync<=2'b11;previous<=1;seen_low<=0;request_out<=0;end
        else begin
            request_sync<={request_sync[0],request_async};
            previous<=request_sync[1];
            if (!request_sync[1]) begin seen_low<=1;request_out<=0;end
            else if (!previous && seen_low && safe_to_assert) request_out<=1;
        end
    end
endmodule
`default_nettype wire
