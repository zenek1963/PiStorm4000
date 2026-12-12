`timescale 1ns/1ps
// Independent black-box test. Uses public GPIO registers and physical outputs;
// no force/release, internal-state write, mocked transport, or DUT helper calls.
module tb_top_tas_acceptance;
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
reg FPGA_POWER_GOOD=1;wire HOLD_REQ,NEW_CYCLE_PERMIT;
wire QUIESCENT_ACK,FPGA_READY,RESET_REQUEST,pll_reset_n;
reg [1:0] BUS_DSACK_N=3;
reg BUS_STERM_N=1,BUS_BERR_N=1,BUS_HALT_N=1,BUS_AVEC_N=1;
wire [31:0] DA_IN,KEL_A,KEL_D;
wire addr_bank_enable,data_bank_enable,ctrl_bank_enable,bg_assert,cpld_fault,interface_enable;
genvar g;generate for(g=0;g<32;g=g+1)begin
 assign DA_IN[g]=DA_OE[g]?DA_OUT[g]:1'bz;
end endgenerate
wire [9:0] CTRL_PAD_OE;
wire PI_CONFIG_DONE;
p4000_v198_fpga_top dut(.*);
p4000_v149_netlist_board_model board(.DA(DA_IN),.KEL_A(KEL_A),.KEL_D(KEL_D),
 .ADDR_LE(ADDR_LE),.addr_enable(addr_bank_enable),.data_enable(data_bank_enable));
reg kel_br_n=1,kel_bgack_n=1,physical_arm=1;
tri1 KEL_AS_N,KEL_DS_N,KEL_RMC_N,KEL_CIOUT_N;
// Index order matches the ten unique Efinity pad enable ports. Observe
// the unpulled pin drivers as well as the pulled-up motherboard inputs.
wire [9:0] ctrl_values = {MC_FC_OUT, MC_SIZE_OUT, MC_RW_OUT, MC_DS_N_OUT,
                          MC_AS_N_OUT, MC_CIOUT_N_OUT, MC_RMC_N_OUT};
wire [9:0] ctrl_pad_drive, kel_drive;
genvar c;
generate for (c=0; c<10; c=c+1) begin: individual_control_pad
 assign ctrl_pad_drive[c] = CTRL_PAD_OE[c] ? ctrl_values[c] : 1'bz;
 assign kel_drive[c] = ctrl_bank_enable ? ctrl_pad_drive[c] : 1'bz;
end endgenerate
assign KEL_RMC_N = kel_drive[0];
assign KEL_CIOUT_N = kel_drive[1];
assign KEL_AS_N = kel_drive[2];
assign KEL_DS_N = kel_drive[3];
assign KEL_D=(!KEL_AS_N&&MC_RW_OUT&&data_bank_enable)?32'h01234567:32'bz;
p4000_v198_cpld_top cpld(.cpu_clk_3v3(cpu25),.hw_power_good(FPGA_POWER_GOOD),.kel_cpurst_n(BUS_CPURST_N),
 .commissioning_arm(physical_arm),.fpga_ready_async(FPGA_READY),.fpga_quiescent_async(QUIESCENT_ACK),
 .kel_br_n(kel_br_n),.kel_bgack_n(kel_bgack_n),.kel_as_n(KEL_AS_N),.kel_ds_n(KEL_DS_N),
 .kel_dsack0_n(BUS_DSACK_N[0]),.kel_dsack1_n(BUS_DSACK_N[1]),.kel_sterm_n(BUS_STERM_N),
 .fpga_addr_request_n(ADDR_REQUEST_N),.fpga_data_request_n(DATA_REQUEST_N),.fpga_ctrl_request_n(CTRL_REQUEST_N),
 .fpga_hold_req(HOLD_REQ),.fpga_new_cycle_permit(NEW_CYCLE_PERMIT),.bg_assert(bg_assert),
 .addr_bank_enable(addr_bank_enable),.data_bank_enable(data_bank_enable),.ctrl_bank_enable(ctrl_bank_enable),
 .fault(cpld_fault),.interface_enable(interface_enable));


integer checks=0,scenarios=0,cycles_seen=0,writes=0,read_mode=0,write_mode=0,offset=0,fc=0;
integer response_delay=0,release_delay=0,response_after=16,hold_response_ticks=8,error_beat=0,error_kind=0,loops;
reg monitor=0,counting=0,previous_as=1,read_seen=0,write_seen=0,allow_abort=0;
reg [31:0] requested_address;reg [7:0] expected_old;reg [15:0] value,lo,hi;
task check(input bit ok,input string why);begin checks=checks+1;if(!ok)begin $display("TOP_TAS_FAIL|t=%0t|cycles=%0d|readmode=%0d|writemode=%0d|%s",$time,cycles_seen,read_mode,write_mode,why);$display("DETAIL|KELA=%h|want=%h|LE=%b|addrReq=%b|addrBank=%b|ctrlBank=%b|dataBank=%b|RMC=%b|AS=%b|RW=%b|HOLD=%b|ACK=%b|grant=%b|ready=%b|fault=%b",KEL_A,requested_address,ADDR_LE,ADDR_REQUEST_N,addr_bank_enable,ctrl_bank_enable,data_bank_enable,KEL_RMC_N,KEL_AS_N,MC_RW_OUT,HOLD_REQ,QUIESCENT_ACK,bg_assert,FPGA_READY,cpld_fault);$fatal(1);end end endtask
task ticks(input integer n);begin repeat(n) @(negedge clk100);end endtask
task gpio_write(input [2:0] address,input [15:0] data);begin
 @(negedge clk100);PI_RD=1;PI_WR=1;PI_A=address;PI_D_IN=data;ticks(8);PI_WR=0;ticks(8);PI_WR=1;ticks(8);
end endtask
task gpio_read(input [2:0] address,output [15:0] data);begin
 @(negedge clk100);PI_A=address;PI_WR=1;PI_RD=0;ticks(8);check(PI_D_OE===16'hffff,"GPIO output enabled");data=PI_D_OUT;PI_RD=1;ticks(8);
end endtask
always @(posedge clk100)begin #2;
 if(counting)begin if(previous_as&&!KEL_AS_N)begin cycles_seen=cycles_seen+1;if(!MC_RW_OUT)writes=writes+1;end previous_as=KEL_AS_N;end
 if(monitor)begin
  if(!KEL_AS_N)begin
   check(CTRL_PAD_OE === 10'h3ff && ctrl_pad_drive === ctrl_values && kel_drive === ctrl_values &&
         (^kel_drive !== 1'bx),"all ten individual control pins drive defined values during active AS");
   check(KEL_A===requested_address,"actual latched KEL address preserved in both phases");
   check(MC_SIZE_OUT==1&&MC_FC_OUT==(fc?5:1)&&!KEL_RMC_N&&!KEL_CIOUT_N,"physical byte FC lock cache controls");
   if(MC_RW_OUT)begin read_seen=1;check(DA_OE===0,"DA drivers released on physical read");end
   else begin write_seen=1;check(KEL_D==={4{expected_old|8'h80}},"netlist-permuted physical write data original OR80");end
  end
  if(read_seen&&!write_seen&&!allow_abort)begin
   check(KEL_RMC_N===0&&ctrl_bank_enable&&CTRL_PAD_OE&&!CTRL_REQUEST_N,"physical RMC stays driven through actual CPLD control bank");
   check(addr_bank_enable&&!ADDR_REQUEST_N&&!ADDR_LE&&KEL_A===requested_address,"address bank held without relatching during atomic gap");
   check(!bg_assert&&!QUIESCENT_ACK,"no DMA grant or quiescence certificate between read/write");
  end
 end
end
always @(negedge clk100)begin
 if(!KEL_AS_N)begin
  response_delay=response_delay+1;release_delay=0;
  if(response_delay>=response_after)begin
   if(error_beat==(MC_RW_OUT?1:2))case(error_kind)
    4:BUS_BERR_N=0;5:begin BUS_BERR_N=0;BUS_HALT_N=0;end
    6:BUS_AVEC_N=0;7:begin BUS_DSACK_N=0;BUS_STERM_N=0;end
   endcase
   else case(MC_RW_OUT?read_mode:write_mode)
    0:BUS_DSACK_N=2'b10;1:BUS_DSACK_N=2'b01;2:BUS_DSACK_N=2'b00;3:BUS_STERM_N=0;
   endcase
  end
 end else begin
  response_delay=0;release_delay=release_delay+1;
  if(release_delay>=hold_response_ticks)begin BUS_DSACK_N=3;BUS_STERM_N=1;BUS_AVEC_N=1;BUS_BERR_N=1;end
 end
end
task reset_board;begin
 monitor=0;counting=0;pll_locked=0;BUS_CPURST_N=0;BUS_RESET_SENSE_N=1;FPGA_POWER_GOOD=1;BUS_HALT_N=1;BUS_CIIN_N=1;
 kel_br_n=1;kel_bgack_n=1;PI_RD=1;PI_WR=1;response_after=16;hold_response_ticks=8;error_beat=0;error_kind=0;
 cycles_seen=0;writes=0;read_seen=0;write_seen=0;allow_abort=0;previous_as=1;
 ticks(8);
 check(ctrl_pad_drive === 10'bz && kel_drive === 10'bz,"ten control pins high-impedance during reset");
 BUS_CPURST_N=1;pll_locked=1;ticks(300);
 check(FPGA_READY&&NEW_CYCLE_PERMIT&&!HOLD_REQ&&!bg_assert&&!cpld_fault,"actual FPGA/CPLD acquire idle bus");
 gpio_write(7,2);gpio_read(7,value);check(value==16'h077f,"dedicated TAS capability advertised");gpio_write(7,16'ha101);
end endtask
task queue(input [31:0] addr,input [15:0] commit);begin
 requested_address=addr;monitor=1;counting=1;gpio_write(5,0);gpio_write(6,16'h8000|{8'd0,addr[31:24]});gpio_write(2,addr[15:0]);gpio_write(3,commit);
end endtask
task queue_tas;begin queue(32'h00123450+offset,(fc?16'hac12:16'h8c12));end endtask
task finish(input [2:0] result_code,input integer expected_cycles,input integer expected_writes);begin
 gpio_write(7,5);value=0;loops=0;while(!value[1]&&loops<40)begin gpio_read(7,value);loops=loops+1;end
 check(value[1]&&!value[0]&&value[10:8]==result_code,"single slot completion result");
 check(DA_OE===0&&!ADDR_LE&&ADDR_REQUEST_N&&DATA_REQUEST_N&&CTRL_REQUEST_N&&!CTRL_PAD_OE&&!ctrl_bank_enable&&KEL_RMC_N,"completion follows actual address/data/control release");
 check(ctrl_pad_drive === 10'bz && kel_drive === 10'bz,"each individual control driver releases after completion");
 gpio_read(0,lo);gpio_read(1,hi);check({hi,lo}==(result_code==1?{24'b0,expected_old}:0),"old byte only after successful write");
 check(cycles_seen==expected_cycles&&writes==expected_writes,"exact physical AS/write count");
 gpio_write(7,6);gpio_read(7,value);check(value==1,"one accepted descriptor");gpio_write(7,7);gpio_read(7,value);check(value==1,"one completed descriptor");
 monitor=0;ticks(120);check(cycles_seen==expected_cycles&&writes==expected_writes,"no replay after completion and response withdrawal");scenarios=scenarios+1;
end endtask
task expected_byte;begin case(read_mode)0:expected_old=8'h01;1:expected_old=offset[0]?8'h23:8'h01;default:case(offset)0:expected_old=8'h01;1:expected_old=8'h23;2:expected_old=8'h45;3:expected_old=8'h67;endcase endcase end endtask
initial begin
 // With the DNP commissioning strap, the real CPLD never releases HOLD.
 // Verify the actual host-visible status and rejection of a direct ARM command.
 physical_arm=0;pll_locked=0;ticks(8);pll_locked=1;ticks(300);
 check(FPGA_READY && HOLD_REQ && !NEW_CYCLE_PERMIT && !interface_enable,"DNP device configured with CPLD gates closed");
 gpio_write(7,3);gpio_read(7,value);
 check(!value[14] && !value[0] && kel_drive === 10'bz,"DNP strap cannot advertise commissioning");
 gpio_write(7,16'ha101);gpio_read(7,value);
 check(!value[0] && value[1] && kel_drive === 10'bz && !addr_bank_enable && !data_bank_enable,
       "DNP request cannot arm or drive any KEL bank");
 scenarios=scenarios+1;physical_arm=1;
 for(fc=0;fc<2;fc=fc+1)for(offset=0;offset<4;offset=offset+1)for(read_mode=0;read_mode<4;read_mode=read_mode+1)begin
  write_mode=(read_mode+1)%4;reset_board;expected_byte;queue_tas;finish(1,2,1);
 end
 // Zero-wait synchronous RMW still drives write data before the closing edge.
 fc=1;offset=2;read_mode=3;write_mode=3;reset_board;expected_byte;response_after=1;queue_tas;finish(1,2,1);
 // DMA arrives while the read is active; real CPLD DRAIN must retain both banks.
 fc=1;offset=3;read_mode=2;write_mode=2;reset_board;expected_byte;response_after=50;queue_tas;
 loops=0;while(KEL_AS_N&&loops<200)begin ticks(1);loops=loops+1;end check(!KEL_AS_N,"read active before BR");kel_br_n=0;
 finish(1,2,1);ticks(150);check(bg_assert&&QUIESCENT_ACK&&!addr_bank_enable&&!data_bank_enable&&!ctrl_bank_enable,"DMA grant only after complete TAS release");
 // A pending DMA owns the bus before queue admission; no partial TAS starts.
 reset_board;kel_br_n=0;ticks(150);check(bg_assert&&HOLD_REQ,"DMA acquired before queued TAS");queue_tas;ticks(150);check(cycles_seen==0&&KEL_RMC_N,"queued TAS waits without asserting RMC");
 kel_br_n=1;ticks(150);finish(1,2,1);
 // Abort read/write on BERR and unsupported retry without silently repeating.
 for(offset=1;offset<=2;offset=offset+1)begin
  reset_board;fc=1;expected_old=8'h01;error_beat=offset;error_kind=4;allow_abort=1;queue(32'h00123450,16'hac12);finish(2,offset,offset-1);
 end
 // HALT during the retained-control interbeat gap tests the fresh release certificate.
 reset_board;fc=1;offset=3;expected_byte;hold_response_ticks=100;queue_tas;
 loops=0;while((cycles_seen<1||!KEL_AS_N)&&loops<300)begin ticks(1);loops=loops+1;end
 check(cycles_seen==1&&KEL_AS_N&&!KEL_RMC_N,"interbeat wait holds physical RMC");allow_abort=1;BUS_HALT_N=0;finish(4,1,0);
 // Short PG loss in read, gap, and write isolates real bank outputs immediately.
 for(offset=0;offset<3;offset=offset+1)begin
  reset_board;fc=1;expected_old=8'h01;response_after=50;if(offset==1)hold_response_ticks=100;
  queue(32'h00123450,16'hac12);loops=0;
  while((offset==0?KEL_AS_N:offset==1?(cycles_seen<1||!KEL_AS_N):(cycles_seen<2||KEL_AS_N))&&loops<500)begin ticks(1);loops=loops+1;end
  check(loops<500,"selected PG fault phase reached");allow_abort=1;#1 FPGA_POWER_GOOD=0;#1;
  check(!FPGA_READY&&!ctrl_bank_enable&&!data_bank_enable&&!addr_bank_enable&&!CTRL_PAD_OE&&DA_OE===0&&KEL_RMC_N,"PG asynchronously isolates whole physical bank");
  check(ctrl_pad_drive === 10'bz && kel_drive === 10'bz,"all ten individual control outputs go high-impedance on PG fall");
  #1 FPGA_POWER_GOOD=1;finish(4,offset==2?2:1,offset==2?1:0);
 end
 // Both opcodes and invalid FC/size/read forms fail before queue or pad drive.
 for(fc=0;fc<8;fc=fc+1)if(fc!=1&&fc!=5)begin
  reset_board;queue(32'h00123450,16'h8412|(fc<<11));ticks(100);monitor=0;
  gpio_write(7,3);gpio_read(7,value);check(value[1]&&cycles_seen==0&&KEL_RMC_N,"invalid TAS FC rejected before bus");
  gpio_write(7,6);gpio_read(7,value);check(value==0,"invalid TAS FC never queued");scenarios=scenarios+1;
 end
 for(offset=0;offset<5;offset=offset+1)begin
  reset_board;case(offset)
   0:queue(32'h00123450,16'hec12); // IACK+TAS
   1:queue(32'h00123450,16'ha812); // write descriptor
   2:queue(32'h00123450,16'had12); // word
   3:queue(32'h00123450,16'hae12); // reserved size
   4:queue(32'h00123450,16'haf12); // long
  endcase
  ticks(100);monitor=0;gpio_write(7,3);gpio_read(7,value);check(value[1]&&cycles_seen==0&&KEL_RMC_N,"malformed TAS rejected before bus");
  gpio_write(7,6);gpio_read(7,value);check(value==0,"malformed TAS never queued");scenarios=scenarios+1;
 end
 $display("TOP_TAS_ACCEPT_PASS|scenarios=%0d|checks=%0d",scenarios,checks);$finish;
end
initial begin #10000000;$fatal(1,"independent integrated TAS timeout");end
endmodule
