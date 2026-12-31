`timescale 1ns/1ps
// Independent black-box test. Uses public GPIO registers and physical outputs;
// no force/release, internal-state write, mocked transport, or DUT helper calls.
module tb_dma;
reg clk100=0,cpu25=0,pll_locked=0,freeze_cpu=0;
// Actual PLL: CLKOUT0=25 MHz/0 deg, CLKOUT1=100 MHz/+90 deg.
// At each CPU edge the first fabric rising edge is 2.5 ns later.
initial begin #2.5; forever begin clk100=1; #5; clk100=0; #5; end end
always #20 if(!freeze_cpu) cpu25=~cpu25;
reg [31:0] host_mask=0,host_value=0;
wire [2:0] PI_A=host_value[26:24];
tri [15:0] PI_D_IN;
genvar k;
generate for(k=0;k<16;k=k+1) begin: gpio_pad
 assign PI_D_IN[k] = host_mask[k+8] ? host_value[k+8] : 1'bz;
 assign PI_D_IN[k] = PI_D_OE[k] ? PI_D_OUT[k] : 1'bz;
end endgenerate
wire PI_RD=host_mask[6] ? host_value[6] : 1'b1;
wire PI_WR=host_mask[7] ? host_value[7] : 1'b1;
wire PI_RESET_REQUEST=host_mask[5] && host_value[5];
wire [15:0] PI_D_OUT,PI_D_OE;
wire [2:0] PI_IPL_N;
wire PI_RESET_SENSE_N;
wire [31:0] DA_OUT,DA_OE;
wire ADDR_LE,ADDR_REQUEST_N,DATA_REQUEST_N,CTRL_REQUEST_N;
wire MC_AS_N_OUT,MC_DS_N_OUT,MC_RW_OUT,MC_RMC_N_OUT,MC_CIOUT_N_OUT;
reg BUS_CIIN_N=1;
wire [1:0] MC_SIZE_OUT;
wire [2:0] MC_FC_OUT;
reg BUS_CPURST_N=0,BUS_RESET_SENSE_N=1;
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
wire [9:0] shared_control;
assign shared_control=kel_drive;
assign KEL_RMC_N = shared_control[0];
assign KEL_CIOUT_N = shared_control[1];
assign KEL_AS_N = shared_control[2];
assign KEL_DS_N = shared_control[3];

p4000_v198_cpld_top cpld(.cpu_clk_3v3(cpu25),.hw_power_good(FPGA_POWER_GOOD),.kel_cpurst_n(BUS_CPURST_N),
 .commissioning_arm(physical_arm),.fpga_ready_async(FPGA_READY),.fpga_quiescent_async(QUIESCENT_ACK),
 .kel_br_n(kel_br_n),.kel_bgack_n(kel_bgack_n),.kel_as_n(KEL_AS_N),.kel_ds_n(KEL_DS_N),
 .kel_dsack0_n(BUS_DSACK_N[0]),.kel_dsack1_n(BUS_DSACK_N[1]),.kel_sterm_n(BUS_STERM_N),
 .fpga_addr_request_n(ADDR_REQUEST_N),.fpga_data_request_n(DATA_REQUEST_N),.fpga_ctrl_request_n(CTRL_REQUEST_N),
 .fpga_hold_req(HOLD_REQ),.fpga_new_cycle_permit(NEW_CYCLE_PERMIT),.bg_assert(bg_assert),
 .addr_bank_enable(addr_bank_enable),.data_bank_enable(data_bank_enable),.ctrl_bank_enable(ctrl_bank_enable),
 .fault(cpld_fault),.interface_enable(interface_enable));


// Q37..Q39 enable one channel of U24, whose data input is tied low.
tri1 KEL_BG_N;
assign KEL_BG_N = (FPGA_POWER_GOOD && interface_enable && bg_assert) ? 1'b0 : 1'bz;
reg ext_drive=0,ext_read=0,ext_as_n=1,ext_ds_n=1,ext_owned=0;
reg [31:0] ext_address=0,ext_wdata=0;
assign KEL_A=ext_drive ? ext_address : 32'bz;
assign KEL_D=ext_drive && !ext_read ? ext_wdata : 32'bz;
assign shared_control=ext_drive ? {3'd5,2'd0,ext_read,ext_ds_n,ext_as_n,1'b0,1'b1} : 10'bz;
reg [31:0] ram[0:7];
wire mem_select=(KEL_A[31:5]===27'h2000000 && KEL_A[1:0]===0);
wire target_read=mem_select && !KEL_AS_N && !KEL_DS_N && shared_control[4];
assign KEL_D=target_read ? ram[KEL_A[4:2]] : 32'bz;
integer cpu_reads=0,cpu_writes=0,dma_reads=0,dma_writes=0,commits=0;
integer phase_ns=1,scenario=0, grants=0, drains=0,withdrawals=0,slot_held=0;
integer tas_reads=0,tas_writes=0;
reg initialized=0,post_reset=0,adversarial=0;
integer overlap_checks=0;
always @(KEL_BG_N or ext_owned or kel_bgack_n or addr_bank_enable or data_bank_enable or ctrl_bank_enable or ext_drive or kel_drive or DA_OE) begin
 // Resolve all continuous-assignment deltas at this simulation time.
 #0;
 if(initialized && (!KEL_BG_N || ext_owned)) begin
  overlap_checks=overlap_checks+1;
  must({addr_bank_enable,data_bank_enable,ctrl_bank_enable}===3'b000 && kel_drive===10'bz && DA_OE===32'd0,"Driver overlap on a grant/enable transition");
 end
end
always @(negedge PI_WR) if(initialized && PI_A==3'd3) commits=commits+1;

task automatic must(input bit value,input string desc);
 if(!value) $fatal(1,"%s [case=%0d time=%0t addr=%h dsack=%b hold=%b q=%b bg=%b ack=%b ready=%b]",desc,scenario,$time,KEL_A,BUS_DSACK_N,HOLD_REQ,QUIESCENT_ACK,KEL_BG_N,kel_bgack_n,FPGA_READY);
endtask
task automatic ticks(input integer n);
 repeat(n) @(negedge clk100);
 #2;
endtask
always @(posedge clk100) if(initialized) begin
 must(!((PI_D_OE & host_mask[23:8])!==0),"Both drivers on Pi D");
 if(!KEL_BG_N || ext_owned || !kel_bgack_n) begin
  must({addr_bank_enable,data_bank_enable,ctrl_bank_enable}===3'b000,"Card drives external-master bus");
  must(kel_drive===10'bz && DA_OE===32'd0,"Control or DA pad failure under grant");
 end
 if(ext_drive) begin
  must(ext_owned && !kel_bgack_n,"External master used bus without ownership");
  must(KEL_A===ext_address && (ext_read || KEL_D===ext_wdata),"External address/data conflict");
 end
 if(scenario==11 && tas_reads>0 && tas_writes==0) begin
  must(KEL_BG_N===1 && !ext_owned,"Grant during locked read-modify-write");
  must(KEL_RMC_N===0 && !QUIESCENT_ACK,"Lock released between TAS beats");
 end
 if(!ext_owned && !post_reset && !adversarial) must(!cpld_fault,"CPLD latched an arbitration fault");
end
integer ticks_on_bus=0;
reg served=0;
always @(negedge clk100) begin
 if(KEL_AS_N===0 && KEL_DS_N===0) begin
  ticks_on_bus=ticks_on_bus+1;
  if(ticks_on_bus==28) begin
   must(!served && mem_select && (^shared_control!==1'bx) && (^KEL_D!==1'bx),"Invalid target bus/address/data");
   must(shared_control[9:7]===5,"Unexpected FC");
   if(scenario==11 && !ext_owned) begin
    must(KEL_A==32'h40000010 && shared_control[6:5]===1 && shared_control[0]===0,"TAS address, size or lock");
    if(shared_control[4]) tas_reads=tas_reads+1;else tas_writes=tas_writes+1;
   end else must(shared_control[6:5]===0 && shared_control[0]===1,"Unexpected control word");
   if(!ext_owned) must({addr_bank_enable,data_bank_enable,ctrl_bank_enable}===3'b111,"CPU lost ownership mid-cycle");
   if(scenario==1 || scenario==2) if(!ext_owned) must(HOLD_REQ && KEL_BG_N===1'b1,"Request not held during in-flight cycle");
   if(shared_control[4]) begin if(ext_owned) dma_reads=dma_reads+1;else cpu_reads=cpu_reads+1; end
   else begin
    if(scenario==11 && !ext_owned) ram[KEL_A[4:2]][31:24]=KEL_D[31:24];
    else ram[KEL_A[4:2]]=KEL_D;
    if(ext_owned) dma_writes=dma_writes+1;else cpu_writes=cpu_writes+1;
   end
   served=1;
   BUS_DSACK_N=0;
  end
 end else begin
  BUS_DSACK_N=3;
  ticks_on_bus=0;
  served=0;
 end
end

task automatic acquire;
 integer t;
 begin
  for(t=0;t<480 && KEL_BG_N!==0;t=t+1) ticks(1);
  must(KEL_BG_N===0 && KEL_AS_N===1 && KEL_DS_N===1 && BUS_DSACK_N==3 && QUIESCENT_ACK,"Grant absent or before complete release");
  grants=grants+1;
  kel_bgack_n=0;
  ext_owned=1;
  ticks(9);
  kel_br_n=1;
  for(t=0;t<120 && KEL_BG_N!==1;t=t+1) ticks(1);
  must(KEL_BG_N===1 && HOLD_REQ && !NEW_CYCLE_PERMIT,"Grant not removed for acknowledged requester");
 end
endtask
task automatic relinquish;
 begin
  must(!ext_drive && KEL_AS_N===1 && BUS_DSACK_N==3,"External master left active handshake");
  ticks(5);ext_owned=0;kel_bgack_n=1;
 end
endtask
task automatic external_bus(input bit rd,input [31:0] addr,input [31:0] data);
 integer t;
 begin
  ext_address=addr; ext_wdata=data; ext_read=rd; ext_drive=1;
  ticks(3);ext_as_n=0;ext_ds_n=0;
  for(t=0;t<150 && BUS_DSACK_N!=0;t=t+1) ticks(1);
  must(BUS_DSACK_N==0 && KEL_D===data,"External RAM readback/write mismatch");
  ext_ds_n=1;ext_as_n=1;ticks(3);ext_drive=0;ticks(3);
 end
endtask
task automatic wait_requested_commit;
 integer begin_count,t;
 begin
  begin_count=commits;
  for(t=0;t<180000 && commits==begin_count;t=t+1) ticks(1);
  must(commits==begin_count+1 && ext_owned,"No real host COMMIT during DMA ownership");
  slot_held=slot_held+1;
 end
endtask
event start_case;
reg done_case=0,request_release=0;
initial forever begin
 @start_case;
 if(scenario==1 || scenario==2) begin
  wait(KEL_AS_N===0 && KEL_DS_N===0);#(phase_ns);kel_br_n=0;
  must(shared_control[4]==(scenario==1),"Unexpected CPU cycle");
  acquire;drains=drains+1;
  external_bus(1,32'h40000000,scenario==1 ? 32'h13579bdf : 32'h2468ace0);
  external_bus(0,32'h40000004,scenario==1 ? 32'hcafefeed : 32'hdeadbeef);
  relinquish;
 end else if(scenario==3 || scenario==5) begin
  #(phase_ns);kel_br_n=0;acquire;
  wait_requested_commit;
  if(scenario==3) begin
   external_bus(0,32'h40000008,32'hc0ffee03);
   external_bus(1,32'h40000008,32'hc0ffee03);
   ticks(400);relinquish;
  end else begin
   wait(request_release);
   if(post_reset) begin
    // During the group reset the external master voluntarily releases its bus.
    BUS_CPURST_N=0;ticks(30);relinquish;ticks(30);
    BUS_CPURST_N=1;
   end else relinquish;
  end
 end else if(scenario==11) begin
  wait(KEL_RMC_N===0 && KEL_AS_N===0 && KEL_DS_N===0 && shared_control[4]===1);
  #(phase_ns);kel_br_n=0;acquire;
  must(tas_reads==1 && tas_writes==1,"TAS not retired on physical pins before DMA grant");
  external_bus(1,32'h40000010,32'hd5555555);
  relinquish;
 end else if(scenario==4) begin
  #(phase_ns);kel_br_n=0;
  wait(KEL_BG_N===0);
  must(QUIESCENT_ACK && !ext_owned && kel_bgack_n,"Unexpected acknowledge in withdrawal");
  ticks(5);kel_br_n=1;
  wait(KEL_BG_N===1);
  withdrawals=withdrawals+1;
 end
 done_case=1;
end

integer cmd,span,fields,j;
reg [31:0] new_oe,new_value,levels;
initial begin
 if(!$value$plusargs("PHASE=%d",phase_ns)) phase_ns=1;
 for(j=0;j<8;j=j+1)ram[j]=32'h55555555;
 ticks(8);BUS_CPURST_N=1;pll_locked=1;
 ticks(300);must(FPGA_READY && NEW_CYCLE_PERMIT && !HOLD_REQ,"Initial ownership");
 initialized=1;
 forever begin
  fields=$fscanf('h80000000,"%d %h %h %d",cmd,new_oe,new_value,span);
  must(fields==4,"Host pipe ended");
  if((cmd>=1 && cmd<=5) || cmd==11) begin
   scenario=cmd;done_case=0;request_release=0;->start_case;
   if(cmd==3 || cmd==5) begin
    repeat(500) @(negedge clk100);#2;must(ext_owned,"External master did not acquire before submission");
   end
   $display("00000000");$fflush();
  end else if(cmd==6 || cmd==7) begin
   must(scenario==5 && ext_owned,"Bad late release command");
   post_reset=(cmd==7);request_release=1;
   ticks(1400);
   must(done_case,"Late grant release timed out");
   $display("00000000");$fflush();
  end else if(cmd==8) begin
   for(j=0;j<8000 && (!done_case || HOLD_REQ || !NEW_CYCLE_PERMIT);j=j+1)ticks(1);
   must(done_case && NEW_CYCLE_PERMIT && !HOLD_REQ && !cpld_fault,"Ownership not returned");
   scenario=0;$display("00000000");$fflush();
  end else if(cmd==10) begin
   // Illegal acknowledgement without /BR or /BG, no rival drives any KEL pin.
   // Allow the documented two-flop input synchronizer and registered outputs.
   must(!ext_owned && KEL_BG_N===1 && !cpld_fault && !HOLD_REQ,"Bad fault-injection precondition");
   adversarial=1;#(phase_ns);kel_bgack_n=0;
   ticks(120);
   must(cpld_fault && HOLD_REQ && !NEW_CYCLE_PERMIT && KEL_BG_N===1 &&
      !addr_bank_enable && !data_bank_enable && !ctrl_bank_enable,"Unsolicited BGACK did not isolate/flag the CPU");
   kel_bgack_n=1;ticks(120);
   must(cpld_fault && HOLD_REQ && !NEW_CYCLE_PERMIT,"Bus fault not latched until reset");
   $display("00000000");$fflush();
  end else if(cmd==9) begin
   $display("%0d %0d %0d %0d %0d %0d %0d %0d %0d %08h %0d",cpu_reads,cpu_writes,dma_reads,dma_writes,grants,drains,withdrawals,slot_held,commits,ram[3],overlap_checks);$fflush();$finish;
  end else begin
   must(cmd==0 && span>0 && span<=1000,"Bad MMIO command");
   host_mask=new_oe;host_value=new_value;
   ticks(span);
   if(!PI_RD) must(PI_D_OE===16'hffff && (^PI_D_IN!==1'bx),"Missing FPGA GPIO data");
   levels=host_mask & host_value;levels[2:0]=PI_IPL_N;levels[4]=PI_RESET_SENSE_N;levels[6]=PI_RD;levels[7]=PI_WR;
   for(j=0;j<16;j=j+1) levels[j+8]=host_mask[j+8] || PI_D_OE[j] ? PI_D_IN[j] : 0;
   $display("%08h",levels);$fflush();
  end
 end
end
endmodule
