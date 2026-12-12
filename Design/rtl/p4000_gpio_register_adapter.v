// Pistorm4000 V146 — candidate GPIO register adapter, not qualified hardware.
// Independent implementation of the observed PiStorm32-Lite strobe convention.
// PI_WR falls for writes. PI_RD is active low. GPIO read-data OE is active high.
//
// BUNDLED-DATA CONTRACT (mandatory; this is not a generic CDC solution):
//  * after reset, both strobes high for >=4 clk periods before the first write;
//  * PI_A and PI_D_IN stable >=4 clk periods before PI_WR falls;
//  * PI_WR low for >=4 clk periods; PI_RD stays high throughout a write;
//  * keep PI_A and PI_D_IN unchanged through PI_WR rise plus >=4 clk periods;
//  * allow >=4 clk periods for a read address/page update to settle before sample;
//  * all asynchronous setup/hold, reset release, routing and GPIO timing still
//    need device-specific CDC/STA and physical RPi 3A+ measurements.
// The two WR synchronizer stages do NOT synchronize the multi-bit data bundle.
// The bundle is latched when the synchronized falling edge is recognized, and
// presented with one registered reg_wr pulse to a synchronous register core.
//
// A sampled RD=WR=0 collision latches io_fault and suppresses further writes
// until reset. Reads remain available for diagnosis. OE is immediately disabled
// for both strobes low, independently of the sampled collision detector.
// No guarantee is made for sub-cycle glitches outside the timing contract.
// A collision after an already accepted write cannot roll that write back.
`timescale 1ns/1ps
module p4000_gpio_register_adapter (
    input  wire        clk,
    input  wire        reset_n,
    input  wire [2:0]  PI_A,
    input  wire [15:0] PI_D_IN,
    output wire [15:0] PI_D_OUT,
    output wire [15:0] PI_D_OE,
    input  wire        PI_WR,
    input  wire        PI_RD,
    output reg         reg_wr,
    output wire [2:0]  reg_addr,
    output reg  [15:0] reg_wdata,
    input  wire [15:0] reg_rdata,
    output reg         io_fault
);

    (* async_reg = "true" *) reg wr_meta;
    (* async_reg = "true" *) reg wr_sync;
    (* async_reg = "true" *) reg rd_meta;
    (* async_reg = "true" *) reg rd_sync;
    reg wr_previous;
    reg [2:0] write_addr;
    reg [2:0] idle_count;
    reg write_armed;

    wire falling_write = wr_previous && !wr_sync;
    wire sampled_collision = (!PI_WR && !PI_RD) || (!wr_sync && !rd_sync);
    wire idle_observed = PI_WR && PI_RD && wr_meta && wr_sync && rd_meta && rd_sync;

    // During the full write pulse, the core sees a latched address. Otherwise
    // PI_A selects the combinational read register, as in the original bus.
    assign reg_addr = reg_wr ? write_addr : PI_A;
    assign PI_D_OUT = reg_rdata;
    assign PI_D_OE = {16{reset_n && !PI_RD && PI_WR}};

    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            wr_meta <= 1'b1;
            wr_sync <= 1'b1;
            rd_meta <= 1'b1;
            rd_sync <= 1'b1;
            wr_previous <= 1'b1;
            write_addr <= 3'd0;
            reg_wdata <= 16'd0;
            reg_wr <= 1'b0;
            io_fault <= 1'b0;
            idle_count <= 3'd0;
            write_armed <= 1'b0;
        end else begin
            wr_meta <= PI_WR;
            wr_sync <= wr_meta;
            rd_meta <= PI_RD;
            rd_sync <= rd_meta;
            wr_previous <= wr_sync;
            reg_wr <= 1'b0;

            // Do not fabricate a falling edge if reset is released while WR is
            // already low. Explicit observed idle is required before arming.
            if (!write_armed) begin
                if (idle_observed) begin
                    if (idle_count == 3'd3)
                        write_armed <= 1'b1;
                    else
                        idle_count <= idle_count + 3'd1;
                end else begin
                    idle_count <= 3'd0;
                end
            end

            if (sampled_collision) begin
                io_fault <= 1'b1;
            end else if (falling_write && write_armed && !io_fault) begin
                if (rd_sync && rd_meta && PI_RD) begin
                    write_addr <= PI_A;
                    reg_wdata <= PI_D_IN;
                    reg_wr <= 1'b1;
                end else begin
                    // Read was observed during the write capture window.
                    io_fault <= 1'b1;
                end
            end
        end
    end
endmodule
