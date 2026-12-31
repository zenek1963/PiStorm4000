`timescale 1ns/1ps
// Independent black-box test. Uses public GPIO registers and physical outputs;
// no force/release, internal-state write, mocked transport, or DUT helper calls.
module tb_top_iack_acceptance;
reg clk100=0,cpu25=0,pll_locked=0,freeze_cpu=0;
// Actual PLL: CLKOUT0=25 MHz/0 deg, CLKOUT1=100 MHz/+90 deg.
// At each CPU edge the first fabric rising edge is 2.5 ns later.
initial begin #2.5; forever begin clk100=1; #5; clk100=0; #5; end end
always #20 if(!freeze_cpu) cpu25=~cpu25;
reg [2:0] PI_A=0;
reg [15:0] PI_D_IN=0;
reg PI_RD=1,PI_WR=1,PI_RESET_REQUEST=0;
wire [15:0] PI_D_OUT,PI_D_OE;
wire [2:0] PI_IPL_N;
wire PI_RESET_SENSE_N;
wire [31:0] DA_OUT,DA_OE;
wire ADDR_LE,ADDR_REQUEST_N,DATA_REQUEST_N,CTRL_REQUEST_N;
wire MC_AS_N_OUT,MC_DS_N_OUT,MC_RW_OUT,MC_RMC_N_OUT,MC_CIOUT_N_OUT;
reg BUS_CIIN_N=1;
wire [1:0] MC_SIZE_OUT;
wire [2:0] MC_FC_OUT;
reg BUS_CPURST_N=1,BUS_RESET_SENSE_N=1;
reg [2:0] BUS_IPL_N=7;
reg FPGA_POWER_GOOD=1,HOLD_REQ=0,NEW_CYCLE_PERMIT=1;
wire QUIESCENT_ACK,FPGA_READY,RESET_REQUEST,pll_reset_n;
reg [1:0] BUS_DSACK_N=3;
reg BUS_STERM_N=1,BUS_BERR_N=1,BUS_HALT_N=1,BUS_AVEC_N=1;
wire [31:0] DA_IN,KEL_A,KEL_D;
genvar g;generate for(g=0;g<32;g=g+1)begin
 assign DA_IN[g]=DA_OE[g]?DA_OUT[g]:1'bz;
end endgenerate
wire [9:0] CTRL_PAD_OE;
wire PI_CONFIG_DONE;
p4000_v198_fpga_top dut(.*);
p4000_v149_netlist_board_model board(.DA(DA_IN),.KEL_A(KEL_A),.KEL_D(KEL_D),
 .ADDR_LE(ADDR_LE),.addr_enable(!ADDR_REQUEST_N),.data_enable(!DATA_REQUEST_N));
assign KEL_D=(!MC_AS_N_OUT&&!DATA_REQUEST_N)?32'h91a2b3c4:32'bz;

integer checks=0,scenarios=0,level=0,mode=0,cycles_seen=0,response_delay=0;
integer response_after=10;
reg monitor=0,previous_as=1;reg [31:0] requested_address=0;
reg [15:0] value,lo,hi;
reg [31:0] expected;
task check(input bit ok,input string why);begin checks=checks+1;if(!ok)begin $display("TOP_IACK_FAIL|t=%0t|level=%0d|mode=%0d|%s",$time,level,mode,why);$fatal(1);end end endtask
task ticks(input integer n);begin repeat(n) @(negedge clk100);end endtask
task gpio_write(input [2:0] address,input [15:0] data);begin
 @(negedge clk100);PI_RD=1;PI_WR=1;PI_A=address;PI_D_IN=data;
 ticks(8);PI_WR=0;ticks(8);PI_WR=1;ticks(8);
end endtask
task gpio_read(input [2:0] address,output [15:0] data);begin
 @(negedge clk100);PI_A=address;PI_WR=1;PI_RD=0;ticks(8);
 check(PI_D_OE===16'hffff,"GPIO output enabled for read");data=PI_D_OUT;PI_RD=1;ticks(8);
end endtask
always @(posedge clk100)begin #2;
 if(monitor)begin
  if(previous_as&&!MC_AS_N_OUT)cycles_seen=cycles_seen+1;
  if(!MC_AS_N_OUT)begin
   check(KEL_A===requested_address,"actual netlist latch mapping places canonical IACK address on KEL");
   check(MC_FC_OUT===7&&MC_SIZE_OUT===1&&MC_RW_OUT,"IACK control fields are physical FC7 byte read");
   check(!MC_DS_N_OUT&&!ADDR_REQUEST_N&&!DATA_REQUEST_N&&!CTRL_REQUEST_N&&CTRL_PAD_OE&&DA_OE===0,"read bank connections with all DA output drivers off");
  end
  previous_as=MC_AS_N_OUT;
 end
end
always @(negedge clk100)begin
 if(!MC_AS_N_OUT)begin
  response_delay=response_delay+1;
  if(response_delay>=response_after)case(mode)
   0:BUS_DSACK_N=2'b10;
   1:BUS_DSACK_N=2'b01;
   2:BUS_DSACK_N=2'b00;
   3:BUS_STERM_N=0;
   4:BUS_AVEC_N=0;
   5:BUS_BERR_N=0;
  endcase
 end else begin response_delay=0;BUS_DSACK_N=3;BUS_STERM_N=1;BUS_AVEC_N=1;BUS_BERR_N=1;end
end
task reset_board;
 begin
  monitor=0;pll_locked=0;HOLD_REQ=0;NEW_CYCLE_PERMIT=1;FPGA_POWER_GOOD=1;response_after=10;PI_RD=1;PI_WR=1;cycles_seen=0;previous_as=1;
  ticks(5);pll_locked=1;ticks(100);check(FPGA_READY,"top clock/power qualification");
  gpio_write(7,2);gpio_read(7,value);check(value==16'h077f,"dedicated IACK capability advertised over actual GPIO");
  gpio_write(7,16'ha101);
 end
endtask
task queue(input [31:0] addr,input [15:0] commit);
 begin
  requested_address=addr;monitor=1;gpio_write(5,0);gpio_write(6,16'h8000|{8'd0,addr[31:24]});
  gpio_write(2,addr[15:0]);gpio_write(3,commit);
 end
endtask
integer loops;
initial begin
 for(level=1;level<=7;level=level+1)for(mode=0;mode<6;mode=mode+1)begin
  reset_board;queue(32'hfffffff1|(level<<1),16'h7cff);
  gpio_write(7,5);value=0;loops=0;
  while(!value[1]&&loops<30)begin gpio_read(7,value);loops=loops+1;end
  check(value[1]&&!value[0]&&value[10:8]==1,"slot receives successful dedicated IACK completion");
  check(DA_OE===0&&!ADDR_LE&&ADDR_REQUEST_N&&DATA_REQUEST_N&&CTRL_REQUEST_N&&!CTRL_PAD_OE,"GPIO completion published only after pad release");
  gpio_read(0,lo);gpio_read(1,hi);
  case(mode)0:expected=32'h91;1:expected=32'ha2;2,3:expected=32'hc4;4:expected=24+level;5:expected=24;endcase
  check({hi,lo}==expected,"correct vector transported through physical DA permutation and GPIO ABI");
  check(cycles_seen==1,"one IACK bus cycle per COMMIT");
  gpio_write(7,6);gpio_read(7,value);check(value==1,"one accepted descriptor");
  gpio_write(7,7);gpio_read(7,value);check(value==1,"one completed descriptor");
  gpio_write(7,16'ha102);gpio_write(7,3);gpio_read(7,value);check(value[0]&&!value[1],"ACK leaves frontend armed and nonfatal");
  monitor=0;scenarios=scenarios+1;
 end
 // HOLD blocks a queued IACK; a new HOLD after admission drains that cycle.
 reset_board;mode=2;level=2;HOLD_REQ=1;NEW_CYCLE_PERMIT=0;ticks(20);
 queue(32'hfffffff5,16'h7cff);ticks(100);
 check(MC_AS_N_OUT&&cycles_seen==0&&QUIESCENT_ACK,"queued IACK waits behind physical HOLD barrier");
 gpio_write(7,6);gpio_read(7,value);check(value==1,"held IACK descriptor remains accepted and owned");
 gpio_write(7,7);gpio_read(7,value);check(value==0,"held IACK is not falsely completed");
 HOLD_REQ=0;NEW_CYCLE_PERMIT=1;loops=0;
 while(MC_AS_N_OUT&&loops<100)begin ticks(1);loops=loops+1;end
 check(!MC_AS_N_OUT,"IACK starts only after barrier release");HOLD_REQ=1;NEW_CYCLE_PERMIT=0;
 ticks(100);gpio_write(7,5);gpio_read(7,value);
 check(value[1]&&value[10:8]==1&&cycles_seen==1,"HOLD after AS drains exactly one IACK successfully");
 gpio_read(0,lo);gpio_read(1,hi);check({hi,lo}==32'hc4,"drained IACK vector retained");
 check(QUIESCENT_ACK&&FPGA_READY&&DA_OE===0,"post-IACK HOLD acknowledges released outputs without withdrawing READY");
 monitor=0;scenarios=scenarios+1;
 // Asynchronous PG loss during the new IACK path must never publish a vector.
 reset_board;mode=2;level=2;response_after=9999;queue(32'hfffffff5,16'h7cff);
 loops=0;while(MC_AS_N_OUT&&loops<100)begin ticks(1);loops=loops+1;end
 check(!MC_AS_N_OUT,"IACK active before intentional PG fault");
 #1 FPGA_POWER_GOOD=0;#1;check(!FPGA_READY&&DA_OE===0&&!CTRL_PAD_OE,"PG loss asynchronously isolates IACK outputs");
 #1 FPGA_POWER_GOOD=1;ticks(100);monitor=0;
 gpio_write(7,5);gpio_read(7,value);check(value[1]&&!value[0]&&value[10:8]==4,"IACK power loss retires ENGINE rather than a valid vector");
 gpio_read(0,lo);gpio_read(1,hi);check({hi,lo}==0,"IACK power loss exposes no vector data");
 gpio_write(7,3);gpio_read(7,value);check(value[1]&&!FPGA_READY,"restored PG cannot replay IACK or clear fault");scenarios=scenarios+1;
 // Explicit IACK with a malformed canonical address is rejected in frontend,
 // before queue admission, engine preparation, or a physical AS pulse.
 reset_board;queue(32'hfffffff4,16'h7cff);ticks(100);monitor=0;
 gpio_write(7,3);gpio_read(7,value);check(value[1],"malformed IACK descriptor faults frontend");
 gpio_write(7,6);gpio_read(7,value);check(value==0&&cycles_seen==0,"malformed IACK never accepted or driven");scenarios=scenarios+1;
 $display("TOP_IACK_ACCEPT_PASS|scenarios=%0d|checks=%0d",scenarios,checks);$finish;
end
initial begin #10000000;$fatal(1,"independent full-top IACK timeout");end
endmodule
