`timescale 1ns/1ps
// Actual marker + collector + cycle engine. Stimuli are at FPGA fabric ports;
// no external-buffer, pad, PLL analog or metastability timing is inferred.
// NXP MC68030EC #48: at 25 MHz asynchronous BERR/HALT may follow first DSACK
// by 25 ns. MC68030UM 7.5.1 also describes BERR at the next falling clock edge
// after recognized STERM. Arbitrarily late errors are not a protocol promise.
module tb_late_response_errors;
reg clk100=0,cpu25=0,pll_locked=0;
initial begin #2.5;forever begin clk100=1;#5;clk100=0;#5;end end
always #20 cpu25=~cpu25;
wire reset_n,phase_rise,phase_fall,qualified,phase_fault;
p4000_v198_clock_reset clock_path(.*);
reg req_valid=0,req_read=1;
wire req_ready,pad_prepare,done,active,sticky_fault;
wire [2:0] result,completed_bytes,completed_subcycles;
wire [7:0] error_reason;
wire [31:0] rdata,bus_address,bus_wdata;
wire [1:0] bus_size;
wire [2:0] bus_fc;
wire bus_read,bus_as_n,bus_ds_n,bus_rmc_n,bus_cbreq_n,bus_ciout_n;
wire bus_addr_oe,bus_data_oe,bus_ctrl_oe;
wire [3:0] debug_state;
reg [1:0] raw_dsack_n=3;
reg raw_sterm_n=1,raw_avec_n=1,raw_berr_n=1,raw_halt_n=1;
wire [1:0] dsack_n;
wire sterm_n,avec_n,berr_n,halt_n,admission_idle,response_mature;
p4000_v198_response_capture responses(
 .clk(clk100),.reset_n(reset_n),.phase_rise(phase_rise),
 .cycle_active(bus_ctrl_oe&&!bus_as_n),.transaction_active(active),
 .raw_dsack_n(raw_dsack_n),.raw_sterm_n(raw_sterm_n),.raw_avec_n(raw_avec_n),
 .raw_berr_n(raw_berr_n),.raw_halt_n(raw_halt_n),.dsack_n(dsack_n),
 .sterm_n(sterm_n),.avec_n(avec_n),.berr_n(berr_n),.halt_n(halt_n),
 .admission_idle(admission_idle),.response_mature(response_mature));
p4000_v149_cycle_engine_candidate #(.ENABLE_ENGINE(1)) engine(
 .clk(clk100),.reset_n(reset_n),.phase_rise(phase_rise),.phase_fall(phase_fall),
 .pad_cycle_ready(1'b1),.pad_prepare(pad_prepare),
 .req_valid(req_valid),.req_ready(req_ready),.req_slot(1'b0),.req_sequence(16'd1),
 .req_address(32'h00123450),.req_wdata(32'h10203040),.req_size(2'b11),
 .req_read(req_read),.req_fc(3'd5),.req_iack(1'b0),.req_tas(1'b0),
 .done(done),.result(result),.rdata(rdata),.active(active),.sticky_fault(sticky_fault),
 .error_reason(error_reason),.debug_state(debug_state),
 .completed_bytes(completed_bytes),.completed_subcycles(completed_subcycles),
 .bus_dsack_n(dsack_n),.bus_sterm_n(sterm_n),.bus_berr_n(berr_n),
 .bus_halt_n(halt_n),.bus_avec_n(avec_n),.bus_reset_n(1'b1),.bus_rdata(32'ha1b2c3d4),
 .bus_address(bus_address),.bus_wdata(bus_wdata),.bus_size(bus_size),.bus_fc(bus_fc),
 .bus_read(bus_read),.bus_as_n(bus_as_n),.bus_ds_n(bus_ds_n),
 .bus_rmc_n(bus_rmc_n),.bus_cbreq_n(bus_cbreq_n),.bus_ciout_n(bus_ciout_n),
 .bus_addr_oe(bus_addr_oe),.bus_data_oe(bus_data_oe),.bus_ctrl_oe(bus_ctrl_oe));
integer checks=0,scenarios=0,ack_mode,error_kind,offset,read_mode,waited;
realtime ack_at,error_at;
task check(input bit ok,input string condition);
 begin
  checks=checks+1;
  if(!ok)begin
   $display("LATE_RESPONSE_FAIL|condition=%s|ack_mode=%0d|error=%0d|offset=%0d|read=%0d|result=%0d|reason=%0d",
            condition,ack_mode,error_kind,offset,read_mode,result,error_reason);
   $fatal(1,"late response error regression");
  end
 end
endtask
task ticks(input integer n);begin repeat(n)@(negedge clk100);end endtask
task reset_and_request;
 begin
  pll_locked=0;req_valid=0;raw_dsack_n=3;raw_sterm_n=1;raw_avec_n=1;
  raw_berr_n=1;raw_halt_n=1;req_read=read_mode;ticks(8);pll_locked=1;ticks(60);
  check(reset_n&&qualified&&admission_idle&&req_ready,"fresh_qualified_engine");
  req_valid=1;ticks(1);req_valid=0;
  waited=0;while(bus_as_n&&waited<40)begin ticks(1);waited=waited+1;end
  check(!bus_as_n&&active,"physical_cycle_started");
 end
endtask
initial begin
 for(read_mode=0;read_mode<2;read_mode=read_mode+1)
 for(ack_mode=0;ack_mode<3;ack_mode=ack_mode+1)
 for(error_kind=0;error_kind<4;error_kind=error_kind+1)
 for(offset=0;offset<40;offset=offset+4)begin
  reset_and_request;
  @(posedge cpu25);
  if(ack_mode==0)begin
   #(offset+0.25);ack_at=$realtime;raw_dsack_n=0;
   #25; // asynchronous first-DSACK-to-error bound, NXP #48 at 25 MHz
  end else if(ack_mode==1)begin
   #1.6;ack_at=$realtime;raw_sterm_n=0;
   // Error arrives by CPU-rise+14.6 ns, at least 5.4 ns before CPU fall.
   #(1+offset/3);
  end else begin
   // NXP note 2 allows synchronous DSACK sampling instead of #48's 25 ns:
   // first DSACK meets #47A (>=2 ns before CPU-fall+20); BERR meets #27A
   // (>=5 ns before the following CPU-fall+60). Sweep data assertion while
   // placing the error at +54.75 ns: 37..46 ns after the first DSACK.
   #(17.75-offset/4);ack_at=$realtime;raw_dsack_n=0;
   #(37+offset/4);
  end
  error_at=$realtime;
  if(error_kind==1||error_kind==3)raw_berr_n=0;
  if(error_kind==2||error_kind==3)raw_halt_n=0;
  if(error_kind!=0)begin
   check(!response_mature,"legal_late_error_precedes_guard_publication");
   check(!bus_as_n,"cycle_still_active_for_late_error");
  end
  waited=0;
  while(!done&&waited<100)begin
   ticks(1);waited=waited+1;
   if(bus_as_n)begin raw_dsack_n=3;raw_sterm_n=1;raw_berr_n=1;raw_halt_n=1;end
  end
  check(done,"single_completion_received");
  check(result==(error_kind==0?1:error_kind==1?2:4),"late_error_has_result_precedence");
  check(error_reason==(error_kind==0?0:error_kind==1?9:error_kind==2?6:7),
        "berr_halt_and_unsupported_retry_are_distinct");
  check(rdata==(error_kind==0&&read_mode?32'ha1b2c3d4:0),"no_successful_data_on_error");
  check(completed_subcycles==1&&completed_bytes==(error_kind==0?4:0),"one_closed_physical_cycle");
  check(bus_as_n&&bus_ds_n&&!bus_addr_oe&&!bus_data_oe&&!bus_ctrl_oe,
        "drivers_released_before_completion");
  check(sticky_fault==(error_kind!=0),"fault_sticky_until_reset");
  scenarios=scenarios+1;
 end
 $display("LATE_RESPONSE_PASS|scenarios=%0d|checks=%0d",scenarios,checks);$finish;
end
initial begin #1000000;$fatal(1,"late response test timeout");end
endmodule
