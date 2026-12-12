`timescale 1ns/1ps
module tb_response_capture_acceptance;
reg clk=0;always #5 clk=~clk;
reg cpu25=0,phase_rise=0;initial begin #2.5;forever #20 cpu25=~cpu25;end
always @(posedge cpu25)begin phase_rise=1;#10;phase_rise=0;end
reg reset_n=0,cycle_active=0,transaction_active=0;
reg [1:0] raw_dsack_n=3;
reg raw_sterm_n=1,raw_avec_n=1,raw_berr_n=1,raw_halt_n=1;
wire [1:0] dsack_n;wire sterm_n,avec_n,berr_n,halt_n,admission_idle,response_mature;
p4000_v198_response_capture dut(.*);
integer checks=0,scenarios=0,phase,order,kind,n;
realtime asserted_at;
task check(input bit pass,input string why);begin checks=checks+1;if(!pass)begin $display("RESPONSE_CAPTURE_FAIL|time=%0t|phase=%0d|kind=%0d|%s",$time,phase,kind,why);$fatal(1);end end endtask
task ticks(input integer count);begin repeat(count)@(negedge clk);end endtask
task idle;begin
 cycle_active=0;transaction_active=0;raw_dsack_n=3;raw_sterm_n=1;raw_avec_n=1;raw_berr_n=1;raw_halt_n=1;ticks(8);
 check(admission_idle&&dsack_n==3&&sterm_n&&avec_n&&berr_n&&halt_n&&!response_mature,"withdrawn epoch clean and admissible");
end endtask
task arm;begin transaction_active=1;cycle_active=1;end endtask
task await_mature;begin
 n=0;while(!response_mature&&n<25)begin @(negedge clk);n=n+1;if(!response_mature)check(dsack_n==3&&sterm_n&&avec_n&&berr_n,"terminal hidden until guard");end
 check(response_mature,"captured response eventually published");check($realtime-asserted_at>=80.0,"at least80ns settling from physical first event");
end endtask
initial begin
 ticks(4);reset_n=1;idle;
 for(phase=0;phase<40;phase=phase+1)for(order=0;order<2;order=order+1)begin
  scenarios=scenarios+1;idle;arm;#(phase*0.25);asserted_at=$realtime;raw_dsack_n[order]=0;#7;raw_dsack_n[1-order]=0;
  await_mature;check(dsack_n==0&&sterm_n&&avec_n&&berr_n,"legal7ns DSACK skew converges to32bit independent of order/phase");ticks(5);check(dsack_n==0,"width stable through AS");idle;
 end
 for(kind=1;kind<4;kind=kind+1)for(phase=0;phase<40;phase=phase+1)begin
  scenarios=scenarios+1;idle;arm;#(phase*0.25);asserted_at=$realtime;
  case(kind)0:raw_sterm_n=0;1:raw_avec_n=0;2:raw_berr_n=0;3:raw_dsack_n=2;endcase
  #2;raw_sterm_n=1;raw_avec_n=1;raw_berr_n=1;raw_dsack_n=3;
  await_mature;
  check((kind!=0||!sterm_n)&&(kind!=1||!avec_n)&&(kind!=2||!berr_n)&&(kind!=3||dsack_n==2),"2ns asynchronous terminal pulse retained after withdrawal");
  ticks(8);check(response_mature,"response held until AS release");idle;
  arm;ticks(20);check(!response_mature&&dsack_n==3&&sterm_n&&avec_n&&berr_n,"prior epoch event cannot terminate next cycle");idle;
 end
 // STERM is synchronous: qualify only around an actual normalized CPUrise.
 for(phase=0;phase<40;phase=phase+1)begin
  scenarios=scenarios+1;idle;arm;@(posedge cpu25);#(phase*0.25);asserted_at=$realtime;raw_sterm_n=0;#2;raw_sterm_n=1;
  ticks(25);
  // This digital sweep excludes exact simultaneous stimulus/sample boundaries.
  if(phase>2&&phase<10)check(response_mature&&!sterm_n,"STERM pulse spanning normalized CPUrise sample accepted");
  else if(phase<2||phase>10)check(!response_mature&&sterm_n,"STERM pulse outside normalized CPUrise sample ignored");
  idle;
 end
 // Address-decoded STERM may precede AS and persist across same-address TAS.
 scenarios=scenarios+1;idle;raw_sterm_n=0;ticks(8);check(admission_idle,"preasserted STERM excluded from admission barrier");
 repeat(2)begin arm;asserted_at=$realtime;await_mature;check(!sterm_n&&dsack_n==3,"already-low STERM captured at AS arm");cycle_active=0;ticks(8);check(admission_idle&&sterm_n,"held STERM permits new epoch");end
 idle;
 // HALT captures even in the gap between two locked physical cycles.
 for(phase=0;phase<40;phase=phase+1)begin
  scenarios=scenarios+1;idle;transaction_active=1;#(phase*0.25);raw_halt_n=0;#2;raw_halt_n=1;ticks(5);check(!halt_n,"narrow HALT retained throughout transaction including AS-inactive gap");
  cycle_active=1;ticks(5);check(!halt_n,"HALT cannot vanish at write continuation");idle;
 end
 for(kind=0;kind<4;kind=kind+1)begin
  scenarios=scenarios+1;idle;case(kind)0:raw_dsack_n=2;1:raw_avec_n=0;2:raw_berr_n=0;3:raw_halt_n=0;endcase
  ticks(5);check(!admission_idle,"stale DSACK/AVEC/BERR/HALT blocks new descriptor");idle;
 end
 scenarios=scenarios+1;idle;arm;raw_berr_n=0;asserted_at=$realtime;await_mature;reset_n=0;#1;check(dsack_n==3&&sterm_n&&avec_n&&berr_n&&!response_mature&&!admission_idle,"reset suppresses captured terminal");cycle_active=0;transaction_active=0;raw_berr_n=1;ticks(5);reset_n=1;idle;arm;ticks(20);check(!response_mature,"reset event does not leak into next descriptor");idle;
 $display("RESPONSE_CAPTURE_PASS|scenarios=%0d|checks=%0d",scenarios,checks);$finish;
end
initial begin #1000000;$fatal(1,"collector test timeout");end
endmodule
