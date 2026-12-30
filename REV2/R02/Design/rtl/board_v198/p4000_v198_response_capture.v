// SPDX-License-Identifier: MIT
// A4000D nonburst response collector. The local-slot contract requires slave
// data to remain valid until the MASTER ends AS/DS, for DSACK and STERM alike.
// STERM is latched only at phase_rise after the U30 dedicated fast receiver.
// Its external setup/hold window requires explicit PCB/IO/PLL closure. Other
// terminals use sticky async-assert capture. The vendor must qualify minimum
// pulse width, reset recovery/removal and synchronizer resolution/MTBF.
//
// AS gates ACK/error acquisition. Already-low STERM is recognized at the
// first valid phase_rise after AS arm; an out-of-aperture pulse is ignored.
// HALT is tracked throughout the descriptor (also between TAS read/write).
// No raw asynchronous terminal fans out into engine decode or state decisions.
// DSACK/AVEC/BERR must withdraw between cycles; STERM may be address-decoded and
// stay asserted for a following same-address cycle, so it is NOT an idle gate.
`timescale 1ns/1ps
`default_nettype none
module p4000_v198_response_capture #(
    parameter integer GUARD_TICKS=8 // 80ns at the required100MHz fabric clock
) (
    input wire clk, input wire reset_n, input wire phase_rise,
    input wire cycle_active, input wire transaction_active,
    input wire [1:0] raw_dsack_n,
    input wire raw_sterm_n, input wire raw_avec_n,
    input wire raw_berr_n, input wire raw_halt_n,
    output wire [1:0] dsack_n,
    output wire sterm_n, output wire avec_n,
    output wire berr_n, output wire halt_n,
    output wire admission_idle,
    output reg response_mature
);
    // [5]HALT [4]BERR [3]AVEC [2]STERM [1:0]DSACK.
    wire [5:0] raw_n={raw_halt_n,raw_berr_n,raw_avec_n,raw_sterm_n,raw_dsack_n};
    wire [5:0] acquisition={transaction_active,{5{cycle_active}}};
    reg [5:0] event_seen;
    (* ASYNC_REG="TRUE" *) reg [5:0] event_meta,event_sync;
    (* ASYNC_REG="TRUE" *) reg [5:0] level_meta,level_sync;
    reg response_seen;
    localparam integer COUNT_BITS=$clog2(GUARD_TICKS+1);
    reg [COUNT_BITS-1:0] guard_count;
    genvar i;
    generate for(i=0;i<6;i=i+1) begin: event_latch
      if(i==2) begin: synchronous_sterm
        // STERM is valid only at the CPU rising-edge aperture. A raw pulse
        // elsewhere is NOT an acknowledgement. U30 fast-receiver min/max,
        // actual PCB and vendor IO/PLL bounds must close this input aperture.
        always @(posedge clk or negedge reset_n) begin
            if(!reset_n) event_seen[i]<=0;
            else if(!cycle_active) event_seen[i]<=0;
            else if(phase_rise && !raw_sterm_n) event_seen[i]<=1;
        end
      end else begin: asynchronous_terminal
        // One asynchronous assertion per FF, supported by EFX_FF async SR.
        // Reset also asserts this sticky bit; consumers remain reset until
        // idle clocks have cleared it. No simultaneous async set/reset pins.
        wire event_assert_n=reset_n && (raw_n[i] || !acquisition[i]);
        always @(posedge clk or negedge event_assert_n) begin
            if(!event_assert_n) event_seen[i]<=1'b1;
            else if(!acquisition[i]) event_seen[i]<=1'b0;
        end
      end
    end endgenerate

    always @(posedge clk or negedge reset_n) begin
        if(!reset_n) begin
            event_meta<=0;event_sync<=0;level_meta<=0;level_sync<=0;
            response_seen<=0;response_mature<=0;guard_count<=0;
        end else begin
            level_meta<=raw_n;level_sync<=level_meta;
            // Clear each response epoch while AS is inactive, even if the
            // preceding event is still travelling through its synchronizer.
            event_meta[4:0]<=cycle_active ? event_seen[4:0] : 5'd0;
            event_sync[4:0]<=cycle_active ? event_meta[4:0] : 5'd0;
            event_meta[5]<=transaction_active && event_seen[5];
            event_sync[5]<=transaction_active && event_meta[5];
            if(!cycle_active) begin
                response_seen<=0;response_mature<=0;guard_count<=0;
            end else if(!response_seen && |event_sync[4:0]) begin
                response_seen<=1;guard_count<=0;
            end else if(response_seen && !response_mature) begin
                if(guard_count==GUARD_TICKS-1) response_mature<=1;
                else guard_count<=guard_count+1'b1;
            end
        end
    end
    wire publish=reset_n && cycle_active && response_mature;
    // Between physical cycles the engine observes synchronized withdrawal of
    // asynchronous responses. STERM is hidden until the next AS epoch is armed.
    assign dsack_n=!reset_n ? 2'b11 : cycle_active ?
        (publish ? ~event_sync[1:0] : 2'b11) : level_sync[1:0];
    assign sterm_n=!(publish && event_sync[2]);
    assign avec_n=!reset_n ? 1'b1 : cycle_active ? !(publish && event_sync[3]) : level_sync[3];
    assign berr_n=!reset_n ? 1'b1 : cycle_active ? !(publish && event_sync[4]) : level_sync[4];
    assign halt_n=reset_n && level_sync[5] && !(transaction_active && event_sync[5]);
    assign admission_idle=reset_n && !cycle_active &&
        (&{level_sync[5:3],level_sync[1:0]});
    // synthesis translate_off
    initial if(GUARD_TICKS<8 || GUARD_TICKS>255)
        $fatal(1,"V198 response guard requires8..255 fabric clocks and external timing worksheet");
    // synthesis translate_on
endmodule
`default_nettype wire
