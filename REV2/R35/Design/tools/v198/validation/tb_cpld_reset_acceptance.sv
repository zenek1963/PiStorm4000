`timescale 1ns/1ps
module tb_cpld_reset_acceptance #(parameter CHECK_BGACK=0);
reg cpu_clk_3v3=0;always #20 cpu_clk_3v3=~cpu_clk_3v3;
reg hw_power_good=0,kel_cpurst_n=0,commissioning_arm=0,fpga_ready_async=0,fpga_quiescent_async=1;
reg kel_br_n=1,kel_bgack_n=1,kel_as_n=1,kel_ds_n=1,kel_dsack0_n=1,kel_dsack1_n=1,kel_sterm_n=1;
reg fpga_addr_request_n=0,fpga_data_request_n=0,fpga_ctrl_request_n=0;
wire fpga_hold_req,fpga_new_cycle_permit,bg_assert,addr_bank_enable,data_bank_enable,ctrl_bank_enable,fault,interface_enable;
p4000_v198_cpld_top dut(.*);
// Environment BFM: idle FPGA acknowledges HOLD and withdraws its certificate
// after HOLD release. A permanently high ACK is invalid during CPU acquisition.
always @(posedge cpu_clk_3v3) fpga_quiescent_async<=fpga_hold_req;
integer checks=0,scenarios=0;
reg [2:0] requests;
integer pattern;
task check(input bit ok,input string why);begin checks=checks+1;if(!ok)begin $display("CPLD_RESET_FAIL|t=%0t|%s",$time,why);$fatal(1);end end endtask
task ticks(input integer n);begin repeat(n) @(negedge cpu_clk_3v3);end endtask
task outputs_off;begin check(!bg_assert&&!addr_bank_enable&&!data_bank_enable&&!ctrl_bank_enable&&!fpga_new_cycle_permit&&fpga_hold_req,"all bus banks/BG/admission asynchronously inhibited");end endtask
task pass(input string why);begin scenarios=scenarios+1;$display("CPLD_RESET_SCENARIO|%0d|%s",scenarios,why);end endtask
task check_bgack(input bit accepted);
 begin
  kel_br_n=0;
  wait (bg_assert===1); ticks(1);
  check(fpga_hold_req && !fpga_new_cycle_permit && !addr_bank_enable && !data_bank_enable
        && !ctrl_bank_enable && !fault, "grant with CPU isolated");
  if (accepted) begin
   kel_bgack_n=0; ticks(8);
   kel_br_n=1;
   repeat (24) begin
    ticks(1);
    check(fpga_hold_req && !fpga_new_cycle_permit && !addr_bank_enable && !data_bank_enable
          && !ctrl_bank_enable && !fault, "BGACK holds off CPU after BR release");
   end
   check(!bg_assert, "BG withdrawn while DMA owns bus");
   kel_bgack_n=1;
  end else kel_br_n=1;
  ticks(32);
  check(fpga_new_cycle_permit && !fpga_hold_req && !bg_assert && !fault &&
        addr_bank_enable && data_bank_enable && ctrl_bank_enable, "CPU regains idle bus");
  $display("BGACK_PASS dma_ack=%0d cpu_reacquired=1",accepted);
 end
endtask
initial begin
 ticks(3);outputs_off;check(!interface_enable,"unpowered Q41 gate inhibited");
 // Default BOM leaves R345 open. Requests may be unknown before the FPGA
 // is configured; the external 1k on CPLD ARM supplies a known zero.
 kel_cpurst_n=1;hw_power_good=1;fpga_ready_async=1'bx;
 {fpga_addr_request_n,fpga_data_request_n,fpga_ctrl_request_n}=3'bxxx;
 ticks(8);outputs_off;check(interface_enable===1'b0,"DNP ARM blocks Q41 for unknown FPGA");
 fpga_ready_async=1;{fpga_addr_request_n,fpga_data_request_n,fpga_ctrl_request_n}=3'b000;
 ticks(8);outputs_off;check(interface_enable===1'b0,"DNP ARM blocks Q41 with all requests active");
 pass("no host with DNP commissioning ARM and unknown or asserted FPGA inputs");
 kel_cpurst_n=0;hw_power_good=1;commissioning_arm=1;fpga_ready_async=1;#1;
 check(interface_enable,"Q41 gate may support FPGA-requested reset while CPURST low");outputs_off;
 kel_cpurst_n=1;ticks(30);
 check(fpga_new_cycle_permit&&addr_bank_enable&&data_bank_enable&&ctrl_bank_enable,"armed clean bus acquired with requests active");
 if (CHECK_BGACK) begin
  check_bgack(1); check_bgack(0); $finish;
 end
 // Exercise each active-low bank request independently on the acquired bus.
 for (pattern = 0; pattern < 8; pattern = pattern + 1) begin
   requests = pattern[2:0];
   {fpga_addr_request_n, fpga_data_request_n, fpga_ctrl_request_n} = requests;
   ticks(4);
   check({addr_bank_enable, data_bank_enable, ctrl_bank_enable} === ~requests,
         $sformatf("bank enables for ADDR/DATA/CTRL requests %b", requests));
 end
 {fpga_addr_request_n, fpga_data_request_n, fpga_ctrl_request_n} = 3'b000;
 ticks(4);
 pass("all eight ADDR, DATA and CTRL bank request combinations");
 @(negedge cpu_clk_3v3);#1 kel_cpurst_n=0;#1;
 outputs_off;check(interface_enable,"CPURST does not break Q41 enable and truncate reset");
 ticks(20);outputs_off;check(interface_enable,"Q41 gate remains continuously high throughout CPURST");
 pass("CPURST isolates CPU bus but preserves reset driver gate");
 kel_cpurst_n=1;ticks(1);outputs_off;ticks(30);
 check(fpga_new_cycle_permit&&addr_bank_enable,"synchronized CPURST release allows fresh acquisition");
 kel_br_n=0;ticks(30);check(bg_assert&&!addr_bank_enable&&!data_bank_enable&&!ctrl_bank_enable,"DMA request grants only with CPU banks isolated");
 @(negedge cpu_clk_3v3);#1 kel_cpurst_n=0;#1;outputs_off;
 check(interface_enable,"CPURST during DMA grant preserves only reset gate");
 pass("CPURST removes BG during granted DMA");
 kel_br_n=1;kel_cpurst_n=1;ticks(30);
 @(negedge cpu_clk_3v3);#1 fpga_ready_async=0;#1;
 outputs_off;check(!interface_enable,"READY fall removes Q41 gate asynchronously");
 fpga_ready_async=1;ticks(30);
 @(negedge cpu_clk_3v3);#1 commissioning_arm=0;#1;
 outputs_off;check(!interface_enable,"physical ARM fall removes Q41 gate asynchronously");
 commissioning_arm=1;ticks(30);
 @(negedge cpu_clk_3v3);#1 hw_power_good=0;#1;
 outputs_off;check(!interface_enable,"PG fall removes Q41 gate asynchronously");
 pass("PG ARM and READY each override all permissions");
 $display("CPLD_RESET_PASS|scenarios=%0d|checks=%0d",scenarios,checks);$finish;
end
initial begin #1000000;$fatal(1,"CPLD reset test timeout");end
endmodule
