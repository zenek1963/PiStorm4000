`timescale 1ns/1ps
module tb_addr_le;
    reg clk = 0, reset_n = 1, prepare = 0, cycle_drive = 0, read_cycle = 0;
    reg [31:0] address, write_data;
    wire le, ready, released;
    wire [31:0] da, da_oe;
    reg [31:0] latched;
    integer pulses = 0, cycles = 0;
    always #5 clk = !clk;

    p4000_v149_da_pad_adapter #(.ENABLE_ADAPTER(1'b1)) adapter (
        .clk(clk), .reset_n(reset_n), .prepare(prepare), .cycle_drive(cycle_drive),
        .control_hold(1'b0), .engine_address(address), .engine_wdata(write_data),
        .engine_read(read_cycle), .DA_IN(32'b0), .DA_OUT(da), .DA_OE(da_oe),
        .ADDR_LE(le), .cycle_ready(ready), .outputs_released(released)
    );

    // Four transparent 8-bit latches share LE. DA bits follow the board map.
    always @(le or da) if (le) latched = da;
    always @(posedge le) pulses = pulses + 1;

    task transfer(input bit reading, input [31:0] addr, input [31:0] expected_da);
        integer start_count, high_ticks;
        begin
            wait (released === 1'b1);
            @(negedge clk);
            start_count = pulses;
            read_cycle = reading;
            address = addr;
            write_data = 32'hffffffff;
            prepare = 1;
            wait (da_oe === 32'hffffffff);
            #1;
            if (le !== 0 || da !== expected_da) $fatal(1, "Address setup");
            wait (le === 1'b1);
            high_ticks = 0;
            while (le) begin
                @(negedge clk);
                if (le) begin
                    high_ticks = high_ticks + 1;
                    if (da_oe !== 32'hffffffff || da !== expected_da || latched !== expected_da)
                        $fatal(1, "Address while latch is open");
                end
            end
            if (high_ticks != 2 || da !== expected_da || da_oe !== 32'hffffffff)
                $fatal(1, "LE width or address hold");
            wait (ready === 1'b1);
            @(negedge clk);
            cycle_drive = 1;
            repeat (3) begin
                @(negedge clk);
                if (le !== 0 || latched !== expected_da || da_oe !== {32{!reading}})
                    $fatal(1, "Latched address or DA direction in data phase");
                if (!reading && da !== 32'hffffffff) $fatal(1, "Write data");
            end
            prepare = 0;
            cycle_drive = 0;
            wait (released === 1'b1);
            if (le !== 0 || pulses != start_count + 1 || latched !== expected_da)
                $fatal(1, "Address did not remain latched or extra LE edge");
            cycles = cycles + 1;
        end
    endtask
    initial begin
        #1; reset_n = 0;
        #2;
        if (le !== 0 || da_oe !== 0) $fatal(1, "LE or DA active in reset");
        @(negedge clk); reset_n = 1;
        // Expected DA patterns from the CN651-to-FPGA pin table in Verification/KEL.
        for (integer mode = 0; mode < 2; mode = mode + 1) begin
            transfer(mode[0], 32'h1234cafe, 32'h0f4364f9);
            transfer(mode[0], 32'hfedcba98, 32'hfaf1e798);
            transfer(mode[0], 32'h55aa0ff0, 32'h4c679d2c);
            transfer(mode[0], 32'h80402010, 32'h90010200);
        end
        if (pulses != 8 || cycles != 8) $fatal(1, "Incomplete coverage");
        $display("ADDR_LE_PASS writes=4 reads=4 pulses=%0d", pulses);
        $finish;
    end
    initial begin #20000; $fatal(1, "Timeout"); end
endmodule
