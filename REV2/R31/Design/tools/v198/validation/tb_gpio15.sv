`timescale 1ns/1ps

module tb_gpio15 #(parameter FULL_BUS = 0);
    reg clk = 0, reset_n = 0, rd_n = 1, wr_n = 1, host_drives = 0;
    reg [2:0] address = 0;
    reg [15:0] host_data = 0;
    wire [15:0] out_data, output_enable;
    tri [15:0] bus;
    wire armed, fatal, io_fault;
    integer readbacks = 0;

    always #5 clk = !clk;
    assign bus = host_drives ? host_data : 16'hzzzz;
    for (genvar pin = 0; pin < 16; pin = pin + 1) begin
        assign bus[pin] = output_enable[pin] ? out_data[pin] : 1'bz;
    end

    p4000_frontend_candidate frontend (
        .clk(clk), .reset_n(reset_n), .PI_A(address), .PI_D_IN(bus),
        .PI_D_OUT(out_data), .PI_D_OE(output_enable), .PI_WR(wr_n), .PI_RD(rd_n),
        .commissioning_enable(1'b1), .hold_req_async(1'b0), .new_cycle_permit_async(1'b1),
        .addr_outputs_off(1'b1), .data_outputs_off(1'b1), .control_outputs_off(1'b1),
        .engine_req_ready(1'b0), .engine_done(1'b0), .engine_result(3'b0),
        .engine_rdata(32'b0), .armed(armed), .fatal(fatal), .io_fault(io_fault)
    );

    task ticks(input integer count);
        repeat (count) @(negedge clk);
    endtask

    task write_register(input [2:0] index, input [15:0] value);
        begin
            address = index;
            host_data = value;
            host_drives = 1;
            ticks(6);
            wr_n = 0;
            ticks(6);
            if (output_enable !== 0 || bus !== value) $fatal(1, "Host write contention");
            wr_n = 1;
            ticks(6);
            host_drives = 0;
            #1;
            if (bus !== 16'hzzzz) $fatal(1, "Pi data bus not released after write");
        end
    endtask

    task read_address(input [15:0] expected);
        begin
            address = 3'd2;
            rd_n = 0;
            ticks(6);
            if (output_enable !== 16'hffff || bus !== expected)
                $fatal(1, "Address readback: got %h expected %h", bus, expected);
            rd_n = 1;
            ticks(2);
            if (output_enable !== 0 || bus !== 16'hzzzz) $fatal(1, "Pi data bus not released after read");
            readbacks = readbacks + 1;
        end
    endtask

    task check_pair(input [15:0] pattern, input [15:0] mask);
        begin
            reset_n = 0;
            ticks(6);
            reset_n = 1;
            ticks(12);
            write_register(7, 16'ha101);
            if (armed !== 1'b1) $fatal(1, "Register interface did not arm");
            write_register(5, 0);
            write_register(2, pattern);
            write_register(5, 1);
            write_register(2, pattern ^ mask);
            read_address(pattern ^ mask);
            write_register(5, 0);
            read_address(pattern);
            if (fatal !== 0 || io_fault !== 0) $fatal(1, "Unexpected frontend fault");
        end
    endtask

    initial begin
        if (FULL_BUS) begin
            for (integer bit_index = 0; bit_index < 16; bit_index = bit_index + 1)
                check_pair(16'h0001 << bit_index, 16'hffff);
            if (readbacks != 32) $fatal(1, "Incomplete 16-bit bus coverage");
            $display("PI_DATA_PASS bits=16 walking_one=16 walking_zero=16 writes=32 readbacks=32");
        end else begin
            check_pair(16'h0000, 16'h0080);
            check_pair(16'hffff, 16'h0080);
            if (readbacks != 4) $fatal(1, "Incomplete GPIO15 coverage");
            $display("GPIO15_PASS slot_address_writes=4 readbacks=4 bit=7");
        end
        $finish;
    end
    initial begin #100000; $fatal(1, "Timeout"); end
endmodule
