`timescale 1ns/1ps
module tb_addr_le #(parameter TEST_U10 = 0, parameter TEST_U9 = 0, parameter TEST_U8 = 0);
    reg clk = 0, reset_n = 1, prepare = 0, cycle_drive = 0, read_cycle = 0;
    reg [31:0] address, write_data, external_data;
    wire [31:0] readback;
    wire data_disconnect;
    wire [31:0] pins;
    wire le, ready, released;
    wire [31:0] da, da_oe;
    reg [31:0] latched;
    // Drive the shared pins through the FPGA OE or the external read-data switch.
    for (genvar pin = 0; pin < 32; pin = pin + 1) begin
        assign pins[pin] = da_oe[pin] ? da[pin] : 1'bz;
        assign pins[pin] = (read_cycle && !data_disconnect) ? external_data[pin] : 1'bz;
    end
    integer pulses = 0, cycles = 0;
    always #5 clk = !clk;

    p4000_v149_da_pad_adapter #(.ENABLE_ADAPTER(1'b1)) adapter (
        .clk(clk), .reset_n(reset_n), .prepare(prepare), .cycle_drive(cycle_drive),
        .control_hold(1'b0), .engine_address(address), .engine_wdata(write_data),
        .engine_read(read_cycle), .DA_IN(pins), .engine_rdata(readback), .DATA_REQUEST_N(data_disconnect), .DA_OUT(da), .DA_OE(da_oe),
        .ADDR_LE(le), .cycle_ready(ready), .outputs_released(released)
    );

    // Four transparent 8-bit latches share LE. DA bits follow the board map.
    always @(*) if (le) latched = pins;
    always @(posedge le) pulses = pulses + 1;

    task transfer(input bit reading, input [31:0] addr, input [31:0] expected_da, input [31:0] payload);
        integer start_count, high_ticks;
        begin
            wait (released === 1'b1);
            @(negedge clk);
            start_count = pulses;
            read_cycle = reading;
            address = addr;
            write_data = payload;
            external_data = payload;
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
                if (data_disconnect || pins !== payload || (reading && readback !== payload))
                    $fatal(1, "Shared data pins, switch enable or readback");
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
        if (TEST_U8) begin : u8_address_bank
            // Rev.B A19..A12 at J400 run through the eight U8 channels.
            reg [31:0] expected, lane_mask;
            lane_mask = 0;
            {lane_mask[15], lane_mask[14], lane_mask[18], lane_mask[19],
             lane_mask[25], lane_mask[24], lane_mask[28], lane_mask[29]} = 8'hff;
            for (integer addr = 0; addr < 256; addr = addr + 1) begin
                expected = 0;
                {expected[15], expected[14], expected[18], expected[19],
                 expected[25], expected[24], expected[28], expected[29]} = addr[7:0];
                // Reverse every U8 input during the data phase while the latch holds.
                transfer(0, addr << 12, expected, ~expected);
                transfer(1, addr << 12, expected, (expected ^ lane_mask) | (32'h55555555 & ~lane_mask));
            end
            if (cycles != 512 || pulses != 512) $fatal(1, "Missing U8 transfers");
            $display("DA_U8_PASS address_patterns=256 write_cycles=256 read_cycles=256 latch_pulses=%0d", pulses);
            $finish;
        end
        if (TEST_U9) begin : low_address_byte
            // Rev.B A7..A0 at J400 run through the eight U9 channels.
            reg [31:0] expected, lane_mask;
            lane_mask = 0;
            {lane_mask[27], lane_mask[26], lane_mask[17], lane_mask[16],
             lane_mask[7], lane_mask[6], lane_mask[0], lane_mask[1]} = 8'hff;
            for (integer addr = 0; addr < 256; addr = addr + 1) begin
                expected = 0;
                {expected[27], expected[26], expected[17], expected[16],
                 expected[7], expected[6], expected[0], expected[1]} = addr[7:0];
                // Reverse every U9 input during the data phase while the latch holds.
                transfer(0, addr, expected, ~expected);
                transfer(1, addr, expected, (expected ^ lane_mask) | (32'h55555555 & ~lane_mask));
            end
            if (cycles != 512 || pulses != 512) $fatal(1, "Missing U9 transfers");
            $display("DA_U9_PASS address_patterns=256 write_cycles=256 read_cycles=256 latch_pulses=%0d", pulses);
            $finish;
        end
        if (TEST_U10) begin : bank_test
            // U10 D0..D7 connect to these physical DA pins and Rev.B address bits.
            integer da_bits[0:7], addr_bits[0:7];
            reg [31:0] amask, dmask;
            da_bits[0]=8;  da_bits[1]=9;  da_bits[2]=5;  da_bits[3]=4;
            da_bits[4]=3;  da_bits[5]=2;  da_bits[6]=10; da_bits[7]=11;
            addr_bits[0]=23; addr_bits[1]=22; addr_bits[2]=21; addr_bits[3]=20;
            addr_bits[4]=11; addr_bits[5]=10; addr_bits[6]=9;  addr_bits[7]=8;
            for (integer lane = 0; lane < 8; lane = lane + 1) begin
                amask = 32'b1 << addr_bits[lane];
                dmask = 32'b1 << da_bits[lane];
                for (integer mode = 0; mode < 2; mode = mode + 1) begin
                    transfer(mode[0], amask, dmask, ~dmask);
                    transfer(mode[0], ~amask, ~dmask, dmask);
                end
            end
            if (cycles != 32 || pulses != 32) $fatal(1, "Missing U10 transfers");
            $display("DA_U10_PASS lanes=8 write_cycles=16 read_cycles=16 latch_pulses=%0d", pulses);
            $finish;
        end
        // Expected DA patterns from the CN651-to-FPGA pin table in Verification/KEL.
        for (integer mode = 0; mode < 2; mode = mode + 1) begin
            transfer(mode[0], 32'h1234cafe, 32'h0f4364f9, 32'hffffffff);
            transfer(mode[0], 32'hfedcba98, 32'hfaf1e798, 32'hffffffff);
            transfer(mode[0], 32'h55aa0ff0, 32'h4c679d2c, 32'hffffffff);
            transfer(mode[0], 32'h80402010, 32'h90010200, 32'hffffffff);
        end
        if (pulses != 8 || cycles != 8) $fatal(1, "Incomplete coverage");
        $display("ADDR_LE_PASS writes=4 reads=4 pulses=%0d", pulses);
        $finish;
    end
    initial begin #((TEST_U9 || TEST_U8) ? 500000 : 20000); $fatal(1, "Timeout"); end
endmodule
