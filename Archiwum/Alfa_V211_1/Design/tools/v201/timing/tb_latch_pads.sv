`timescale 1ns/1ps
module tb_latch_pads;
 reg clk=0, reset_n=1, prepare=0, drive=0, hold=0, read_i=1;
 reg [31:0] addr=0, data=0, da_in=0;
 always #5 clk=!clk;
 // All pins are compared, including the output data and enables outside a cycle.
 wire [31:0] dout_a, doe_a, rval_a, dout_b, doe_b, rval_b;
 wire [12:0] other_a, other_b;
 `define MAP(S) .clk(clk), .reset_n(reset_n), .prepare(prepare), .cycle_drive(drive), .control_hold(hold), .engine_address(addr), .engine_wdata(data), .engine_read(read_i), .DA_IN(da_in), .DA_OUT(dout_``S), .DA_OE(doe_``S), .engine_rdata(rval_``S), .ADDR_LE(other_``S[0]), .ADDR_REQUEST_N(other_``S[1]), .DATA_REQUEST_N(other_``S[2]), .CTRL_REQUEST_N(other_``S[3]), .CTRL_PAD_OE(other_``S[4]), .cycle_ready(other_``S[5]), .outputs_released(other_``S[6]), .busy(other_``S[7]), .debug_state(other_``S[11:8])
 gold #(.ENABLE_ADAPTER(1)) baseline(`MAP(a));
 p4000_v149_da_pad_adapter #(.ENABLE_ADAPTER(1)) revised(`MAP(b));
 integer samples=0, resets=0, normal_cycles=0, aborts=0, pulses=0, i;
 reg [3:0] state;
 reg [10:0] seen_states=0;
 task compare_pads;
  begin
   if ({dout_a,doe_a,rval_a,other_a[11:0]} !== {dout_b,doe_b,rval_b,other_b[11:0]}) $fatal(1,"Pad mismatch");
   if(!reset_n && (other_b[0]!==0 || doe_b!==0 || other_b[4]!==0)) $fatal(1,"Async reset did not isolate pads");
   samples=samples+1;
  end
 endtask
 always @(posedge clk) begin #1;compare_pads; end
 always @(posedge other_b[0]) pulses=pulses+1;
 initial begin
  #2;reset_n=0;#1;compare_pads;#8;reset_n=1;
  // Directed non-TAS happy path, repeated reset or abort in each state.
  for(i=0;i<26;i=i+1) begin
   @(negedge clk);reset_n=0;prepare=0;drive=0;hold=0;
   #1;compare_pads;resets=resets+1;
   @(negedge clk);reset_n=1;read_i=i[0];addr=$random;data=$random;prepare=1;
   repeat(5) @(negedge clk);
   state=other_b[11:8];
   if(i<22) begin
    while(state!=i%11) begin
     if(state==8) drive=1;
     if(state==9) begin drive=0; prepare=0; end
     @(negedge clk);state=other_b[11:8];
    end
    seen_states[state]=1;
    #2;
    if(i<11) begin reset_n=0;#1;compare_pads;resets=resets+1;end
    else begin prepare=0;drive=0;#1;compare_pads;aborts=aborts+1;end
   end else begin
    wait(other_b[5]);@(negedge clk);drive=1;
    repeat(4) @(negedge clk);drive=0;prepare=0;
    wait(other_b[6]);normal_cycles=normal_cycles+1;
   end
  end
  if(seen_states!==11'h7ff || !pulses || normal_cycles!=4) $fatal(1,"Incomplete phase coverage");
  $display("PASS states=%h samples=%0d resets=%0d aborts=%0d normal_cycles=%0d pulses=%0d",seen_states,samples,resets,aborts,normal_cycles,pulses);
  $finish;
 end
 initial begin #30000;$fatal(1,"timeout");end
endmodule
