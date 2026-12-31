`timescale 1ns/1ps
// MC68030EC25MHz #31A permits7ns DSACK pair skew. First line has3ns
// setup to physical CPUfall; normalized fabric capture is CPUfall+2.5ns.
module tb_dsack_skew_acceptance;
reg clk=0;always #5 clk=~clk;
reg cpu25=0;initial begin #2.5;forever #20 cpu25=~cpu25;end
reg phase_rise=0,phase_fall=0;
always @(posedge cpu25)begin phase_rise=1;#10 phase_rise=0;end
always @(negedge cpu25)begin phase_fall=1;#10 phase_fall=0;end
reg reset_n=0,req_valid=0,req_slot=0,req_read=1,req_iack=0,req_tas=0,pad_cycle_ready=1;
reg [15:0] req_sequence=1;reg [31:0] req_address=32'h1003,req_wdata=0;
reg [1:0] req_size=0;reg [2:0] req_fc=5;
wire req_ready,pad_prepare,done,active,sticky_fault;
wire [2:0] result,completed_bytes,completed_subcycles;wire [7:0] error_reason;wire [3:0] debug_state;
wire [31:0] rdata,bus_address,bus_wdata;wire [1:0] bus_size;wire [2:0] bus_fc;
wire bus_read,bus_as_n,bus_ds_n,bus_rmc_n,bus_cbreq_n,bus_ciout_n,bus_addr_oe,bus_data_oe,bus_ctrl_oe;
reg [1:0] bus_dsack_n=3;reg bus_sterm_n=1,bus_berr_n=1,bus_halt_n=1,bus_avec_n=1,bus_reset_n=1;
reg [31:0] bus_rdata=32'h91a2b3c4;
p4000_v149_cycle_engine_candidate #(.ENABLE_ENGINE(1)) dut(.*);
integer order,failures=0,loops,checks=0;
initial begin
 for(order=0;order<2;order=order+1)begin
  @(negedge clk);reset_n=0;req_valid=0;bus_dsack_n=3;repeat(3)@(negedge clk);reset_n=1;
  repeat(3)@(negedge clk);req_valid=1;@(negedge clk);req_valid=0;
  wait(debug_state==4);
  @(posedge cpu25);#17;bus_dsack_n[order]=0;#7;bus_dsack_n[1-order]=0;
  loops=0;while(!done&&loops<100)begin @(posedge clk);#1;loops=loops+1;end
  checks=checks+1;
  if(!done||result!=1||rdata!=32'hc4||completed_bytes!=1||completed_subcycles!=1)begin
   $display("DSACK_SKEW_FAIL|first_line=%0d|DSACK=%b|result=%0d|expected=000000c4|actual=%h|subcycles=%0d",order,bus_dsack_n,result,rdata,completed_subcycles);failures=failures+1;
  end
 end
 $display("DSACK_SKEW_%s|checks=%0d|failures=%0d",failures?"FAIL":"PASS",checks,failures);
 if(failures)$fatal(1,"legal32bit response decoded with transient narrow width");$finish;
end
initial begin #100000;$fatal(1,"skew witness timeout");end
endmodule
