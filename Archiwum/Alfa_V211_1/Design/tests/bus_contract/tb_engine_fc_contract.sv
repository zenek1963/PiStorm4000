// SPDX-License-Identifier: MIT
// Executes the byte-identical V149 engine, not an independently reimplemented
// responder: unsupported FCs retire ENGINE/E_FC before any physical cycle.
`timescale 1ns/1ps
module tb_engine_fc_contract;
    reg clk=0;
    always #5 clk=~clk;
    reg reset_n=0, req_valid=0, reading=0;
    reg [2:0] fc=0;
    reg [1:0] size=0;
    wire ready,done,active,sticky,pad_prepare,as_n,ds_n,aoe,doe,coe;
    wire [2:0] result,bytes,subcycles;
    wire [7:0] reason;
    wire [31:0] rdata;
    integer assertions=0,scenarios=0,f,r,s,cycles;
    reg [2:0] rejected[0:3];
    p4000_v149_cycle_engine_candidate #(.ENABLE_ENGINE(1)) dut (
        .clk(clk),.reset_n(reset_n),.phase_rise(1'b0),.phase_fall(1'b0),
        .pad_cycle_ready(1'b1),.pad_prepare(pad_prepare),
        .req_valid(req_valid),.req_ready(ready),.req_slot(1'b0),.req_sequence(16'd1),
        .req_address(32'hfffffffa),.req_wdata(32'h12345678),.req_size(size),
        .req_read(reading),.req_fc(fc),.req_iack(1'b0),.req_tas(1'b0),.done(done),.result(result),.rdata(rdata),
        .active(active),.sticky_fault(sticky),.error_reason(reason),
        .completed_bytes(bytes),.completed_subcycles(subcycles),
        .bus_dsack_n(2'b11),.bus_sterm_n(1'b1),.bus_berr_n(1'b1),
        .bus_halt_n(1'b1),.bus_avec_n(1'b1),.bus_reset_n(1'b1),.bus_rdata(32'd0),
        .bus_as_n(as_n),.bus_ds_n(ds_n),.bus_addr_oe(aoe),
        .bus_data_oe(doe),.bus_ctrl_oe(coe)
    );
    task automatic check(input bit okay,input string why);
        begin assertions=assertions+1;if(!okay)begin
            $display("ENGINE_FC_FAIL|fc=%0d|%s",fc,why);$fatal(1);
        end end
    endtask
    task automatic tick;
        begin @(posedge clk);#1;
            check(as_n && ds_n && !aoe && !doe && !coe && !pad_prepare,
                  "unsupported FC must not prepare or drive a bus cycle");
        end
    endtask
    initial begin
        rejected[0]=7;rejected[1]=0;rejected[2]=3;rejected[3]=4;
        for(f=0;f<4;f=f+1)for(r=0;r<2;r=r+1)for(s=0;s<3;s=s+1)begin
            @(negedge clk);reset_n=0;req_valid=0;
            tick();@(negedge clk);reset_n=1;fc=rejected[f];reading=r;size=s==2?3:s;
            tick();check(ready,"engine must initially be ready");
            @(negedge clk);req_valid=1;tick();
            @(negedge clk);req_valid=0;cycles=0;
            while(!done && cycles<8)begin tick();cycles=cycles+1;end
            check(done && !active && sticky && !ready,"rejection must retire and quarantine engine");
            check(result==4 && reason==2 && rdata==0,"unsupported FC must return ENGINE/E_FC");
            check(bytes==0 && subcycles==0,"unsupported FC must transfer no bytes or subcycles");
            scenarios=scenarios+1;
            $display("ENGINE_FC_CASE_PASS|fc=%0d|read=%0d|size=%0d",fc,reading,size);
        end
        $display("ENGINE_FC_PASS|scenarios=%0d|assertions=%0d",scenarios,assertions);
        $finish;
    end
endmodule
