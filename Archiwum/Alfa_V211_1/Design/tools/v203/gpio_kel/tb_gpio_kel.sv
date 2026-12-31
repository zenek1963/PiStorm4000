`timescale 1ns/1ps
// Independent black-box test. Uses public GPIO registers and physical outputs;
// no force/release, internal-state write, mocked transport, or DUT helper calls.
module tb_gpio_kel;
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
assign KEL_RMC_N = kel_drive[0];
assign KEL_CIOUT_N = kel_drive[1];
assign KEL_AS_N = kel_drive[2];
assign KEL_DS_N = kel_drive[3];

p4000_v198_cpld_top cpld(.cpu_clk_3v3(cpu25),.hw_power_good(FPGA_POWER_GOOD),.kel_cpurst_n(BUS_CPURST_N),
 .commissioning_arm(physical_arm),.fpga_ready_async(FPGA_READY),.fpga_quiescent_async(QUIESCENT_ACK),
 .kel_br_n(kel_br_n),.kel_bgack_n(kel_bgack_n),.kel_as_n(KEL_AS_N),.kel_ds_n(KEL_DS_N),
 .kel_dsack0_n(BUS_DSACK_N[0]),.kel_dsack1_n(BUS_DSACK_N[1]),.kel_sterm_n(BUS_STERM_N),
 .fpga_addr_request_n(ADDR_REQUEST_N),.fpga_data_request_n(DATA_REQUEST_N),.fpga_ctrl_request_n(CTRL_REQUEST_N),
 .fpga_hold_req(HOLD_REQ),.fpga_new_cycle_permit(NEW_CYCLE_PERMIT),.bg_assert(bg_assert),
 .addr_bank_enable(addr_bank_enable),.data_bank_enable(data_bank_enable),.ctrl_bank_enable(ctrl_bank_enable),
 .fault(cpld_fault),.interface_enable(interface_enable));


// A tiny substitute for the motherboard's ROM/RAM. Each synthetic 32-byte
// RAM window has its own backing store. Address decoding uses all 32 bits.
reg [7:0] ram [0:95];
function integer ram_index(input [31:0] a);
 begin
  case(a[31:5])
    (32'h40000000 >> 5): ram_index=a[4:0];
    (32'h41000000 >> 5): ram_index=32+a[4:0];
    (32'h42000000 >> 5): ram_index=64+a[4:0];
    default: ram_index=-1;
  endcase
 end
endfunction
function integer port_width(input [31:0] a);
 case(a[31:24])
  8'h41: port_width=2;
  8'h42: port_width=1;
  default: port_width=4;
 endcase
endfunction
function [7:0] get_byte(input [31:0] a);
 integer pos;
 begin
  pos=ram_index(a);
  if(pos>=0) get_byte=ram[pos];
  else case(a)
   0:get_byte=8'h07; 1:get_byte=8'hfe; 2:get_byte=8'hc3; 3:get_byte=8'h10;
   4:get_byte=8'h00; 5:get_byte=8'hf8; 6:get_byte=8'h12; 7:get_byte=8'h34;
   32'h00f81234:get_byte=8'h4e; 32'h00f81235:get_byte=8'h71;
   32'h00fffffc:get_byte=8'h01;32'h00fffffd:get_byte=8'h23;
   32'h00fffffe:get_byte=8'h45;32'h00ffffff:get_byte=8'h67;
   32'h01000000:get_byte=8'h89;32'h01000001:get_byte=8'hab;
   32'h01000002:get_byte=8'hcd;32'h01000003:get_byte=8'hef;
   default:get_byte=8'hxx;
  endcase
 end
endfunction
reg [31:0] read_data;
integer lane;
reg [31:0] beat_base;
always @* begin
 beat_base=KEL_A & ~(port_width(KEL_A)-1);
 read_data=32'hxxxxxxxx;
 for(lane=0;lane<port_width(KEL_A);lane=lane+1)
  read_data[31-8*lane-:8]=get_byte(beat_base+lane);
end
assign KEL_D=(!KEL_AS_N && MC_RW_OUT && data_bank_enable) ? read_data : 32'bz;

integer count=0, reads=0,writes=0,errors=0;
integer asserted_ticks=0, width, offset, payload, index, i;
integer expected_fc;

always @(negedge clk100) begin
 if(!KEL_AS_N && !KEL_DS_N) begin
  asserted_ticks=asserted_ticks+1;
  if(asserted_ticks==10) begin
   if(cpld_fault || ctrl_bank_enable!==1'b1 || addr_bank_enable!==1'b1 ||
       data_bank_enable!==1'b1 || CTRL_PAD_OE!==10'h3ff || (^KEL_A===1'bx))
    $fatal(1,"Bad physical bus enables/address: %h", KEL_A);
   expected_fc = KEL_A<8 ? 5 : KEL_A==32'h00f81234 ? 6 :
                 KEL_A[31:24]==8'h40 ? 5 : KEL_A[31:24]==8'h41 ? 1 :
                 KEL_A[31:24]==8'h42 ? 5 : 1;
   if((^kel_drive===1'bx) || kel_drive[9:7]!==expected_fc[2:0] || KEL_CIOUT_N!==1'b0 || KEL_RMC_N!==1'b1)
    $fatal(1,"Incorrect FC or control at %h",KEL_A);
   count=count+1;
   if(kel_drive[4]) reads=reads+1; else writes=writes+1;
   if(KEL_A==32'hbeef1000) begin BUS_BERR_N=0; errors=errors+1; end
   else begin
    width=port_width(KEL_A);
    offset=KEL_A & (width-1);
    payload=kel_drive[6:5]==0 ? 4 : kel_drive[6:5];
    if(payload>width-offset) payload=width-offset;
    BUS_DSACK_N=width==4 ? 0 : width==2 ? 1 : 2;
    for(i=0;i<payload;i=i+1) begin
     if ((^KEL_D[31-8*(offset+i)-:8])===1'bx)
      $fatal(1,"Floating or contended active byte at %h lane %0d",KEL_A,offset+i);
     if(!kel_drive[4]) begin
      index=ram_index(KEL_A+i);
      if(index<0) $fatal(1,"Unexpected write address %h",KEL_A+i);
      ram[index]=KEL_D[31-8*(offset+i)-:8];
     end
    end
   end
  end
 end else begin
  asserted_ticks=0;
  BUS_DSACK_N=3; BUS_BERR_N=1;
 end
end

integer cmd,timespan,fields,idx;
reg [31:0] new_oe,new_val,levels;
initial begin
 for(idx=0;idx<96;idx=idx+1) ram[idx]=8'h55;
 repeat(8) @(negedge clk100);
 BUS_CPURST_N=1;pll_locked=1;
 repeat(300) @(negedge clk100);
 if(!FPGA_READY || !NEW_CYCLE_PERMIT || HOLD_REQ || cpld_fault)
    $fatal(1,"CPLD commissioning failed in simulation");
 forever begin
  fields=$fscanf('h80000000,"%d %h %h %d",cmd,new_oe,new_val,timespan);
  if(fields!=4) $fatal(1,"Host closed unexpectedly");
  host_mask=new_oe;
  host_value=new_val;
  #1;
  if((PI_D_OE & host_mask[23:8])!==0) $fatal(1,"Both ends drive GPIO bus");
  if(!PI_RD && !PI_WR) $fatal(1,"Overlapping strobes");
  if(cmd==9) begin
   $display("%0d %0d %0d %0d",count,reads,writes,errors); $fflush(); $finish;
  end
  if(timespan<1 || timespan>1000) $fatal(1,"Invalid step");
  repeat(timespan) @(negedge clk100);
  #1;
  if(!PI_RD && ((PI_D_OE!==16'hffff) || (^PI_D_IN===1'bx)))
      $fatal(1,"Missing FPGA GPIO response");
  levels=host_mask & host_value;
  levels[2:0]=PI_IPL_N;
  levels[4]=PI_RESET_SENSE_N;
  levels[6]=PI_RD; levels[7]=PI_WR;
  for(idx=0;idx<16;idx=idx+1)
   levels[idx+8]=host_mask[idx+8] || PI_D_OE[idx] ? PI_D_IN[idx] : 0;
  $display("%08h",levels); $fflush();
 end
end
endmodule
