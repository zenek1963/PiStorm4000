`timescale 1ns/1ps
// Independent oracle: Motorola MC68030UM 7.4.1/Fig7-42..45. Vector byte comes
// from the least-significant byte OF THE PORT, not the address-selected lane.
module tb_iack_acceptance;
reg clk=0;always #5 clk=~clk;
reg reset_n=0,phase_rise=0,phase_fall=0;
integer phase=0;
always @(negedge clk) begin
 phase=(phase+1)%4;phase_rise=(phase==0);phase_fall=(phase==2);
end
reg req_valid=0,req_slot=0,req_read=1,req_iack=1,req_tas=0;
reg [15:0] req_sequence=1;
reg [31:0] req_address=0,req_wdata=0;
reg [1:0] req_size=0;
reg [2:0] req_fc=7;
wire req_ready,pad_prepare,done,active,sticky_fault;
wire [2:0] result,completed_bytes,completed_subcycles;
wire [7:0] error_reason;
wire [3:0] debug_state;
wire [31:0] rdata,bus_address,bus_wdata;
wire [1:0] bus_size;
wire [2:0] bus_fc;
wire bus_read,bus_as_n,bus_ds_n,bus_rmc_n,bus_cbreq_n,bus_ciout_n,bus_addr_oe,bus_data_oe,bus_ctrl_oe;
reg [1:0] bus_dsack_n=3;
reg bus_sterm_n=1,bus_berr_n=1,bus_halt_n=1,bus_avec_n=1,bus_reset_n=1;
reg [31:0] bus_rdata=32'h91a2b3c4;
p4000_v149_cycle_engine_candidate #(.ENABLE_ENGINE(1)) dut(.*,.pad_cycle_ready(1'b1));
integer assertions=0,scenarios=0,steps,level,mode,bitn;
reg monitor=0,previous_as=1;integer cycles_seen=0;
reg [31:0] expected;
task check(input bit good,input string why);begin assertions=assertions+1;if(!good)begin $display("IACK_FAIL|t=%0t|level=%0d|mode=%0d|state=%0d|reason=%0d|%s",$time,level,mode,debug_state,error_reason,why);$fatal(1);end end endtask
always @(posedge clk)begin #1;
 if(monitor)begin
  check(!bus_data_oe,"IACK never drives write data");
  if(previous_as&&!bus_as_n)cycles_seen=cycles_seen+1;
  if(!bus_as_n)begin
   check(!bus_ds_n&&bus_read&&bus_addr_oe&&bus_ctrl_oe,"IACK active AS/DS READ controls");
   check(bus_address==req_address&&bus_fc==7&&bus_size==1,"canonical FC7 byte descriptor held on bus");
   check(bus_rmc_n&&bus_cbreq_n,"IACK is not locked or burst");
  end
  previous_as=bus_as_n;
 end
end
task tick;begin @(posedge clk);#2;end endtask
task ticks(input integer n);begin repeat(n)tick();end endtask
task reset_case;
 begin
  @(negedge clk);monitor=0;reset_n=0;req_valid=0;bus_dsack_n=3;bus_sterm_n=1;bus_berr_n=1;bus_halt_n=1;bus_avec_n=1;bus_reset_n=1;
  req_iack=1;req_read=1;req_size=0;req_fc=7;bus_rdata=32'h91a2b3c4;cycles_seen=0;previous_as=1;
  ticks(2);@(negedge clk);reset_n=1;ticks(2);check(req_ready,"reset clears quarantine");
 end
endtask
task submit;
 begin @(negedge clk);req_valid=1;tick();@(negedge clk);req_valid=0;end
endtask
task start_iack(input integer l);
 begin
  reset_case;level=l;req_address=32'hfffffff1|(l<<1);monitor=1;submit;
  steps=0;while(bus_as_n&&steps<30)begin tick();steps=steps+1;end
  check(!bus_as_n,"IACK starts physical cycle");ticks(8);
 end
endtask
task finish(input [2:0] res,input [7:0] reason,input [31:0] data);
 begin
  steps=0;while(!done&&steps<60)begin tick();steps=steps+1;end
  check(done&&!active,"request retires exactly once");
  check(result==res&&error_reason==reason,"terminal result and reason");
  check(rdata==data,"terminal vector byte or zero on error");
  check(bus_as_n&&bus_ds_n&&!bus_addr_oe&&!bus_data_oe&&!bus_ctrl_oe,"completion follows complete output release");
  check(cycles_seen==1,"IACK uses one physical subcycle");
  check(completed_bytes==(res==1?1:0),"successful byte accounting");
  check(sticky_fault==(res!=1),"only error results quarantine engine");
  if(res==1)check(!req_ready,"held response cannot be reused by a following descriptor");
  monitor=0;@(negedge clk);bus_dsack_n=3;bus_sterm_n=1;bus_berr_n=1;bus_halt_n=1;bus_avec_n=1;bus_reset_n=1;ticks(5);
  if(res==1)check(req_ready,"released response permits next descriptor");
  scenarios=scenarios+1;
 end
endtask
task reject(input integer why);
 begin
  submit;steps=0;
  while(!done&&steps<12)begin
   tick();check(bus_as_n&&bus_ds_n&&!bus_addr_oe&&!bus_data_oe&&!bus_ctrl_oe&&!pad_prepare,"invalid descriptor rejected before pad preparation or bus drive");steps=steps+1;
  end
  check(done&&result==4&&error_reason==why&&rdata==0&&sticky_fault,"invalid IACK error contract");
  check(completed_bytes==0&&completed_subcycles==0,"invalid IACK has no physical effect");scenarios=scenarios+1;
 end
endtask
initial begin
 // All interrupt levels and all legal responders, with distinct data lanes.
 for(level=1;level<=7;level=level+1)for(mode=0;mode<6;mode=mode+1)begin
  start_iack(level);@(negedge clk);
  case(mode)
   0:begin bus_dsack_n=2'b10;expected=32'h91;end
   1:begin bus_dsack_n=2'b01;expected=32'ha2;end
   2:begin bus_dsack_n=2'b00;expected=32'hc4;end
   3:begin bus_sterm_n=0;expected=32'hc4;end
   4:begin bus_avec_n=0;expected=24+level;end
   5:begin bus_berr_n=0;expected=24;end
  endcase
  finish(1,0,expected);
 end
 // Device vector zero stays raw zero; no unsupported 0->15 conversion.
 start_iack(2);@(negedge clk);bus_rdata=32'h91a2b300;bus_dsack_n=0;finish(1,0,0);
 // Conflicting AVEC/data-termination is invalid, irrespective of data lanes.
 start_iack(4);@(negedge clk);bus_avec_n=0;bus_dsack_n=0;finish(4,4,0);
 start_iack(4);@(negedge clk);bus_avec_n=0;bus_sterm_n=0;finish(4,4,0);
 start_iack(4);@(negedge clk);bus_dsack_n=0;bus_sterm_n=0;finish(4,4,0);
 start_iack(3);@(negedge clk);bus_berr_n=0;bus_halt_n=0;finish(4,7,0);
 start_iack(3);@(negedge clk);bus_halt_n=0;bus_dsack_n=0;finish(4,6,0);
 // Late BERR overrides a vector already acknowledged but not yet latched.
 start_iack(6);@(negedge clk);bus_dsack_n=0;
 steps=0;while(debug_state!=5&&steps<20)begin tick();steps=steps+1;end
 check(debug_state==5,"asynchronous termination accepted before closing edge");
 @(negedge clk);bus_berr_n=0;finish(1,0,24);
 // Reset aborts rather than fabricating successful IACK data.
 start_iack(5);@(negedge clk);bus_reset_n=0;finish(3,10,0);
 // No IACK bit: even canonical CPU-space IACK shape is forbidden.
 reset_case;req_address=32'hfffffff5;req_iack=0;reject(2);
 reset_case;req_address=32'hfffffff5;req_fc=5;reject(2);
 reset_case;req_address=32'hfffffff1;reject(2); // level0
 reset_case;req_address=32'hfffffff5;req_read=0;reject(2);
 reset_case;req_address=32'hfffffff5;req_size=1;reject(2);
 reset_case;req_address=32'hfffffff5;req_size=3;reject(2);
 reset_case;req_address=32'hfffffff5;req_size=2;reject(1);
 for(bitn=0;bitn<32;bitn=bitn+1)if(bitn==0||bitn>=4)begin
  reset_case;req_address=32'hfffffff5^(32'd1<<bitn);reject(2);
 end
 $display("IACK_ACCEPT_PASS|scenarios=%0d|assertions=%0d",scenarios,assertions);$finish;
end
initial begin #1000000;$fatal(1,"independent IACK test timeout");end
endmodule
