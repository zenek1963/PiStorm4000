// SPDX-License-Identifier: MIT
// Pistorm4000 V149: V147 bus engine plus explicit pre-S0 pad handshake. HOLD.
// V147 reference is retained unchanged as p4000_cycle_engine_candidate.v.
// CPUCLK phase enables are never masked after AS/DS assertion. Preparation
// waits occur only before S0 and before each subsequent physical subcycle.
// NOT an Efinix top-level, timing closure, pin mapping, or approved bitstream.
// phase_rise/fall are normalized, one-fabric-clock, non-overlapping enables
// for consecutive CPUCLK edges. Their physical generation/CDC is NOT supplied.
// bus inputs must meet the documented phase-domain setup/hold contract.
// bus_*_oe are FPGA DRIVER INTENT, not measured physical switch isolation.
// The separate V149 DA adapter must assert pad_cycle_ready before S0.
// This handshake is a logical contract, not analog setup/hold qualification.
// Results are draft-1 transport codes: 1 OK, 2 BERR, 3 RESET, 4 ENGINE.
// HALT alone drains the present subcycle then fails explicitly; BERR+HALT
// reports unsupported retry. Neither path retries or claims native CPU halt.
// completed_bytes counts successful bytes; completed_subcycles counts closed
// physical subcycles, including an error termination, excluding reset abort.
`timescale 1ns/1ps
`default_nettype none
module p4000_v149_cycle_engine_candidate #(
    parameter ENABLE_ENGINE = 1'b0
) (
    input wire clk, input wire reset_n,
    input wire phase_rise, input wire phase_fall,
    input wire pad_cycle_ready, output wire pad_prepare,
    input wire req_valid, output wire req_ready,
    input wire req_slot, input wire [15:0] req_sequence,
    input wire [31:0] req_address, input wire [31:0] req_wdata,
    input wire [1:0] req_size, input wire req_read, input wire [2:0] req_fc,
    input wire req_iack, // V198 explicit dedicated opcode, never inferred from FC alone
    input wire req_tas, // byte read then write(old|0x80), one indivisible descriptor
    output reg done, output reg [2:0] result, output reg [31:0] rdata,
    output reg active, output reg sticky_fault, output reg [7:0] error_reason,
    output wire [3:0] debug_state,
    output reg [2:0] completed_bytes, output reg [2:0] completed_subcycles,
    input wire [1:0] bus_dsack_n,
    input wire bus_sterm_n, input wire bus_berr_n, input wire bus_halt_n,
    input wire bus_avec_n, input wire bus_reset_n,
    input wire [31:0] bus_rdata,
    output reg [31:0] bus_address, output wire [31:0] bus_wdata,
    output wire [1:0] bus_size, output reg [2:0] bus_fc,
    output reg bus_read, output reg bus_as_n, output reg bus_ds_n,
    output wire bus_rmc_n, output wire bus_cbreq_n, output wire bus_ciout_n,
    output reg bus_addr_oe, output reg bus_data_oe, output reg bus_ctrl_oe
);
    localparam [3:0] IDLE=0, WAIT_S0=1, S0=2, S1=3, WAIT_ACK=4,
                     ACK_ASYNC=5, ACK_SYNC=6, HOLD=7, NEXT_BEAT=8,
                     RELEASE=9, COMPLETE=10, PREPARE_BEAT=11;
    localparam [2:0] OK=1, BERR=2, RESET=3, ENGINE=4;
    localparam [7:0] E_NONE=0, E_SIZE=1, E_FC=2, E_WRAP=3,
                     E_COMBINED=4, E_AVEC=5, E_HALT=6, E_RETRY=7,
                     E_PHASE=8, E_BERR=9, E_RESET=10;
    reg [3:0] state;
    reg [2:0] remaining;
    reg [31:0] payload, accumulator, next_address;
    reg [2:0] next_remaining, port_bytes;
    reg [2:0] pending_result;
    reg [7:0] pending_reason;
    reg more_beats, halt_seen;
    // V198 dedicated interrupt-acknowledge descriptor; ordinary FC7 CPU-space
    // operations remain unsupported. MC68030UM 7.4.1, Figures 7-42..45.
    reg iack_cycle, iack_autovector;
    reg tas_cycle, tas_write_phase, tas_lock;
    wire request_tas = req_tas && !req_iack && req_read && req_size==0 &&
        (req_fc==1 || req_fc==5);
    wire request_iack = req_iack && !req_tas && req_fc==3'd7 && req_read && req_size==2'b00 &&
        (req_address & 32'hfffffff1)==32'hfffffff1 && req_address[3:1]!=0;
    reg latched_slot;
    reg [15:0] latched_sequence;
    // Retain descriptor identity for debug; completion is deliberately the
    // existing untagged draft-1 pulse, requiring a common frontend/backend reset.
    wire unused_identity = ^{latched_slot,latched_sequence};
    wire idle_response = bus_dsack_n == 2'b11 && bus_sterm_n &&
                         bus_berr_n && bus_avec_n;
    wire [2:0] request_bytes = req_size == 2'b00 ? 3'd1 :
                               req_size == 2'b01 ? 3'd2 : 3'd4;
    wire [32:0] request_last = {1'b0,req_address} + {30'b0,request_bytes} - 33'd1;
    assign req_ready = ENABLE_ENGINE && reset_n && state == IDLE &&
                       !active && !sticky_fault && bus_reset_n &&
                       bus_halt_n && idle_response;
    assign debug_state = state;
    assign pad_prepare = ENABLE_ENGINE && reset_n && active &&
                         (state == WAIT_S0 || state == PREPARE_BEAT);
    assign bus_rmc_n = !(ENABLE_ENGINE && reset_n && bus_reset_n && tas_lock);
    assign bus_cbreq_n = 1'b1; // no cache burst request
    assign bus_ciout_n = 1'b0; // non-cacheable external access policy
    assign bus_size = remaining == 4 ? 2'b00 : remaining[1:0];

    // Motorola non-cacheable write lanes, derived from simultaneous support
    // for 8/16/32-bit responders. Byte lanes not used by any responder = 0.
    function [31:0] place_write;
        input [31:0] value;
        input [2:0] count;
        input [1:0] offset;
        reg [7:0] a,b,c,d;
        begin
            a = 0; b = 0; c = 0; d = 0;
            case (count)
                1: begin a=value[7:0]; place_write={a,a,a,a}; end
                2: begin
                    a=value[15:8]; b=value[7:0];
                    place_write=offset[0] ? {a,a,b,a} : {a,b,a,b};
                end
                3: begin
                    a=value[23:16]; b=value[15:8]; c=value[7:0];
                    case(offset)
                        0: place_write={a,b,c,8'd0};
                        1: place_write={a,a,b,c};
                        2: place_write={a,b,a,b};
                        3: place_write={a,a,8'd0,a};
                    endcase
                end
                4: begin
                    a=value[31:24]; b=value[23:16]; c=value[15:8]; d=value[7:0];
                    case(offset)
                        0: place_write={a,b,c,d};
                        1: place_write={a,a,b,c};
                        2: place_write={a,b,a,b};
                        3: place_write={a,a,8'd0,a};
                    endcase
                end
                default: place_write=0;
            endcase
        end
    endfunction
    assign bus_wdata = place_write(payload, remaining, bus_address[1:0]);

    function [2:0] amount;
        input [2:0] count, width;
        input [1:0] address_low;
        reg [2:0] offset, available;
        begin
            offset = width == 1 ? 0 : width == 2 ? {2'b0,address_low[0]} : {1'b0,address_low};
            available = width - offset;
            amount = count < available ? count : available;
        end
    endfunction
    function [31:0] gather_read;
        input [31:0] old_value, lanes;
        input [2:0] count, width;
        input [1:0] address_low;
        integer j, offset, transfer;
        reg [31:0] value;
        reg [7:0] byte_value;
        begin
            offset = width == 1 ? 0 : width == 2 ? address_low[0] : address_low;
            transfer = amount(count,width,address_low);
            value = old_value;
            for (j=0;j<4;j=j+1) begin
                if (j < transfer) begin
                    byte_value = (lanes >> ((3-offset-j)*8)) & 8'hff;
                    value = (value << 8) | {24'b0,byte_value};
                end
            end
            gather_read = value;
        end
    endfunction

    // Close at the prescribed falling edge. Error precedence remains valid
    // through this edge: late BERR must never publish successful read data.
    task finish_subcycle;
        input sync_termination;
        reg [2:0] final_result, transferred, final_port_bytes;
        reg [7:0] final_reason;
        reg [31:0] combined;
        reg use_autovector, use_spurious;
        begin
            final_result = pending_result;
            final_reason = pending_reason;
            // DSACK assertion skew is allowed (7ns for25MHz MC68030). The
            // first asserted bit detects ACK; the full width code is decoded
            // at the closing edge after the settling interval, not that first
            // detection edge. Board top additionally synchronizes/guards it.
            if(sync_termination) final_port_bytes=4;
            else case(bus_dsack_n)
                2'b10:final_port_bytes=1;
                2'b01:final_port_bytes=2;
                2'b00:final_port_bytes=4;
                default:final_port_bytes=0;
            endcase
            use_autovector = 1'b0;
            use_spurious = 1'b0;
            if (!bus_berr_n || pending_result == BERR) begin
                if (halt_seen || !bus_halt_n) begin
                    final_result=ENGINE; final_reason=E_RETRY;
                end else if (iack_cycle) begin
                    // A genuine bus-error IACK response selects vector 24.
                    // BERR+HALT above remains an unsupported retry, not OK.
                    final_result=OK; final_reason=E_NONE; use_spurious=1'b1;
                end else begin
                    final_result=BERR; final_reason=E_BERR;
                end
            end else if (!bus_avec_n || iack_autovector) begin
                if (!iack_cycle) begin final_result=ENGINE; final_reason=E_AVEC; end
                else if (bus_dsack_n!=2'b11 || !bus_sterm_n) begin
                    final_result=ENGINE; final_reason=E_COMBINED;
                end else if (halt_seen || !bus_halt_n) begin
                    final_result=ENGINE; final_reason=E_HALT;
                end else if (pending_result==OK) begin
                    final_result=OK; final_reason=E_NONE; use_autovector=1'b1;
                end
            end else if ((sync_termination && bus_dsack_n != 2'b11) ||
                         (!sync_termination && !bus_sterm_n)) begin
                final_result=ENGINE; final_reason=E_COMBINED;
            end else if (halt_seen || !bus_halt_n) begin
                final_result=ENGINE; final_reason=E_HALT;
            end
            if(final_result==OK && !use_autovector && !use_spurious && final_port_bytes==0) begin
                final_result=ENGINE;final_reason=E_COMBINED;
            end
            bus_as_n <= 1'b1;
            bus_ds_n <= 1'b1;
            completed_subcycles <= completed_subcycles + 1'b1;
            pending_result <= final_result;
            pending_reason <= final_reason;
            more_beats <= 1'b0;
            if (final_result == OK && iack_cycle) begin
                completed_bytes <= 3'd1;
                // IACK lane selection is the least-significant byte OF THE
                // RESPONDING PORT, independent of address A1:A0 (Fig 7-44).
                if (use_spurious) accumulator <= 32'd24;
                else if (use_autovector) accumulator <= 32'd24 + {29'd0,bus_address[3:1]};
                else case(final_port_bytes)
                    1: accumulator <= {24'd0,bus_rdata[31:24]};
                    2: accumulator <= {24'd0,bus_rdata[23:16]};
                    4: accumulator <= {24'd0,bus_rdata[7:0]};
                    default: begin
                        pending_result<=ENGINE; pending_reason<=E_COMBINED;
                        completed_bytes<=0;
                    end
                endcase
            end else if (final_result == OK && tas_cycle) begin
                if (!tas_write_phase) begin
                    // Byte operand follows the ordinary responder-width lane map.
                    combined = gather_read(32'd0,bus_rdata,3'd1,final_port_bytes,bus_address[1:0]);
                    accumulator <= combined;
                    payload <= combined | 32'h00000080;
                    next_address <= bus_address;
                    next_remaining <= 3'd1;
                    more_beats <= 1'b1;
                    // Do not change R/W until response withdrawal / turnaround.
                end else completed_bytes <= 3'd1;
            end else if (final_result == OK) begin
                transferred = amount(remaining,final_port_bytes,bus_address[1:0]);
                combined = gather_read(accumulator,bus_rdata,remaining,final_port_bytes,bus_address[1:0]);
                if (bus_read) accumulator <= combined;
                completed_bytes <= completed_bytes + transferred;
                if (remaining > transferred) begin
                    more_beats <= 1'b1;
                    next_address <= bus_address + {29'b0,transferred};
                    next_remaining <= remaining - transferred;
                end
            end
            state <= HOLD;
        end
    endtask

    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            state<=IDLE; done<=0; result<=0; rdata<=0; active<=0;
            sticky_fault<=0; error_reason<=0; completed_bytes<=0; completed_subcycles<=0;
            remaining<=0; payload<=0; accumulator<=0; next_address<=0;
            next_remaining<=0; port_bytes<=0; pending_result<=OK; pending_reason<=0;
            more_beats<=0; halt_seen<=0; latched_slot<=0; latched_sequence<=0;
            iack_cycle<=0; iack_autovector<=0; tas_cycle<=0; tas_write_phase<=0; tas_lock<=0;
            bus_address<=0; bus_fc<=0; bus_read<=1; bus_as_n<=1; bus_ds_n<=1;
            bus_addr_oe<=0; bus_data_oe<=0; bus_ctrl_oe<=0;
        end else begin
            done <= 1'b0;
            if (active && (phase_rise || phase_fall) && !bus_halt_n)
                halt_seen <= 1'b1;
            // Physical reset is a specified abort. All other supported bus
            // errors finish a bus cycle on a phase edge before releasing OEs.
            if (active && !bus_reset_n && state != RELEASE && state != COMPLETE) begin
                pending_result<=RESET; pending_reason<=E_RESET; more_beats<=0;
                bus_as_n<=1; bus_ds_n<=1;
                bus_addr_oe<=0; bus_data_oe<=0; bus_ctrl_oe<=0;
                tas_lock<=0; state<=RELEASE;
            end else if (active && phase_rise && phase_fall &&
                         state != RELEASE && state != COMPLETE) begin
                pending_result<=ENGINE; pending_reason<=E_PHASE; more_beats<=0;
                bus_as_n<=1; bus_ds_n<=1;
                bus_addr_oe<=0; bus_data_oe<=0; bus_ctrl_oe<=0;
                tas_lock<=0; state<=RELEASE;
            end else begin
                case (state)
                    IDLE: begin
                        if (req_valid && req_ready) begin
                            active<=1; accumulator<=0; rdata<=0; result<=0;
                            completed_bytes<=0; completed_subcycles<=0;
                            payload<=req_wdata; remaining<=request_bytes;
                            bus_address<=req_address; bus_read<=req_read; bus_fc<=req_fc;
                            latched_slot<=req_slot; latched_sequence<=req_sequence;
                            halt_seen<=0; more_beats<=0; pending_result<=OK; pending_reason<=E_NONE;
                            iack_cycle<=request_iack; iack_autovector<=0;
                            tas_cycle<=request_tas; tas_write_phase<=0; tas_lock<=0;
                            if (req_size == 2'b10) begin
                                pending_result<=ENGINE; pending_reason<=E_SIZE; state<=RELEASE;
                            end else if ((req_iack && !request_iack) || (req_tas && !request_tas) ||
                                         !(req_fc==1 || req_fc==2 || req_fc==5 || req_fc==6 || request_iack)) begin
                                pending_result<=ENGINE; pending_reason<=E_FC; state<=RELEASE;
                            end else if (request_last[32]) begin
                                pending_result<=ENGINE; pending_reason<=E_WRAP; state<=RELEASE;
                            end else state<=WAIT_S0;
                        end
                    end
                    WAIT_S0: begin
                        if (phase_rise) begin
                            if (!bus_halt_n || halt_seen) begin
                                pending_result<=ENGINE; pending_reason<=E_HALT; state<=RELEASE;
                            end else if (idle_response && pad_cycle_ready) begin
                                bus_addr_oe<=1; bus_ctrl_oe<=1; bus_data_oe<=0;
                                if(tas_cycle) tas_lock<=1;
                                bus_as_n<=1; bus_ds_n<=1; state<=S0;
                            end
                        end
                    end
                    S0: if (phase_fall) begin
                        bus_as_n<=0;
                        bus_ds_n<=!bus_read;
                        state<=S1;
                    end
                    S1: if (phase_rise) begin
                        bus_data_oe<=!bus_read;
                        if (!bus_sterm_n) begin
                            port_bytes<=4;
                            if (bus_dsack_n != 2'b11) begin
                                pending_result<=ENGINE; pending_reason<=E_COMBINED;
                            end
                            state<=ACK_SYNC;
                        end else state<=WAIT_ACK;
                    end
                    WAIT_ACK: begin
                        if (phase_rise && !bus_sterm_n) begin
                            port_bytes<=4;
                            if (bus_dsack_n != 2'b11) begin
                                pending_result<=ENGINE; pending_reason<=E_COMBINED;
                            end
                            state<=ACK_SYNC;
                        end else if (phase_fall) begin
                            if (!bus_read) bus_ds_n<=0;
                            if (!bus_berr_n) begin
                                pending_result<=BERR; pending_reason<=E_BERR;
                                port_bytes<=0; state<=ACK_ASYNC;
                            end else if (!bus_avec_n) begin
                                if (iack_cycle && bus_dsack_n==2'b11 && bus_sterm_n) begin
                                    iack_autovector<=1; pending_result<=OK; pending_reason<=E_NONE;
                                end else begin
                                    pending_result<=ENGINE;
                                    pending_reason<=iack_cycle ? E_COMBINED : E_AVEC;
                                end
                                port_bytes<=0; state<=ACK_ASYNC;
                            end else if (bus_dsack_n != 2'b11) begin
                                case (bus_dsack_n)
                                    2'b10: port_bytes<=1;
                                    2'b01: port_bytes<=2;
                                    2'b00: port_bytes<=4;
                                    default: port_bytes<=0;
                                endcase
                                if (!bus_sterm_n) begin
                                    pending_result<=ENGINE; pending_reason<=E_COMBINED;
                                end
                                state<=ACK_ASYNC;
                            end
                        end
                    end
                    ACK_ASYNC: begin
                        if (phase_rise && !bus_sterm_n) begin
                            pending_result<=ENGINE; pending_reason<=E_COMBINED;
                        end
                        if (phase_fall) finish_subcycle(1'b0);
                    end
                    ACK_SYNC: if (phase_fall) finish_subcycle(1'b1);
                    HOLD: if (phase_rise) begin
                        // Hold address/data/control for the final half cycle.
                        // No other descriptor can enter during split transfers.
                        bus_data_oe<=0;
                        if (more_beats) begin
                            bus_addr_oe<=0; bus_ctrl_oe<=0;
                            state<=NEXT_BEAT;
                        end else begin
                            bus_addr_oe<=0; bus_ctrl_oe<=0; tas_lock<=0;
                            state<=RELEASE;
                        end
                    end
                    NEXT_BEAT: begin
                        if (phase_rise) begin
                            if (!bus_halt_n || halt_seen) begin
                                pending_result<=ENGINE; pending_reason<=E_HALT;
                                more_beats<=0; state<=RELEASE;
                            end else if (idle_response) begin
                                // Publish next descriptor while all CPU banks
                                // are released; DA/latch adapter must prepare it.
                                bus_address<=next_address; remaining<=next_remaining;
                                if(tas_cycle) begin bus_read<=0; tas_write_phase<=1; end
                                bus_addr_oe<=0; bus_ctrl_oe<=0; bus_data_oe<=0;
                                state<=PREPARE_BEAT;
                            end
                        end
                    end
                    PREPARE_BEAT: begin
                        if (phase_rise) begin
                            if (!bus_halt_n || halt_seen) begin
                                pending_result<=ENGINE; pending_reason<=E_HALT;
                                more_beats<=0; state<=RELEASE;
                            end else if (idle_response && pad_cycle_ready) begin
                                bus_addr_oe<=1; bus_ctrl_oe<=1; bus_data_oe<=0;
                                if(tas_cycle) tas_lock<=1;
                                bus_as_n<=1; bus_ds_n<=1; state<=S0;
                            end
                        end
                    end
                    RELEASE: begin
                        tas_lock<=0;
                        bus_as_n<=1; bus_ds_n<=1;
                        bus_addr_oe<=0; bus_data_oe<=0; bus_ctrl_oe<=0;
                        state<=COMPLETE;
                    end
                    COMPLETE: begin
                        done<=1; active<=0; result<=pending_result;
                        error_reason<=pending_reason;
                        rdata<=pending_result==OK && (bus_read || tas_cycle) ? accumulator : 32'd0;
                        if (pending_result != OK) sticky_fault<=1;
                        state<=IDLE;
                    end
                    default: begin
                        pending_result<=ENGINE; pending_reason<=E_PHASE;
                        bus_as_n<=1; bus_ds_n<=1;
                        bus_addr_oe<=0; bus_data_oe<=0; bus_ctrl_oe<=0;
                        state<=RELEASE;
                    end
                endcase
            end
        end
    end
endmodule
`default_nettype wire
