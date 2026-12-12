// Synthetic responder independent of the CPU implementation. The levels, responses,
// frame bytes and 32-bit supervisor vector fetches are observed at physical KEL pads.
reg [7:0] stack_data[0:63];
reg [2:0] physical_ipl=0;
reg [3:0] mode=0;
reg [7:0] external_vector=0;
wire is_iack=kel_drive[9:7]===3'b111;
reg [31:0] vector_long;
always @* vector_long=32'h00f80000+{22'b0,KEL_A[9:2],2'b00};
wire [31:0] external_data=mode==1?{external_vector,24'h738291}:
                         mode==2?{8'h73,external_vector,16'h8291}:{24'h738291,external_vector};
assign KEL_D=(!KEL_AS_N && kel_drive[4] && data_bank_enable)?
                (is_iack?((mode==0 || mode==4)?32'hzzzzzzzz:external_data):vector_long):32'hzzzzzzzz;
integer trace_fd;reg [4095:0] trace_name;
initial begin
 if(!$value$plusargs("CYCLE_LOG=%s",trace_name))$fatal(1,"Missing cycle log");
 trace_fd=$fopen(trace_name,"w");if(trace_fd==0)$fatal(1,"Cannot open cycle log");
 $fdisplay(trace_fd,"time_ns,KEL_A_hex,KEL_D_hex,FC,read,SIZ,DSACK_n,STERM_n,AVEC_n,BERR_n");
end
integer ticks=0, iack_count=0,write_count=0,vector_count=0,frame_errors=0,offset,size,i;
always @(negedge clk100) begin
 if(!KEL_AS_N && !KEL_DS_N) begin
  ticks=ticks+1;
  if(ticks==10) begin
   if(cpld_fault || addr_bank_enable!==1 || ctrl_bank_enable!==1 || data_bank_enable!==1 ||
      CTRL_PAD_OE!==10'h3ff || (^kel_drive===1'bx) || (^KEL_A===1'bx) || KEL_RMC_N!==1)
    $fatal(1,"Invalid ownership/controls");
   if(is_iack) begin
    if(KEL_A!==(32'hfffffff1|({29'b0,physical_ipl}<<1)) || kel_drive[6:4]!==3'b011)
      $fatal(1,"Incorrect physical IACK descriptor %x controls %b",KEL_A,kel_drive[6:4]);
    iack_count=iack_count+1;
    case(mode)
     0: BUS_AVEC_N=0;
     1: BUS_DSACK_N=2;
     2: BUS_DSACK_N=1;
     3,7,8: BUS_DSACK_N=0;
     4: BUS_BERR_N=0;
     5: BUS_STERM_N=0;
     6: begin BUS_AVEC_N=0;BUS_DSACK_N=0;end
     default:$fatal(1,"Invalid external response");
    endcase
   end else begin
    if(kel_drive[9:7]!==5 || KEL_CIOUT_N!==0)$fatal(1,"Wrong supervisor data FC %x",KEL_A);
    offset=KEL_A&3;size=kel_drive[6:5]==0?4:kel_drive[6:5];
    if(size>4-offset)size=4-offset;
    if((mode==7 && !kel_drive[4] && KEL_A==32'h4000001c) ||
       (mode==8 && kel_drive[4] && KEL_A==32'h44000288)) begin
      BUS_BERR_N=0;frame_errors=frame_errors+1;
    end else begin
     if(kel_drive[4])begin
      if(KEL_A[31:10]!==22'h110000 || size!=4 || offset!=0)$fatal(1,"Invalid vector load %x",KEL_A);
      vector_count=vector_count+1;
    end else begin
      if(KEL_A[31:6]!==26'h1000000)$fatal(1,"Invalid frame stack %x",KEL_A);
      for(i=0;i<size;i=i+1)begin
       if(^KEL_D[31-8*(i+offset)-:8]===1'bx)$fatal(1,"Undefined write lane");
       stack_data[KEL_A[5:0]+i]=KEL_D[31-8*(i+offset)-:8];
      end
      write_count=write_count+1;
    end
    BUS_DSACK_N=0;
    end
   end
   $fdisplay(trace_fd,"%0.1f,%08h,%08h,%0d,%0d,%0d,%0d,%0d,%0d,%0d",$realtime,
             KEL_A,KEL_D,kel_drive[9:7],kel_drive[4],kel_drive[6:5],
             BUS_DSACK_N,BUS_STERM_N,BUS_AVEC_N,BUS_BERR_N);
  end
 end else begin ticks=0;BUS_DSACK_N=3;BUS_STERM_N=1;BUS_BERR_N=1;BUS_AVEC_N=1;end
end

integer cmd,timespan,fields,idx;
reg [31:0] new_oe,new_val,levels;reg [63:0] frame;
initial begin
 for(idx=0;idx<64;idx=idx+1)stack_data[idx]=8'h55;
 repeat(8) @(negedge clk100); BUS_CPURST_N=1;pll_locked=1;
 repeat(300) @(negedge clk100);
 if(!FPGA_READY || !NEW_CYCLE_PERMIT || HOLD_REQ || cpld_fault)$fatal(1,"Commissioning failed");
 forever begin
  fields=$fscanf('h80000000,"%d %h %h %d",cmd,new_oe,new_val,timespan);
  if(fields!=4)$fatal(1,"Host closed");
  case(cmd)
   1:begin physical_ipl=new_oe[2:0];BUS_IPL_N=~physical_ipl;mode=new_val[11:8];external_vector=new_val[7:0];
      repeat(30) @(negedge clk100);$display("%x",physical_ipl);end
   2:begin for(idx=0;idx<8;idx=idx+1)frame[63-8*idx-:8]=stack_data[new_oe[5:0]+idx];
      $display("%016h %0d %0d %0d %0d",frame,iack_count,write_count,vector_count,frame_errors);end
   9:begin $fclose(trace_fd);$display("1");$fflush();$finish;end
   0:begin host_mask=new_oe;host_value=new_val;#1;
      if((PI_D_OE & host_mask[23:8])!==0 || (!PI_RD && !PI_WR))$fatal(1,"GPIO conflict");
      repeat(timespan) @(negedge clk100);#1;
      if(!PI_RD && ((PI_D_OE!==16'hffff)||(^PI_D_IN===1'bx)))$fatal(1,"Missing peripheral response");
      levels=host_mask&host_value;levels[2:0]=PI_IPL_N;levels[4]=PI_RESET_SENSE_N;levels[6]=PI_RD;levels[7]=PI_WR;
      for(idx=0;idx<16;idx=idx+1)levels[idx+8]=host_mask[idx+8] || PI_D_OE[idx]?PI_D_IN[idx]:0;
      $display("%08h",levels);end
   default:$fatal(1,"Unknown command");
  endcase
  $fflush();
 end
end
endmodule
