`timescale 1ns/1ps
// Independent byte read/write oracle, continuous RMC, no response replay.
module tb_tas_acceptance;
reg clk=0;always #5 clk=~clk;
reg reset_n=0,phase_rise=0,phase_fall=0,bad_phase=0;integer phase=0;
always @(negedge clk)begin phase=(phase+1)%4;phase_rise=(phase==0)||bad_phase;phase_fall=(phase==2)||bad_phase;end
reg req_valid=0,req_slot=0,req_read=1,req_iack=0,req_tas=1,pad_cycle_ready=1;
reg [15:0] req_sequence=1;reg [31:0] req_address=0,req_wdata=32'hdeadbeef;
reg [1:0] req_size=0;reg [2:0] req_fc=5;
wire req_ready,pad_prepare,done,active,sticky_fault;
wire [2:0] result,completed_bytes,completed_subcycles;wire [7:0] error_reason;wire [3:0] debug_state;
wire [31:0] rdata,bus_address,bus_wdata;wire [1:0] bus_size;wire [2:0] bus_fc;
wire bus_read,bus_as_n,bus_ds_n,bus_rmc_n,bus_cbreq_n,bus_ciout_n,bus_addr_oe,bus_data_oe,bus_ctrl_oe;
reg [1:0] bus_dsack_n=3;reg bus_sterm_n=1,bus_berr_n=1,bus_halt_n=1,bus_avec_n=1,bus_reset_n=1;
reg [31:0] bus_rdata=32'h01234567,read_pattern=32'h01234567;
integer byte_value;
p4000_v149_cycle_engine_candidate #(.ENABLE_ENGINE(1)) dut(.*);
integer checks=0,scenarios=0,loops,cycles_seen=0,writes=0,read_mode=0,write_mode=0,offset=0,fc=0;
reg monitor=0,count_cycles=0,previous_as=1,read_seen=0,write_seen=0;reg [7:0] expected_old;
task check(input bit ok,input string why);begin checks=checks+1;if(!ok)begin $display("TAS_FAIL|t=%0t|state=%0d|readmode=%0d|writemode=%0d|offset=%0d|%s",$time,debug_state,read_mode,write_mode,offset,why);$fatal(1);end end endtask
task tick;begin @(posedge clk);#2;end endtask
task ticks(input integer n);begin repeat(n)tick();end endtask
always @(posedge clk)begin #1;
 if(count_cycles)begin if(previous_as&&!bus_as_n)begin cycles_seen=cycles_seen+1;if(!bus_read)writes=writes+1;end previous_as=bus_as_n;end
 if(monitor)begin
 if(!bus_as_n)begin
  check(!bus_rmc_n,"RMC asserted for both bus cycles");
  check(bus_address===req_address&&bus_size==1&&bus_fc==req_fc,"TAS address byte size FC unchanged");
  check(bus_addr_oe&&bus_ctrl_oe&&bus_cbreq_n&&!bus_ciout_n,"address/control enabled no burst noncacheable");
  if(bus_read)begin read_seen=1;check(!bus_data_oe,"read never drives data");end
  else begin write_seen=1;if(!bus_ds_n)check(bus_data_oe&&bus_wdata=={4{expected_old|8'h80}},"byte write is original OR80 on every port lane");end
 end
 if(read_seen&&!write_seen)check(!bus_rmc_n,"lock continuous across read response withdrawal/turnaround");
end end
task reset_case;begin
 @(negedge clk);monitor=0;count_cycles=0;reset_n=0;req_valid=0;req_read=1;req_iack=0;req_tas=1;req_size=0;req_fc=5;
 bus_dsack_n=3;bus_sterm_n=1;bus_berr_n=1;bus_halt_n=1;bus_avec_n=1;bus_reset_n=1;bad_phase=0;pad_cycle_ready=1;
 cycles_seen=0;writes=0;read_seen=0;write_seen=0;previous_as=1;bus_rdata=read_pattern;
 ticks(2);@(negedge clk);reset_n=1;ticks(2);check(req_ready&&bus_rmc_n,"reset engine idle RMC inactive");
end endtask
task submit;begin @(negedge clk);count_cycles=1;req_valid=1;tick();@(negedge clk);req_valid=0;end endtask
task await_cycle(input bit read_phase);begin
 loops=0;while((bus_as_n||bus_read!=read_phase)&&loops<100)begin tick();loops=loops+1;end
 check(!bus_as_n&&bus_read==read_phase,"required physical phase starts");ticks(6);
end endtask
task respond(input integer mode);begin @(negedge clk);case(mode)
 0:bus_dsack_n=2'b10;1:bus_dsack_n=2'b01;2:bus_dsack_n=2'b00;3:bus_sterm_n=0;
 4:bus_berr_n=0;5:begin bus_berr_n=0;bus_halt_n=0;end
 6:bus_avec_n=0;7:begin bus_dsack_n=0;bus_sterm_n=0;end
endcase end endtask
task release_response;begin @(negedge clk);bus_dsack_n=3;bus_sterm_n=1;bus_berr_n=1;bus_halt_n=1;bus_avec_n=1;end endtask
task finish(input [2:0] expected_result,input [7:0] reason,input integer ncycles);begin
 if(expected_result!=1)monitor=0;
 loops=0;while(!done&&loops<100)begin tick();loops=loops+1;end
 check(done&&!active,"descriptor retires once");check(result==expected_result&&error_reason==reason,"terminal result/reason");
 check(rdata==(expected_result==1?{24'b0,expected_old}:0),"only successful write publishes old byte");
 check(completed_bytes==(expected_result==1?1:0),"byte accounting requires successful write");
 check(bus_as_n&&bus_ds_n&&bus_rmc_n&&!bus_addr_oe&&!bus_ctrl_oe&&!bus_data_oe,"completion after full bus/lock release");
 check(cycles_seen==ncycles,"exact physical cycle count");
 if(expected_result==1)check(completed_subcycles==2&&writes==1&&!sticky_fault,"two subcycles exactly one write");else check(sticky_fault,"error quarantines engine");
 monitor=0;release_response;ticks(40);check(cycles_seen==ncycles&&bus_as_n&&bus_rmc_n,"no replay after response release");scenarios=scenarios+1;
end endtask
task successful_case;begin
 reset_case;req_fc=fc?5:1;req_address=32'h00123450+offset;
 case(read_mode)0:expected_old=bus_rdata[31:24];1:expected_old=offset[0]?bus_rdata[23:16]:bus_rdata[31:24];default:expected_old=bus_rdata>>(8*(3-offset));endcase
 monitor=1;submit;await_cycle(1);respond(read_mode);
 loops=0;while(!bus_as_n&&loops<40)begin tick();loops=loops+1;end
 check(bus_as_n&&completed_bytes==0,"read completion is not completed TAS");ticks(32);
 check(bus_as_n&&cycles_seen==1&&!bus_rmc_n,"held read response stalls write retaining RMC");
 release_response;await_cycle(0);respond(write_mode);finish(1,0,2);
end endtask
task error_case(input bit write_phase,input integer response_mode,input [2:0] res,input [7:0] reason);begin
 reset_case;req_address=32'h12345673;expected_old=8'h67;monitor=1;submit;await_cycle(1);
 if(write_phase)begin respond(2);loops=0;while(!bus_as_n&&loops<40)begin tick();loops=loops+1;end release_response;await_cycle(0);end
 monitor=0;respond(response_mode);finish(res,reason,write_phase?2:1);
end endtask
task rejected;begin
 submit;loops=0;while(!done&&loops<20)begin tick();check(!pad_prepare&&bus_as_n&&bus_rmc_n&&!bus_addr_oe&&!bus_ctrl_oe&&!bus_data_oe,"malformed TAS rejected before prepare/drive");loops=loops+1;end
 check(done&&result==4&&completed_bytes==0&&completed_subcycles==0&&sticky_fault,"invalid descriptor has no physical effects");scenarios=scenarios+1;
end endtask
initial begin
 for(fc=0;fc<2;fc=fc+1)for(offset=0;offset<4;offset=offset+1)for(read_mode=0;read_mode<4;read_mode=read_mode+1)for(write_mode=0;write_mode<4;write_mode=write_mode+1)successful_case;
 // TAS must leave an already-set bit set; this catches an XOR implementation.
 fc=1;offset=3;read_mode=2;write_mode=0;
 for(byte_value=0;byte_value<256;byte_value=byte_value+1)begin read_pattern={4{byte_value[7:0]}};successful_case;end
 read_pattern=32'h01234567;
 error_case(0,4,2,9);error_case(1,4,2,9);error_case(0,5,4,7);error_case(1,5,4,7);
 error_case(0,6,4,5);error_case(1,6,4,5);error_case(0,7,4,4);error_case(1,7,4,4);
 for(fc=0;fc<8;fc=fc+1)if(fc!=1&&fc!=5)begin reset_case;req_fc=fc;rejected;end
 reset_case;req_iack=1;rejected;reset_case;req_read=0;rejected;
 for(offset=1;offset<4;offset=offset+1)begin reset_case;req_size=offset;rejected;end
 for(offset=0;offset<2;offset=offset+1)begin
  reset_case;req_address=32'h12345673;expected_old=8'h67;monitor=1;submit;await_cycle(1);
  if(offset)begin respond(2);while(!bus_as_n)tick();release_response;await_cycle(0);end
  monitor=0;@(negedge clk);bus_reset_n=0;finish(3,10,offset?2:1);
 end
 $display("TAS_ACCEPT_PASS|scenarios=%0d|checks=%0d",scenarios,checks);$finish;
end
initial begin #10000000;$fatal(1,"independent TAS engine timeout");end
endmodule
