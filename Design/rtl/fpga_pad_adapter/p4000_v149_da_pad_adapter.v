// SPDX-License-Identifier: MIT
// Pistorm4000 V149 DA/latch candidate. Default disabled. HOLD.
// Logical Efinix I/O contract only: no PLL/peripheral project, fit or bitstream.
// DA vector indices are PCB P32SRC_DA names, not KEL data/address bit numbers.
// The separate A and D permutations are rechecked against the supplied netlist.
//
// All preparation occurs with AS/DS inactive. The engine cannot enter S0 until
// cycle_ready. No CPUCLK phase is masked during an admitted physical subcycle.
// Internal DA write drive may be prepared early while CBTD is disconnected;
// DATA_REQUEST_N then connects BOTH read and write transfers. It is never the
// inverse of the engine's write-only bus_data_oe.
//
// RELEASE_TICKS / CONNECT_TICKS are an explicit UNQUALIFIED timing contract.
// They must cover FPGA I/O, CPLD combinational delay, NMOS/pull-up switching,
// buffer propagation, skew and PCB margins at the fastest fabric clock.
// outputs_released is a settled-command certificate, NOT feedback from /OE:
// the present PCB has no physical /OE readback into the FPGA. Digital tests
// check the certificate against a bounded external gate model only.
`timescale 1ns/1ps
`default_nettype none
module p4000_v149_da_pad_adapter #(
    parameter ENABLE_ADAPTER = 1'b0,
    parameter integer SETUP_TICKS = 2,
    parameter integer LE_HIGH_TICKS = 2,
    parameter integer HOLD_TICKS = 2,
    parameter integer TURN_TICKS = 2,
    parameter integer CONNECT_TICKS = 4,
    parameter integer RELEASE_TICKS = 4
) (
    input wire clk, input wire reset_n,
    input wire prepare, input wire cycle_drive,
    input wire control_hold, // V198 admitted TAS: retain address + CTRL banks across read/write gap
    input wire [31:0] engine_address, input wire [31:0] engine_wdata,
    input wire engine_read,
    input wire [31:0] DA_IN,
    output wire [31:0] DA_OUT, output wire [31:0] DA_OE,
    output wire [31:0] engine_rdata,
    output wire ADDR_LE,
    output wire ADDR_REQUEST_N, output wire DATA_REQUEST_N,
    output wire CTRL_REQUEST_N, output wire CTRL_PAD_OE,
    output wire cycle_ready, output wire outputs_released,
    output wire busy, output wire [3:0] debug_state
);
    localparam [3:0] OFF=0, ISOLATE=1, ADDRESS_SETUP=2, LATCH_OPEN=3,
                     ADDRESS_HOLD=4, TURNAROUND=5, DATA_SETUP=6,
                     CONNECT=7, READY=8, ACTIVE=9, RELEASE=10;
    reg [3:0] state;
    reg [15:0] count;
    reg [15:0] control_release_count;
    reg [31:0] address_q, write_q;
    reg read_q;
    wire live = ENABLE_ADAPTER && reset_n;
    // Physical strobes cannot be decoded from the live binary state vector.
    // The CONNECT -> READY transition changes four state bits while DA can
    // carry write data. Register the latch and bus-drive controls together
    // with the destination phase. PLL/power reset asynchronously clears them.
    (* keep = "true" *) reg latch_open_q, address_source_q, da_drive_q, banks_on_q;
    task enter_phase;
        input [3:0] phase;
        reg select_address, select_data;
        begin
            state <= phase;
            select_address = phase==ADDRESS_SETUP || phase==LATCH_OPEN || phase==ADDRESS_HOLD;
            select_data = phase==DATA_SETUP || phase==CONNECT || phase==READY || phase==ACTIVE;
            latch_open_q <= phase==LATCH_OPEN;
            address_source_q <= select_address;
            da_drive_q <= select_address || (select_data && !read_q);
            banks_on_q <= phase==CONNECT || phase==READY || phase==ACTIVE;
        end
    endtask

    // The implementation uses a 16-bit counter. Zero cannot represent a
    // phase, and values above 65535 cannot be reached. Reject such instances
    // explicitly in simulation; legal hardware parameters require the same
    // static constraint in the final vendor project.
    // synthesis translate_off
    initial begin
        if(SETUP_TICKS<1 || SETUP_TICKS>65535 || LE_HIGH_TICKS<1 || LE_HIGH_TICKS>65535 ||
           HOLD_TICKS<1 || HOLD_TICKS>65535 || TURN_TICKS<1 || TURN_TICKS>65535 ||
           CONNECT_TICKS<1 || CONNECT_TICKS>65535 || RELEASE_TICKS<1 || RELEASE_TICKS>65535)
            $fatal(1,"V149 pad timing parameters must be in 1..65535");
    end
    // synthesis translate_on

    function [31:0] address_to_da;
        input [31:0] value;
        begin
            address_to_da[10] = value[0];
            address_to_da[3] = value[1];
            address_to_da[28] = value[2];
            address_to_da[25] = value[3];
            address_to_da[18] = value[4];
            address_to_da[15] = value[5];
            address_to_da[5] = value[6];
            address_to_da[8] = value[7];
            address_to_da[11] = value[8];
            address_to_da[2] = value[9];
            address_to_da[29] = value[10];
            address_to_da[24] = value[11];
            address_to_da[19] = value[12];
            address_to_da[14] = value[13];
            address_to_da[4] = value[14];
            address_to_da[9] = value[15];
            address_to_da[1] = value[16];
            address_to_da[6] = value[17];
            address_to_da[16] = value[18];
            address_to_da[26] = value[19];
            address_to_da[12] = value[20];
            address_to_da[21] = value[21];
            address_to_da[22] = value[22];
            address_to_da[30] = value[23];
            address_to_da[0] = value[24];
            address_to_da[7] = value[25];
            address_to_da[17] = value[26];
            address_to_da[27] = value[27];
            address_to_da[13] = value[28];
            address_to_da[20] = value[29];
            address_to_da[23] = value[30];
            address_to_da[31] = value[31];
        end
    endfunction

    function [31:0] data_to_da;
        input [31:0] value;
        begin
            data_to_da[6] = value[0];
            data_to_da[4] = value[1];
            data_to_da[2] = value[2];
            data_to_da[0] = value[3];
            data_to_da[9] = value[4];
            data_to_da[11] = value[5];
            data_to_da[13] = value[6];
            data_to_da[15] = value[7];
            data_to_da[23] = value[8];
            data_to_da[21] = value[9];
            data_to_da[19] = value[10];
            data_to_da[17] = value[11];
            data_to_da[24] = value[12];
            data_to_da[26] = value[13];
            data_to_da[28] = value[14];
            data_to_da[30] = value[15];
            data_to_da[7] = value[16];
            data_to_da[5] = value[17];
            data_to_da[3] = value[18];
            data_to_da[1] = value[19];
            data_to_da[8] = value[20];
            data_to_da[10] = value[21];
            data_to_da[12] = value[22];
            data_to_da[14] = value[23];
            data_to_da[22] = value[24];
            data_to_da[20] = value[25];
            data_to_da[18] = value[26];
            data_to_da[16] = value[27];
            data_to_da[25] = value[28];
            data_to_da[27] = value[29];
            data_to_da[29] = value[30];
            data_to_da[31] = value[31];
        end
    endfunction

    function [31:0] da_to_data;
        input [31:0] value;
        begin
            da_to_data[0] = value[6];
            da_to_data[1] = value[4];
            da_to_data[2] = value[2];
            da_to_data[3] = value[0];
            da_to_data[4] = value[9];
            da_to_data[5] = value[11];
            da_to_data[6] = value[13];
            da_to_data[7] = value[15];
            da_to_data[8] = value[23];
            da_to_data[9] = value[21];
            da_to_data[10] = value[19];
            da_to_data[11] = value[17];
            da_to_data[12] = value[24];
            da_to_data[13] = value[26];
            da_to_data[14] = value[28];
            da_to_data[15] = value[30];
            da_to_data[16] = value[7];
            da_to_data[17] = value[5];
            da_to_data[18] = value[3];
            da_to_data[19] = value[1];
            da_to_data[20] = value[8];
            da_to_data[21] = value[10];
            da_to_data[22] = value[12];
            da_to_data[23] = value[14];
            da_to_data[24] = value[22];
            da_to_data[25] = value[20];
            da_to_data[26] = value[18];
            da_to_data[27] = value[16];
            da_to_data[28] = value[25];
            da_to_data[29] = value[27];
            da_to_data[30] = value[29];
            da_to_data[31] = value[31];
        end
    endfunction


    assign DA_OUT = address_source_q ? address_to_da(address_q) : data_to_da(write_q);
    assign DA_OE = {32{ENABLE_ADAPTER && da_drive_q}};
    assign engine_rdata = da_to_data(DA_IN);
    assign ADDR_LE = ENABLE_ADAPTER && latch_open_q;
    assign ADDR_REQUEST_N = !(live && (banks_on_q || control_hold));
    assign DATA_REQUEST_N = !(live && banks_on_q);
    assign CTRL_REQUEST_N = !(live && (banks_on_q || control_hold));
    assign CTRL_PAD_OE = live && (banks_on_q || control_hold);
    assign cycle_ready = live && state==READY && prepare;
    assign outputs_released = reset_n && !control_hold && state==OFF &&
        count>=RELEASE_TICKS && control_release_count>=RELEASE_TICKS;
    assign busy = state!=OFF || !outputs_released;
    assign debug_state = state;

    // A TAS may abort while DATA is already OFF but CTRL/address are held.
    // Their release certificate must still wait a NEW full settling interval.
    always @(posedge clk or negedge reset_n) begin
        if(!reset_n) control_release_count<=0;
        else if(control_hold) control_release_count<=0;
        else if(control_release_count<RELEASE_TICKS)
            control_release_count<=control_release_count+1'b1;
    end

    always @(posedge clk or negedge reset_n) begin
        if(!reset_n) begin
            state<=OFF; count<=0; address_q<=0; write_q<=0; read_q<=1;
            latch_open_q<=0; address_source_q<=0; da_drive_q<=0; banks_on_q<=0;
        end else begin
            // An engine abort during preparation must not leave latched bank
            // enables active. A live cycle ends only when its drive drops.
            if(state!=OFF && state!=RELEASE && state!=ACTIVE &&
               !prepare && !cycle_drive) begin enter_phase(RELEASE); count<=0; end
            else case(state)
                OFF: begin
                    if(count<RELEASE_TICKS) count<=count+1'b1;
                    else if(ENABLE_ADAPTER && prepare) begin
                        address_q<=engine_address; write_q<=engine_wdata; read_q<=engine_read;
                        // Same-address TAS continuation retains the closed address
                        // latch and bank. Only DA data turnaround is required.
                        enter_phase(control_hold ? TURNAROUND : ISOLATE); count<=0;
                    end
                end
                ISOLATE: begin
                    if(count==RELEASE_TICKS-1) begin enter_phase(ADDRESS_SETUP); count<=0; end
                    else count<=count+1'b1;
                end
                ADDRESS_SETUP: begin
                    if(count==SETUP_TICKS-1) begin enter_phase(LATCH_OPEN); count<=0; end
                    else count<=count+1'b1;
                end
                LATCH_OPEN: begin
                    if(count==LE_HIGH_TICKS-1) begin enter_phase(ADDRESS_HOLD); count<=0; end
                    else count<=count+1'b1;
                end
                ADDRESS_HOLD: begin
                    if(count==HOLD_TICKS-1) begin enter_phase(TURNAROUND); count<=0; end
                    else count<=count+1'b1;
                end
                TURNAROUND: begin
                    if(count==TURN_TICKS-1) begin enter_phase(DATA_SETUP); count<=0; end
                    else count<=count+1'b1;
                end
                DATA_SETUP: begin
                    if(count==SETUP_TICKS-1) begin enter_phase(CONNECT); count<=0; end
                    else count<=count+1'b1;
                end
                CONNECT: begin
                    if(count==CONNECT_TICKS-1) begin enter_phase(READY); count<=0; end
                    else count<=count+1'b1;
                end
                READY: if(cycle_drive) begin enter_phase(ACTIVE); count<=0; end
                ACTIVE: if(!cycle_drive) begin enter_phase(RELEASE); count<=0; end
                RELEASE: begin
                    if(count==RELEASE_TICKS-1) begin enter_phase(OFF); count<=RELEASE_TICKS; end
                    else count<=count+1'b1;
                end
                default: begin enter_phase(OFF); count<=0; end
            endcase
        end
    end
endmodule
`default_nettype wire
