`timescale 1ns/1ps
// Exercise the actual clock marker and response collector together. The
// aperture is supplied from the current PCB/component conditional contract.
// This tests digital sampling; it does not model analog metastability or STA.
module tb_pll_response_aperture;
reg clk100=0,cpu25=0,pll_locked=0,freeze_cpu=0;
realtime fabric_phase_ns=2.5,valid_begin_ns,valid_end_ns,cpu_rise_at;
integer unused;
initial begin
 unused=$value$plusargs("FABRIC_PHASE_NS=%f",fabric_phase_ns);
 if(!$value$plusargs("VALID_BEGIN_NS=%f",valid_begin_ns) ||
    !$value$plusargs("VALID_END_NS=%f",valid_end_ns))
   $fatal(1,"The current conditional timing envelope must be supplied");
 #(fabric_phase_ns);
 forever begin clk100=1;#5;clk100=0;#5;end
end
always #20 if(!freeze_cpu) cpu25=~cpu25;
always @(posedge cpu25) cpu_rise_at=$realtime;
wire reset_n,phase_rise,phase_fall,qualified,phase_fault;
p4000_v198_clock_reset clock_path(.*);
reg cycle_active=0,transaction_active=0;
reg [1:0] raw_dsack_n=3;
reg raw_sterm_n=1,raw_avec_n=1,raw_berr_n=1,raw_halt_n=1;
wire [1:0] dsack_n;
wire sterm_n,avec_n,berr_n,halt_n,admission_idle,response_mature;
p4000_v198_response_capture responses(.clk(clk100),.*);
integer checks=0,scenarios=0,marker_count=0;
realtime first_assertion_at;
task check(input bit ok,input string condition);
 begin
  checks=checks+1;
  if(!ok)begin
   $display("PLL_APERTURE_FAIL|condition=%s|time=%0t|phase_ns=%0.3f|begin_ns=%0.6f|end_ns=%0.6f",
            condition,$time,fabric_phase_ns,valid_begin_ns,valid_end_ns);
   $fatal(1,"PLL/response aperture regression");
  end
 end
endtask
task ticks(input integer n);begin repeat(n)@(negedge clk100);end endtask
task idle;
 begin
  cycle_active=0;transaction_active=0;raw_dsack_n=3;raw_sterm_n=1;
  raw_avec_n=1;raw_berr_n=1;raw_halt_n=1;ticks(8);
  check(admission_idle&&sterm_n&&!response_mature,"clean_response_epoch");
 end
endtask
task arm;begin cycle_active=1;transaction_active=1;end endtask
always @(posedge clk100)begin
 if(phase_rise)begin
  marker_count=marker_count+1;
  check($realtime-cpu_rise_at==fabric_phase_ns,"real_clock_marker_phase");
  check(!phase_fall,"nonoverlapping_phase_markers");
 end
 if(response_mature && cycle_active)
  check($realtime-first_assertion_at>=80.0,"response_guard_not_shortened");
end
initial begin
 #0.001; // plusarg initialization completes before checking the envelope
 check(valid_begin_ns>0 && valid_end_ns>valid_begin_ns && valid_end_ns<10,
       "finite_positive_conditional_envelope");
 ticks(8);pll_locked=1;ticks(60);
 check(reset_n&&qualified&&!phase_fault,"real_clock_monitor_qualified");idle;

 // One STERM pulse fills exactly the conditional source-valid interval.
 // The old +5 ns fabric-clock test setup misses this legitimate envelope.
 arm;@(posedge cpu25);#(valid_begin_ns);
 first_assertion_at=$realtime;raw_sterm_n=0;
 #(valid_end_ns-valid_begin_ns);raw_sterm_n=1;ticks(25);
 check(response_mature&&!sterm_n,"accepted_valid_conditional_window");
 check(dsack_n==3&&avec_n&&berr_n,"no_unrelated_terminal");scenarios=scenarios+1;
 idle;arm;ticks(25);
 check(!response_mature&&sterm_n,"no_previous_epoch_replay");scenarios=scenarios+1;idle;

 // Pulses strictly before and after the actual rising-edge aperture cannot ACK.
 arm;@(posedge cpu25);#0.1;raw_sterm_n=0;#0.3;raw_sterm_n=1;ticks(25);
 check(!response_mature&&sterm_n,"early_pulse_ignored");scenarios=scenarios+1;idle;
 arm;@(posedge cpu25);#7;raw_sterm_n=0;#2;raw_sterm_n=1;ticks(25);
 check(!response_mature&&sterm_n,"late_pulse_ignored");scenarios=scenarios+1;idle;
 arm;@(negedge cpu25);#1;raw_sterm_n=0;#2;raw_sterm_n=1;ticks(25);
 check(!response_mature&&sterm_n,"falling_half_cycle_pulse_ignored");scenarios=scenarios+1;idle;

 // Address-decoded STERM may already be low and persist across a TAS boundary.
 raw_sterm_n=0;ticks(8);check(admission_idle,"held_sterm_does_not_block_admission");
 repeat(2)begin
  first_assertion_at=$realtime;arm;ticks(25);
  check(response_mature&&!sterm_n,"preasserted_sterm_accepted_in_each_epoch");
  cycle_active=0;transaction_active=0;ticks(8);
  check(admission_idle&&sterm_n&&!response_mature,"held_sterm_epoch_cleared");
  scenarios=scenarios+1;
 end
 idle;

 // PLL reset discards an in-flight response; stale events cannot survive relock.
 arm;raw_sterm_n=0;first_assertion_at=$realtime;ticks(6);
 pll_locked=0;#0.1;
 check(!reset_n&&sterm_n&&!response_mature&&!phase_rise&&!phase_fall,
       "pll_loss_suppresses_pending_response");
 cycle_active=0;transaction_active=0;raw_sterm_n=1;ticks(8);
 pll_locked=1;ticks(60);idle;arm;ticks(25);
 check(!response_mature&&sterm_n,"relock_has_no_stale_response");scenarios=scenarios+1;idle;

 // A stopped marker with a running fabric clock is still rejected.
 freeze_cpu=1;ticks(8);
 check(phase_fault&&!qualified&&!phase_rise&&!phase_fall,"stopped_marker_rejected");
 scenarios=scenarios+1;check(marker_count>20,"actual_marker_exercised");
 $display("PLL_APERTURE_PASS|scenarios=%0d|checks=%0d|marker_edges=%0d|phase_ns=%0.3f",
          scenarios,checks,marker_count,fabric_phase_ns);$finish;
end
initial begin #100000;$fatal(1,"PLL aperture test timeout");end
endmodule
