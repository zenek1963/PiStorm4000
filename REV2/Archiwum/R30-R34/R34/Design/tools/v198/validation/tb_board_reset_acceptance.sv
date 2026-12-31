`timescale 1ns/1ps
// Independent black-box test. Uses public GPIO registers and physical outputs;
// no force/release, internal-state write, mocked transport, or DUT helper calls.
module tb_board_reset_acceptance #(parameter CHECK_PI_CONTROL = 0, parameter CHECK_BERR_CLOCK = 0,
                                  parameter CHECK_HOLD_STERM = 0, parameter CHECK_ASYNC_PORT = 0,
                                  parameter CHECK_RW_SIZE = 0, parameter CHECK_FC = 0, parameter CHECK_IPL = 0,
                                  parameter CHECK_HALT = 0, parameter CHECK_CACHE = 0, parameter CHECK_RMC_RESET = 0);
reg clk100=0,cpu25=0,pll_locked=0,freeze_cpu=0;
// Actual PLL: CLKOUT0=25 MHz/0 deg, CLKOUT1=100 MHz/+90 deg.
// At each CPU edge the first fabric rising edge is 2.5 ns later.
initial begin #2.5; forever begin clk100=1; #5; clk100=0; #5; end end
always #20 if(!freeze_cpu) cpu25=~cpu25;
reg [2:0] PI_A=0;
reg [15:0] PI_D_IN=0;
reg PI_RD=1,PI_WR=1,PI_RESET_REQUEST=1;
wire [15:0] PI_D_OUT,PI_D_OE;
wire [2:0] PI_IPL_N;
wire PI_RESET_SENSE_N;
wire [31:0] DA_OUT,DA_OE;
wire ADDR_LE,ADDR_REQUEST_N,DATA_REQUEST_N,CTRL_REQUEST_N;
wire MC_AS_N_OUT,MC_DS_N_OUT,MC_RW_OUT,MC_RMC_N_OUT,MC_CIOUT_N_OUT;
reg BUS_CIIN_N=1;
integer cache_mode=0;
integer cache_strobes=0;
// External pad value from the output and enable in the board's pin manifest.
wire ciout_pad = CTRL_PAD_OE[1] ? MC_CIOUT_N_OUT : 1'bz;
always @(negedge MC_AS_N_OUT)
 if (CHECK_CACHE && CTRL_PAD_OE != 0) cache_strobes=cache_strobes+1;
reg berr_n=1, sterm_n=1, halt_n=1;
reg [31:0] da_input=0;
reg [1:0] dsack_n=3;
wire [1:0] MC_SIZE_OUT;
wire [2:0] MC_FC_OUT;
reg BUS_CPURST_N=1,BUS_RESET_SENSE_N=1;
reg [2:0] BUS_IPL_N=7;
reg FPGA_POWER_GOOD=1,HOLD_REQ=0,NEW_CYCLE_PERMIT=1;
wire QUIESCENT_ACK,FPGA_READY,RESET_REQUEST,pll_reset_n;
wire [9:0] CTRL_PAD_OE;
wire PI_CONFIG_DONE;
p4000_v198_fpga_top dut(.*,
 .DA_IN(da_input),.BUS_DSACK_N(dsack_n),.BUS_STERM_N(sterm_n),.BUS_BERR_N(berr_n),
 .BUS_HALT_N(halt_n),.BUS_AVEC_N(1'b1));
integer checks=0,scenarios=0;
reg [15:0] status;
task check(input bit ok,input string why);
 begin checks=checks+1;if(!ok)begin $display("RESET_ACCEPT_FAIL|t=%0t|%s",$time,why);$fatal(1);end end
endtask
task ticks(input integer n);begin repeat(n) @(negedge clk100);end endtask
task gpio_write(input [2:0] address,input [15:0] data);
 begin
  @(negedge clk100);PI_RD=1;PI_WR=1;PI_A=address;PI_D_IN=data;
  ticks(8);PI_WR=0;ticks(8);PI_WR=1;ticks(8);
 end
endtask
task gpio_read(input [2:0] address,output [15:0] value);
 begin
  @(negedge clk100);PI_A=address;PI_WR=1;PI_RD=0;ticks(8);
  check(PI_D_OE===16'hffff,"read data output enable");value=PI_D_OUT;
  PI_RD=1;ticks(8);check(PI_D_OE===16'h0000,"read data output released");
 end
endtask
task get_status;
 begin gpio_write(7,16'd3);gpio_read(7,status);end
endtask
task idle_outputs;
 begin
  check(DA_OE===0 && !ADDR_LE && ADDR_REQUEST_N && DATA_REQUEST_N && CTRL_REQUEST_N && !CTRL_PAD_OE,
        "disarmed reset must keep address/data/control outputs isolated");
 end
endtask
task pass(input string why);begin scenarios=scenarios+1;$display("RESET_ACCEPT_SCENARIO|%0d|%s",scenarios,why);end endtask
// Exercise A0 and WR through the public register interface and all eight encoded IPL values.
task verify_pi_controls;
 reg [15:0] value;
 begin
  for (integer code = 0; code < 8; code = code + 1) begin
   BUS_IPL_N = code[2:0];
   ticks(8);
   check(PI_IPL_N === code[2:0], "stable IPL encoding");
  end
  BUS_IPL_N=3; ticks(1); BUS_IPL_N=7;
  repeat (8) begin ticks(1); check(PI_IPL_N === 7, "one-cycle IPL2 glitch suppressed"); end
  gpio_write(7, 0);
  gpio_read(7, value); check(value === 16'h5034, "page zero returns ABI ID");
  PI_RD=1; PI_WR=1; PI_A=7; PI_D_IN=1; ticks(12);
  gpio_read(7, value); check(value === 16'h5034, "idle WR cannot change the page");
  gpio_write(7, 1);
  gpio_read(6, value); check(value === 16'h0000, "A0 low selects empty address extension");
  gpio_read(7, value); check(value === 16'h0001, "A0 high selects written ABI draft page");
  gpio_write(7, 0);
  $display("PI_CONTROL_PASS ipl_codes=8 glitch_filtered=1 wr_idle=1 wr_active=1 adjacent_registers=2");
 end
endtask
// A Pi read is admitted through the public host registers. Drive errors only at
// the physical bus inputs and read the completed slot back through the same ABI.
task check_read_result(input integer mode);
 reg [15:0] value;
 reg [2:0] expected;
 begin
  expected = (mode == 0) ? 3'd1 : 3'd2;
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  check(FPGA_READY === 1'b1, "25 MHz marker qualifies bus operation");
  if (mode == 0) begin
   berr_n=0; ticks(3); berr_n=1; ticks(10);
  end
  gpio_write(7,16'ha101);
  gpio_write(6,16'h8000);
  gpio_write(2,16'h4000);
  fork
   gpio_write(3,16'h2c00);
   begin
    wait (MC_AS_N_OUT === 0 && CTRL_PAD_OE != 0);
    @(negedge clk100);
    if (mode == 0) begin
     dsack_n=0;
    end else if (mode == 1) begin
     // Pulse falls entirely between fabric rising edges.
     #1; berr_n=0; #2; berr_n=1;
    end else begin
     dsack_n=0; berr_n=0;
    end
    wait (MC_AS_N_OUT === 1);
    @(negedge clk100); berr_n=1; dsack_n=3;
   end
  join
  ticks(80);
  gpio_write(7,16'd5); gpio_read(7,value);
  check(value[1:0] === 2'b10 && value[10:8] === expected, "completed bus result code");
  gpio_write(7,16'd7); gpio_read(7,value);
  check(value === 16'd1, "one completion per read");
  check(ADDR_REQUEST_N && DATA_REQUEST_N && CTRL_REQUEST_N && CTRL_PAD_OE===0,
        "clocked bus cycle releases all pad drivers");
  $display("BERR_CYCLE_PASS mode=%0d result=%0d",mode,expected);
 end
endtask
integer halt_strobes=0;
always @(negedge MC_AS_N_OUT) if (CHECK_HALT && CTRL_PAD_OE != 0) halt_strobes=halt_strobes+1;

// Drive the physical HALT input. A lone HALT in a live cycle must still wait
// for termination. Read the completion through the public host registers.
task check_halt(input integer mode, input bit is_read);
 reg [15:0] value;
 reg [2:0] expected;
 integer before_as;
 begin
  expected=(mode==0) ? 3'd1 : 3'd4;
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  gpio_write(7,16'ha101);
  gpio_write(6,16'h8000); gpio_write(2,16'h4000);
  if (!is_read) begin gpio_write(0,16'h7654); gpio_write(1,16'h3210); end
  before_as=halt_strobes;
  fork
   gpio_write(3,is_read ? 16'h2c00 : 16'h2800);
   begin
    wait (MC_AS_N_OUT===0 && CTRL_PAD_OE!=0);
    check(MC_RW_OUT===is_read, "HALT test observed requested direction");
    @(negedge clk100);
    case (mode)
     1: halt_n=0;
     2: begin halt_n=0; berr_n=0; end
     3: begin #1; halt_n=0; #2; halt_n=1; end
    endcase
    if (mode!=2) begin
     repeat (15) begin ticks(1); check(MC_AS_N_OUT===0, "cycle waits for DSACK"); end
     dsack_n=0;
    end
    wait (MC_AS_N_OUT===1);
    @(negedge clk100); halt_n=1; berr_n=1; dsack_n=3;
   end
  join
  ticks(80);
  gpio_write(7,16'd5); gpio_read(7,value);
  check(value[1:0]===2'b10 && value[10:8]===expected, "host HALT completion status");
  gpio_write(7,16'd7); gpio_read(7,value);
  check(value===16'd1 && halt_strobes-before_as==1, "one strobe and one HALT completion");
  idle_outputs;
  $display("HALT_PASS mode=%0d read=%0d result=%0d strobes=1 completions=1",mode,is_read,expected);
 end
endtask
// Queue a real GPIO request with HOLD high. Verify that only a sampled STERM
// can complete it after the barrier releases. DSACK and BERR remain inactive.
task check_hold_sterm(input bit is_read);
 reg [15:0] value;
 begin
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  gpio_write(7,16'ha101);
  HOLD_REQ=1; ticks(12);
  check(QUIESCENT_ACK === 1, "idle FPGA acknowledges HOLD");
  gpio_write(6,16'h8000); gpio_write(2,16'h4000);
  if (!is_read) begin
   gpio_write(0,16'h7654); gpio_write(1,16'h3210);
  end
  gpio_write(3,is_read ? 16'h2c00 : 16'h2800);
  repeat (12) begin
   ticks(1);
   check(QUIESCENT_ACK && CTRL_PAD_OE===0 && DA_OE===0 && MC_AS_N_OUT,
         "queued request stays off bus during HOLD");
  end
  HOLD_REQ=0;
  wait (MC_AS_N_OUT === 0 && CTRL_PAD_OE != 0);
  check(MC_RW_OUT === is_read, "requested bus direction");
  @(negedge cpu25); #5; sterm_n=0; #5; sterm_n=1;
  repeat (5) begin
   @(negedge cpu25);
   check(MC_AS_N_OUT === 0 && CTRL_PAD_OE != 0, "STERM outside sampling window ignored");
  end
  sterm_n=0;
  wait (MC_AS_N_OUT === 1);
  @(negedge clk100); sterm_n=1; ticks(80);
  gpio_write(7,16'd5); gpio_read(7,value);
  check(value[1:0]===2'b10 && value[10:8]===3'd1, "successful synchronous termination");
  gpio_write(7,16'd7); gpio_read(7,value);
  check(value===16'd1, "exactly one completion");
  idle_outputs;
  $display("HOLD_STERM_PASS read=%0d queued=1 pulse_ignored=1 completions=1", is_read);
 end
endtask
wire rmc_at_pad = CTRL_PAD_OE[0] ? MC_RMC_N_OUT : 1'bz;
bit monitor_tas_lock=0;
integer rmc_strobes=0, tas_gap_samples=0, latch_events=0;
always @(negedge MC_AS_N_OUT) if (CHECK_RMC_RESET && CTRL_PAD_OE[0]) rmc_strobes=rmc_strobes+1;
always @(posedge ADDR_LE) if (CHECK_RMC_RESET) latch_events=latch_events+1;
always @(negedge clk100) if (monitor_tas_lock) begin
 check(rmc_at_pad===0 && CTRL_REQUEST_N===0 && ADDR_REQUEST_N===0,
       "locked TAS keeps RMC driven and address/control banks connected");
 if (MC_AS_N_OUT) tas_gap_samples=tas_gap_samples+1;
end

// The two directions of one TAS use the same latched byte address.
task check_tas(input integer offset, input bit supervisor, input bit abort_on_read);
 reg [7:0] old_byte;
 reg [15:0] value, command;
 integer initial_as, initial_latches, initial_gap;
 begin
  old_byte=supervisor ? (8'hb0+offset) : (8'h24+offset);
  command=supervisor ? 16'hac00 : 16'h8c00;
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  check(BUS_CPURST_N && BUS_RESET_SENSE_N && PI_RESET_SENSE_N, "reset inputs released before TAS");
  gpio_write(7,16'ha101);
  gpio_write(6,16'h8000); gpio_write(2,16'h4000+offset);
  initial_as=rmc_strobes; initial_latches=latch_events; initial_gap=tas_gap_samples;
  fork
   gpio_write(3,command);
   begin
    @(posedge ADDR_LE); @(negedge clk100);
    check({DA_OUT[0],DA_OUT[1]}===offset[1:0] && DA_OE===32'hffffffff, "TAS byte address latched");
    wait (MC_AS_N_OUT===0 && CTRL_PAD_OE[0]);
    ticks(1);
    check(MC_RW_OUT===1 && !MC_DS_N_OUT && DA_OE===0 && rmc_at_pad===0, "locked TAS read");
    check(MC_FC_OUT===(supervisor ? 3'd5 : 3'd1), "TAS read function code");
    if (abort_on_read) begin
     BUS_RESET_SENSE_N=0;
     ticks(3);
     check(BUS_CPURST_N && !PI_RESET_SENSE_N && MC_AS_N_OUT && MC_RMC_N_OUT,
           "reset sense alone aborts TAS and reaches Pi");
     ticks(80); idle_outputs;
     check(rmc_at_pad===1'bz, "reset releases RMC pad");
     BUS_RESET_SENSE_N=1; ticks(8);
     check(PI_RESET_SENSE_N, "reset release is forwarded");
    end else begin
     monitor_tas_lock=1;
     da_input=32'h5aa55aa5;
     da_input[(3-offset)*8+:8]=old_byte;
     ticks(12); dsack_n=2'b00;
     wait (MC_AS_N_OUT===1); ticks(1); dsack_n=3; da_input=0;
     wait (MC_AS_N_OUT===0 && CTRL_PAD_OE[0]);
     wait (MC_DS_N_OUT===0); ticks(1);
     check(!MC_RW_OUT && MC_FC_OUT===(supervisor ? 3'd5 : 3'd1) && DA_OE===32'hffffffff,
           "TAS switches to write on the same address");
     check(DA_OUT[(3-offset)*8+:8]===(old_byte|8'h80), "TAS sets bit seven on selected lane");
     ticks(12); dsack_n=2'b00;
     wait (MC_AS_N_OUT===1); monitor_tas_lock=0;
     ticks(1); dsack_n=3;
    end
   end
  join
  ticks(80); idle_outputs;
  check(!monitor_tas_lock && rmc_at_pad===1'bz, "RMC released after descriptor");
  check(latch_events-initial_latches==1, "TAS latches its address once");
  if (abort_on_read) begin
   check(rmc_strobes-initial_as==1, "reset prevents TAS write and replay");
   $display("RESET_TAS_PASS cpurst_high=1 read_strobes=1 write_strobes=0 lock_released=1");
  end else begin
   check(rmc_strobes-initial_as==2 && tas_gap_samples>initial_gap, "two strobes separated by locked gap");
   gpio_write(7,16'd5); gpio_read(7,value);
   check(value[1:0]===2'b10 && value[10:8]===3'd1, "TAS succeeded");
   gpio_read(0,value); check(value==={8'd0,old_byte}, "host receives original byte");
   gpio_write(7,16'd7); gpio_read(7,value);
   check(value===16'd1, "single TAS completion");
   $display("RMC_TAS_PASS offset=%0d fc=%0d old=%02x new=%02x strobes=2 completions=1",
            offset,supervisor ? 5 : 1,old_byte,old_byte|8'h80);
  end
 end
endtask

task check_reset_feedback;
 begin
  // Change only RESET_SENSE. Both edges must take two fabric samples.
  BUS_CPURST_N=1; PI_RESET_REQUEST=0; ticks(8);
  for (integer level=0; level<=1; level=level+1) begin
   BUS_RESET_SENSE_N=level[0]; ticks(1);
   check(PI_RESET_SENSE_N===!level[0], "no direct combinational reset echo");
   ticks(1); check(PI_RESET_SENSE_N===level[0] && !RESET_REQUEST, "two-stage feedback to PI");
   ticks(4);
  end
  $display("RESET_FEEDBACK_PASS cpurst_high=1 edges=2 sync_ticks=2");
 end
endtask

// Model a big-endian memory port at the external bus pins. Read and write
// payloads are staged exclusively through the host GPIO registers.
task check_async_port(input integer port_bytes, input bit is_read,
                      input integer operand_bytes, input integer start_offset,
                      input [2:0] function_code=3'd5);
 localparam [31:0] pattern = 32'h3ac7956e;
 reg [31:0] expected_data;
 reg [15:0] command;
 reg [1:0] expected_size;
 reg [7:0] byte_value;
 reg [15:0] status_word, high_word, low_word;
 integer offset, beats, in_port, count, lane, first_strobe;
 begin
  beats=0; first_strobe=cache_strobes;
  command=is_read ? 16'h0400 : 16'h0000;
  command[13:11]=function_code;
  case (operand_bytes)
   1: begin command[9:8]=0; expected_data=pattern & 32'hff; end
   2: begin command[9:8]=1; expected_data=pattern & 32'hffff; end
   4: begin command[9:8]=3; expected_data=pattern; end
   default: $fatal(1,"invalid operand");
  endcase
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  if (CHECK_CACHE) begin
   BUS_CIIN_N=cache_mode[0];
   check(ciout_pad===1'bz && CTRL_REQUEST_N, "CIOUT isolated before host request");
  end
  gpio_write(7,16'ha101);
  gpio_write(6,16'h8000); gpio_write(2,16'h4000 + start_offset);
  if (!is_read) begin
   gpio_write(0,pattern[15:0]); gpio_write(1,pattern[31:16]);
  end
  fork
   gpio_write(3,command);
   begin
    offset=0;
    while (offset<operand_bytes) begin
     in_port=(start_offset+offset) % port_bytes;
     count=port_bytes-in_port;
     if (count>operand_bytes-offset) count=operand_bytes-offset;
     // Physical SIZ1:SIZ0 encodes bytes remaining, with 00 for four.
     expected_size=operand_bytes-offset;
     wait (MC_AS_N_OUT === 0 && CTRL_PAD_OE != 0);
     @(negedge clk100);
     if (CHECK_CACHE)
      check(ciout_pad===1'b0 && !CTRL_REQUEST_N, "CIOUT driven low at address strobe");
     if (CHECK_RMC_RESET) check(rmc_at_pad===1 && !CTRL_REQUEST_N, "ordinary transfer leaves RMC inactive");
     check(MC_FC_OUT === function_code, "FC2:FC0 at address strobe");
     check(MC_RW_OUT === is_read && MC_SIZE_OUT === expected_size,
           "RW and SIZ at address strobe");
     check(MC_DS_N_OUT === !is_read, "read DS accompanies AS, write DS initially high");
     wait (MC_DS_N_OUT === 0);
     if (is_read) begin
      da_input=32'hdeadbeef;
      check(DA_OE===0, "FPGA releases read lanes");
     end else check(DA_OE===32'hffffffff, "FPGA drives write lanes");
     for (integer j=0; j<count; j=j+1) begin
      lane=3-in_port-j;
      byte_value=expected_data >> (8*(operand_bytes-offset-j-1));
      if (is_read) da_input[8*lane+:8]=byte_value;
      else check(DA_OUT[8*lane+:8]===byte_value, "write byte on selected data lane");
     end
     // DSACK=11 must leave this beat active in both directions.
     for (integer wait_tick=0; wait_tick<16; wait_tick=wait_tick+1) begin
      @(negedge clk100);
      if (CHECK_CACHE) begin
       check(ciout_pad===1'b0 && !CTRL_REQUEST_N, "CIOUT remains driven across wait states");
       if (cache_mode>=2 && (wait_tick==3 || wait_tick==11)) BUS_CIIN_N=~BUS_CIIN_N;
      end
      check(MC_FC_OUT === function_code, "FC2:FC0 stable during DSACK wait");
      check(MC_RW_OUT===is_read && MC_SIZE_OUT===expected_size, "stable RW and SIZ during wait");
      check(!MC_AS_N_OUT && !MC_DS_N_OUT && CTRL_PAD_OE != 0, "wait states retain AS and DS");
     end
     case (port_bytes)
      1: dsack_n=2'b10;
      2: dsack_n=2'b01;
      4: begin dsack_n=2'b01; #7; dsack_n=2'b00; end
     endcase
     wait (MC_AS_N_OUT === 1);
     @(negedge clk100);
     check(MC_DS_N_OUT === 1, "both strobes released after ACK");
     dsack_n=2'b11; da_input=0; beats=beats+1; offset=offset+count;
    end
   end
  join
  ticks(80);
  gpio_write(7,16'd5); gpio_read(7,status_word);
  check(status_word[1:0]===2'b10 && status_word[10:8]===3'd1, "host sees successful completion");
  gpio_write(7,16'd7); gpio_read(7,status_word);
  check(status_word===16'd1, "one completion per request");
  if (is_read) begin
   gpio_read(0,low_word); gpio_read(1,high_word);
   check({high_word,low_word} === expected_data, "host receives the requested bytes in order");
  end
  idle_outputs;
  if (CHECK_CACHE) begin
   check(ciout_pad===1'bz && CTRL_REQUEST_N, "CIOUT released after completion");
   check(cache_strobes-first_strobe==4/port_bytes && beats==4/port_bytes,
         "exactly the expected physical strobes per longword");
   $display("CACHE_PASS mode=%0d read=%0d port=%0d beats=%0d completions=1",cache_mode,is_read,8*port_bytes,beats);
  end else if (CHECK_FC)
   $display("FC_MEMORY_PASS fc=%0d read=%0d port=%0d beats=%0d",function_code,is_read,8*port_bytes,beats);
  else if (CHECK_RW_SIZE)
   $display("RW_SIZE_PASS bytes=%0d offset=%0d port=%0d read=%0d beats=%0d",operand_bytes,start_offset,8*port_bytes,is_read,beats);
  else $display("ASYNC_PORT_PASS width=%0d read=%0d beats=%0d completions=1",8*port_bytes,is_read,beats);
 end
endtask
// The interrupt acknowledge descriptor carries FC=111 and the IRQ level in A3:A1.
task check_fc_iack(input integer level, input bit sample_ipl = 0);
 reg [2:0] requested_level;
 reg [15:0] value;
 reg [7:0] vector_byte;
 begin
  vector_byte=8'h48+level;
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  requested_level=level[2:0];
  if (sample_ipl) begin
   BUS_IPL_N=~level[2:0]; ticks(8);
   requested_level=~PI_IPL_N;
   check(requested_level===level[2:0], "host decodes active-low interrupt level");
  end
  gpio_write(7,16'ha101);
  gpio_write(6,16'h80ff); gpio_write(2,16'hfff1 + 2*requested_level);
  fork
   gpio_write(3,16'h7cff);
   begin
    @(posedge ADDR_LE); @(negedge clk100);
    check({DA_OE[7],DA_OE[6],DA_OE[0]}===3'b111, "IACK address outputs enabled");
    check({DA_OUT[7],DA_OUT[6],DA_OUT[0]}===level[2:0], "IRQ level on latched A3:A1");
   end
   begin
    wait (MC_AS_N_OUT === 0 && CTRL_PAD_OE != 0);
    repeat (16) begin
     @(negedge clk100);
     check(MC_FC_OUT===3'b111 && MC_RW_OUT && !MC_DS_N_OUT && !MC_AS_N_OUT && CTRL_PAD_OE!=0,
           "CPU-space FC during interrupt acknowledge");
    end
    da_input={vector_byte,24'h35a6c7}; dsack_n=2'b10;
    wait (MC_AS_N_OUT === 1);
    @(negedge clk100); dsack_n=2'b11; da_input=0;
   end
  join
  ticks(80);
  gpio_write(7,16'd5); gpio_read(7,value);
  check(value[1:0]===2'b10 && value[10:8]===3'd1, "IACK success");
  gpio_read(0,value); check(value==={8'd0,vector_byte}, "IACK vector at host");
  gpio_write(7,16'd7); gpio_read(7,value); check(value===16'd1, "single IACK completion");
  idle_outputs;
  if (sample_ipl) $display("IPL_IACK_PASS level=%0d vector=%0d",level,vector_byte);
  else $display("FC_IACK_PASS level=%0d vector=%0d",level,vector_byte);
 end
endtask

task check_ipl_filter;
 reg [2:0] old_code, new_code;
 integer transitions, glitches;
 begin
  transitions=0; glitches=0;
  for (integer from_level=0; from_level<8; from_level=from_level+1)
   for (integer to_level=0; to_level<8; to_level=to_level+1)
    if (from_level!=to_level) begin
     old_code=~from_level[2:0]; new_code=~to_level[2:0];
     BUS_IPL_N=old_code; ticks(8);
     check(PI_IPL_N===old_code, "original IRQ level");
     BUS_IPL_N=new_code; ticks(1);
     check(PI_IPL_N===old_code, "single sample must not change IRQ");
     BUS_IPL_N=old_code;
     repeat (8) begin ticks(1); check(PI_IPL_N===old_code, "single-sample glitch rejected"); end
     glitches=glitches+1;
     BUS_IPL_N=new_code;
     begin : observe_transition
      reg arrived;
      arrived=0;
      repeat (8) begin
       ticks(1);
       check(PI_IPL_N===new_code || (!arrived && PI_IPL_N===old_code), "no false level or bounce");
       if (PI_IPL_N===new_code) arrived=1;
      end
      check(arrived, "stable request propagated");
     end
     transitions=transitions+1;
    end
  BUS_IPL_N=3'b000; ticks(8);
  check(PI_IPL_N===3'b000, "level seven active before reset");
  pll_locked=0; ticks(4);
  check(PI_IPL_N===3'b111, "idle interrupt outputs during reset");
  pll_locked=1; ticks(100);
  check(PI_IPL_N===3'b000, "pending interrupt reappears after reset");
  $display("IPL_FILTER_PASS codes=8 transitions=%0d glitches=%0d reset_recovery=1",transitions,glitches);
 end
endtask

integer observed_as=0;
always @(negedge MC_AS_N_OUT) if (CHECK_FC && CTRL_PAD_OE != 0) observed_as=observed_as+1;

task check_rejected_fc(input [2:0] fc);
 reg [15:0] command, value;
 integer initial_as;
 begin
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  gpio_write(7,16'ha101);
  gpio_write(6,16'h8000); gpio_write(2,16'h4000);
  command=16'h0400; command[13:11]=fc;
  initial_as=observed_as;
  gpio_write(3,command); ticks(120);
  gpio_write(7,16'd5); gpio_read(7,value);
  check(value[1:0]===2'b10 && value[10:8]===3'd4, "unsupported ordinary FC reports engine error");
  check(observed_as==initial_as, "unsupported FC must not assert AS");
  idle_outputs;
  $display("FC_REJECT_PASS fc=%0d bus_cycles=0",fc);
 end
endtask
initial begin
 ticks(4);pll_locked=1;ticks(100);
 if (CHECK_RMC_RESET) begin
  check_reset_feedback;
  check_async_port(4,1,1,0); check_async_port(4,0,1,0);
  for (integer offset=0;offset<4;offset=offset+1) begin
   check_tas(offset,0,0); check_tas(offset,1,0);
  end
  check_tas(0,0,1);
  $finish;
 end
 if (CHECK_CACHE) begin
  for (cache_mode=0; cache_mode<4; cache_mode=cache_mode+1)
   for (integer width=1; width<=4; width=width*2) begin
    check_async_port(width,1,4,0); check_async_port(width,0,4,0);
   end
  check(cache_strobes==56, "cache test bus strobe count");
  $display("CACHE_SUMMARY requests=24 strobes=%0d",cache_strobes);
  $finish;
 end
 if (CHECK_HALT) begin
  for (integer mode=0; mode<4; mode=mode+1) begin check_halt(mode,1); check_halt(mode,0); end
  $finish;
 end
 if (CHECK_IPL) begin
  check_ipl_filter;
  for (integer level=1; level<=7; level=level+1) check_fc_iack(level,1);
  $finish;
 end
 if (CHECK_FC) begin
  for (integer fc=0; fc<8; fc=fc+1) begin
   if (fc==1 || fc==2 || fc==5 || fc==6) begin
    for (integer width=1; width<=4; width=width*4) begin
     check_async_port(width,1,4,0,fc); check_async_port(width,0,4,0,fc);
    end
   end else check_rejected_fc(fc);
  end
  for (integer level=1; level<=7; level=level+1) check_fc_iack(level);
  check(observed_as==47, "40 memory beats and 7 IACK strobes on the bus");
  $display("FC_STROBES_PASS accepted_bus_cycles=%0d",observed_as);
  $finish;
 end
 if (CHECK_RW_SIZE) begin
  for (integer bytes=1; bytes<=4; bytes=bytes*2)
   for (integer offset=0; offset<4; offset=offset+1)
    for (integer width=1; width<=4; width=width*2) begin
     check_async_port(width,1,bytes,offset); check_async_port(width,0,bytes,offset);
    end
  $finish;
 end
 if (CHECK_ASYNC_PORT) begin
  for (integer width=1; width<=4; width=width*2) begin
   check_async_port(width,1,4,0); check_async_port(width,0,4,0);
  end
  $finish;
 end
 if (CHECK_HOLD_STERM) begin
  check_hold_sterm(1); check_hold_sterm(0); $finish;
 end
 if (CHECK_BERR_CLOCK) begin
  for (integer mode = 0; mode < 3; mode = mode + 1) check_read_result(mode);
  freeze_cpu=1; ticks(12); check(FPGA_READY===0, "missing 25 MHz marker inhibits ready");
  freeze_cpu=0; ticks(40); check(FPGA_READY===0, "clock fault stays latched");
  pll_locked=0; ticks(4); pll_locked=1; ticks(100);
  check(FPGA_READY===1, "fresh lock requalifies reference");
  $display("BERR_CLOCK_PASS reads=3 normal=1 bus_errors=2 clock_stop=1 relock=1");
  $finish;
 end
 if (CHECK_PI_CONTROL) verify_pi_controls;
 check(FPGA_READY,"valid related clocks and PG qualify ready");
 check(!RESET_REQUEST,"power-on GPIO high must not request reset");idle_outputs;
 get_status;check(!status[0]&&!status[1]&&status[14],"startup disarmed, nonfatal, commissionable");
 pass("startup high inhibited");
 PI_RESET_REQUEST=0;ticks(10);PI_RESET_REQUEST=1;ticks(10);
 check(RESET_REQUEST,"low then high while safely disarmed requests reset");
 BUS_CPURST_N=0;BUS_RESET_SENSE_N=0;ticks(30);
 check(RESET_REQUEST,"reset request held through its own reset feedback");
 check(!PI_RESET_SENSE_N,"motherboard reset sense reaches Pi");idle_outputs;
 get_status;check(!status[0]&&!status[1]&&!status[14],"requested motherboard reset remains disarmed and nonfatal");
 PI_RESET_REQUEST=0;ticks(10);check(!RESET_REQUEST,"GPIO low releases request");
 BUS_CPURST_N=1;BUS_RESET_SENSE_N=1;ticks(20);
 get_status;check(!status[0]&&!status[1]&&status[14],"reset release does not arm host automatically");
 pass("request survives motherboard feedback and release remains disarmed");
 gpio_write(7,16'ha101);get_status;check(status[0]&&!status[1],"explicit ARM accepted");
 PI_RESET_REQUEST=1;ticks(20);check(!RESET_REQUEST,"armed reset request rejected");
 gpio_write(7,16'ha100);get_status;check(!status[0]&&!status[1],"clean DISARM accepted");
 ticks(20);check(!RESET_REQUEST,"unsafe edge never replays after later DISARM");
 PI_RESET_REQUEST=0;ticks(10);PI_RESET_REQUEST=1;ticks(10);
 check(RESET_REQUEST,"new low-high retry after DISARM accepted");
 PI_RESET_REQUEST=0;ticks(10);pass("unsafe armed edge requires explicit low retry");
 BUS_IPL_N=3;ticks(10);check(PI_IPL_N===3,"stable IPL forwarded");
 BUS_IPL_N=7;ticks(10);check(PI_IPL_N===7,"IPL release forwarded");pass("IPL stable states forwarded");
 PI_RESET_REQUEST=1;ticks(10);check(RESET_REQUEST,"reset request before PG loss");
 @(negedge clk100);#1 FPGA_POWER_GOOD=0;#1;
 check(!FPGA_READY && !RESET_REQUEST,"asynchronous PG fall inhibits READY and reset request");
 idle_outputs;#1 FPGA_POWER_GOOD=1;ticks(60);
 check(!FPGA_READY && !RESET_REQUEST,"short PG glitch remains latched and cannot replay request");
 pass("short asynchronous PG pulse inhibits and latches");
 pll_locked=0;ticks(4);pll_locked=1;ticks(100);
 check(FPGA_READY && !RESET_REQUEST,"new common reset recovers PG but startup-high reset stays inhibited");
 get_status;check(!status[0]&&!status[1],"common reset requires fresh ARM");idle_outputs;
 pass("new common reset does not replay reset or ARM");
 freeze_cpu=1;ticks(12);
 check(!FPGA_READY,"missing related CPU marker while fabric runs inhibits READY");idle_outputs;
 freeze_cpu=0;ticks(50);check(!FPGA_READY,"restored CPU marker cannot clear latched power/clock fault");
 pass("malformed related phase fails closed while fabric clock runs");
 pll_locked=0;#1;check(!FPGA_READY&&!RESET_REQUEST,"PLL lock loss asynchronously clears board permission");
 ticks(4);pll_locked=1;ticks(100);
 check(FPGA_READY,"new PLL lock and valid phase requalify board");get_status;
 check(!status[0]&&!status[1],"PLL recovery still requires explicit fresh ARM");
 pass("PLL loss and fresh-lock recovery");
 $display("RESET_ACCEPT_PASS|scenarios=%0d|checks=%0d",scenarios,checks);$finish;
end
initial begin #1000000;$fatal(1,"black-box reset test timeout");end
endmodule
