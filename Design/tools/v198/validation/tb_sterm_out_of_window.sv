`timescale 1ns/1ps
// Provisional collector counterexample: STERM exists only midway between
// CPU rising sample edges, outside every valid synchronous ACK window.
module tb_sterm_out_of_window;
reg clk=0,cpu25=0;always #5 clk=~clk;always #20 cpu25=~cpu25;
reg phase_rise=0;always @(posedge cpu25)begin phase_rise=1;#10;phase_rise=0;end
reg reset_n=0,cycle_active=0,transaction_active=0;
reg [1:0] raw_dsack_n=3;
reg raw_sterm_n=1,raw_avec_n=1,raw_berr_n=1,raw_halt_n=1;
wire [1:0] dsack_n;wire sterm_n,avec_n,berr_n,halt_n,admission_idle,response_mature;
p4000_v198_response_capture dut(.*);
initial begin
 repeat(4)@(negedge clk);reset_n=1;repeat(8)@(negedge clk);
 cycle_active=1;transaction_active=1;
 @(negedge cpu25);#1;raw_sterm_n=0;#2;raw_sterm_n=1;
 repeat(25)@(negedge clk);
 if(!sterm_n||response_mature)begin
  $display("STERM_WINDOW_FAIL|STERM pulse21ns after CPUrise, width2ns, falsely captured as ACK");
  $fatal(1,"out-of-window STERM must not terminate synchronous bus cycle");
 end
 $display("STERM_WINDOW_PASS");$finish;
end
endmodule
