// Integrated GPIO -> draft-1 frontend -> V149 pre-S0 engine -> DA/latches/
// CBTD -> KEL responder -> result, plus the actual V148 CPLD bridge.
// External guards are a bounded digital delay model, not transistor timing.
`timescale 1ns/1ps
`default_nettype none
module tb_v149_fpga_da_adapter #(parameter POWER_ROUTED=0,parameter integer CPU_HALF_NS=20);
    reg clk=0,cpu_clk=0;
    always #5 clk=~clk;
    always #(CPU_HALF_NS) cpu_clk=~cpu_clk;
    reg cpu_previous=0,phase_rise_seen=0,phase_fall_seen=0;
    always @(posedge clk)begin
        cpu_previous<=cpu_clk;
        phase_rise_seen<=phase_rise;phase_fall_seen<=phase_fall;
    end
    wire phase_rise=cpu_clk && !cpu_previous;
    wire phase_fall=!cpu_clk && cpu_previous;
    reg pg=0,cdone=0,cpurst_n=0,arm=0,commissioning=0;
    // Legacy mode reproduces the absent PG input. POWER_ROUTED is enabled
    // only after the runner verifies real R370/R371/U1.139 in native XML.
    // Common frontend reset remains distinct from the backend's PG reset.
    wire reset_n=cdone && cpurst_n;
    wire fpga_ready,backend_reset_n,power_qualified,power_fault,fault_release_settled;
    reg br_n=1,bgack_n=1,external_active=0;
    reg bus_reset_n=1,halt_n=1,avec_n=1;
    reg [2:0] pi_a=0;
    reg [15:0] pi_di=0;
    reg pi_wr=1,pi_rd=1;
    wire [15:0] pi_do,pi_oe;
    wire io_fault,pi_busy,front_active,armed,fatal;
    wire [7:0] fatal_code;
    wire req_valid,req_ready,req_slot,req_read,req_iack,req_tas;
    wire [15:0] req_sequence;
    wire [31:0] req_address,req_wdata;
    wire [1:0] req_size;
    wire [2:0] req_fc;
    wire done,backend_done,stack_active,sticky_fault,backend_released;
    wire [2:0] backend_result;
    wire [31:0] backend_rdata;
    wire [2:0] result,completed_bytes,completed_subcycles;
    wire [31:0] rdata,da_out,da_oe,logical_address;
    wire [7:0] error_reason;
    wire [3:0] engine_state,pad_state;
    wire addr_le,addr_req_n,data_req_n,ctrl_req_n,ctrl_pad_oe,released,write_intent;
    wire mc_as_n,mc_ds_n,mc_rw;
    wire [1:0] mc_size;
    wire [2:0] mc_fc;
    wire hold_req,permit,ack,start_allowed,bg,iface,addr_en,data_en,ctrl_en,cpld_fault;
    wire hold_at_fpga=pg ? hold_req : 1'b0;
    wire permit_at_fpga=pg ? permit : 1'b0;
    tri [31:0] da,kel_a,kel_d;
    tri1 kel_as_n,kel_ds_n,kel_rw;
    tri [1:0] kel_size;
    tri [2:0] kel_fc;
    reg [1:0] dsack_n=2'b11;
    reg sterm_n=1,berr_n=1;
    integer guard_on_ns=8,guard_off_ns=8;
    wire actual_addr_en,actual_data_en,actual_ctrl_en;
    assign #(guard_on_ns,guard_off_ns) actual_addr_en=pg && arm && fpga_ready && addr_en;
    assign #(guard_on_ns,guard_off_ns) actual_data_en=pg && arm && fpga_ready && data_en;
    assign #(guard_on_ns,guard_off_ns) actual_ctrl_en=pg && arm && fpga_ready && ctrl_en;
    assign kel_as_n=actual_ctrl_en && ctrl_pad_oe ? mc_as_n : 1'bz;
    assign kel_ds_n=actual_ctrl_en && ctrl_pad_oe ? mc_ds_n : 1'bz;
    assign kel_rw=actual_ctrl_en && ctrl_pad_oe ? mc_rw : 1'bz;
    assign kel_size=actual_ctrl_en && ctrl_pad_oe ? mc_size : 2'bzz;
    assign kel_fc=actual_ctrl_en && ctrl_pad_oe ? mc_fc : 3'bzzz;
    assign kel_as_n=external_active ? 1'b0 : 1'bz;
    assign kel_ds_n=external_active ? 1'b0 : 1'bz;
    genvar k;
    generate for(k=0;k<32;k=k+1) begin:fpga_pad
        assign da[k]=da_oe[k] ? da_out[k] : 1'bz;
    end endgenerate

    p4000_frontend_candidate front (
        .clk(clk),.reset_n(reset_n),.PI_A(pi_a),.PI_D_IN(pi_di),.PI_D_OUT(pi_do),.PI_D_OE(pi_oe),
        .PI_WR(pi_wr),.PI_RD(pi_rd),.pi_txn_in_progress(pi_busy),.io_fault(io_fault),
        .commissioning_enable(commissioning && power_qualified),.hold_req_async(hold_at_fpga),.new_cycle_permit_async(permit_at_fpga),
        .addr_outputs_off(released),.data_outputs_off(released),.control_outputs_off(released),
        .quiescent_ack(ack),.barrier_start_allowed(start_allowed),
        .engine_req_valid(req_valid),.engine_req_ready(req_ready),.engine_req_slot(req_slot),
        .engine_req_sequence(req_sequence),.engine_req_address(req_address),.engine_req_wdata(req_wdata),
        .engine_req_size(req_size),.engine_req_read(req_read),.engine_req_fc(req_fc),.engine_req_iack(req_iack),.engine_req_tas(req_tas),
        .engine_done(done),.engine_result(result),.engine_rdata(rdata),.engine_active(front_active),
        .armed(armed),.fatal(fatal),.fatal_code(fatal_code)
    );
    p4000_v149_engine_pad_stack #(.ENABLE_STACK(1'b1)) stack (
        .clk(clk),.reset_n(backend_reset_n),.phase_rise(phase_rise),.phase_fall(phase_fall),
        .req_valid(req_valid),.req_ready(req_ready),.req_slot(req_slot),.req_sequence(req_sequence),
        .req_address(req_address),.req_wdata(req_wdata),.req_size(req_size),.req_read(req_read),.req_fc(req_fc),.req_iack(req_iack),.req_tas(req_tas),
        .done(backend_done),.result(backend_result),.rdata(backend_rdata),.active(stack_active),.sticky_fault(sticky_fault),
        .error_reason(error_reason),.completed_bytes(completed_bytes),.completed_subcycles(completed_subcycles),
        .bus_dsack_n(dsack_n),.bus_sterm_n(sterm_n),.bus_berr_n(berr_n),.bus_halt_n(halt_n),
        .bus_avec_n(avec_n),.bus_reset_n(bus_reset_n),.DA_IN(da),.DA_OUT(da_out),.DA_OE(da_oe),
        .ADDR_LE(addr_le),.ADDR_REQUEST_N(addr_req_n),.DATA_REQUEST_N(data_req_n),.CTRL_REQUEST_N(ctrl_req_n),
        .CTRL_PAD_OE(ctrl_pad_oe),.MC_AS_N_OUT(mc_as_n),.MC_DS_N_OUT(mc_ds_n),.MC_RW_OUT(mc_rw),
        .MC_SIZE_OUT(mc_size),.MC_FC_OUT(mc_fc),.outputs_released(backend_released),
        .engine_state(engine_state),.pad_state(pad_state),.debug_logical_address(logical_address),
        .engine_write_drive_intent(write_intent)
    );
    generate if(POWER_ROUTED)begin:with_pg
        p4000_v149_power_guard #(.ENABLE_GUARD(1'b1)) guard (
            .clk(clk),.common_reset_n(reset_n),.pg_async(pg),.frontend_active(front_active),
            .backend_done(backend_done),.backend_result(backend_result),.backend_rdata(backend_rdata),
            .backend_released(backend_released),.backend_reset_n(backend_reset_n),
            .power_qualified(power_qualified),.power_fault(power_fault),.fpga_ready(fpga_ready),
            .frontend_done(done),.frontend_result(result),.frontend_rdata(rdata),
            .frontend_released(released),.fault_release_settled(fault_release_settled)
        );
    end else begin:without_pg
        assign backend_reset_n=reset_n;
        assign power_qualified=reset_n;
        assign power_fault=0;
        assign fpga_ready=reset_n;
        assign done=backend_done;
        assign result=backend_result;
        assign rdata=backend_rdata;
        assign released=backend_released;
        assign fault_release_settled=0;
    end endgenerate
    p4000_v148_cpld_pad_adapter #(.ENABLE_BRIDGE(1'b1)) cpld (
        .cpu_clk_3v3(cpu_clk),.hw_power_good(pg),.kel_cpurst_n(cpurst_n),.commissioning_arm(arm),
        .fpga_ready_async(fpga_ready),.fpga_quiescent_async(ack),.kel_br_n(br_n),.kel_bgack_n(bgack_n),
        .kel_as_n(kel_as_n),.kel_ds_n(kel_ds_n),.kel_dsack0_n(dsack_n[0]),.kel_dsack1_n(dsack_n[1]),
        .kel_sterm_n(sterm_n),.fpga_addr_request_n(addr_req_n),.fpga_data_request_n(data_req_n),
        .fpga_ctrl_request_n(ctrl_req_n),.fpga_hold_req(hold_req),.fpga_new_cycle_permit(permit),
        .bg_assert(bg),.addr_bank_enable(addr_en),.data_bank_enable(data_en),.ctrl_bank_enable(ctrl_en),
        .fault(cpld_fault),.interface_enable(iface)
    );
    // Generated independently from component pin pairs in the actual netlist.
    // It does not call DUT permutation functions.
    p4000_v149_netlist_board_model board (
        .DA(da),.KEL_A(kel_a),.KEL_D(kel_d),.ADDR_LE(addr_le),
        .addr_enable(actual_addr_en),.data_enable(actual_data_en)
    );
    wire [31:0] disabled_da_oe;
    wire disabled_le,disabled_addr,disabled_data,disabled_ctrl,disabled_ctrl_oe;
    p4000_v149_da_pad_adapter default_inhibited (
        .clk(clk),.reset_n(reset_n),.prepare(1'b1),.cycle_drive(1'b1),
        .engine_address(32'hffffffff),.engine_wdata(32'hffffffff),.engine_read(1'b0),.DA_IN(32'd0),
        .DA_OE(disabled_da_oe),.ADDR_LE(disabled_le),.ADDR_REQUEST_N(disabled_addr),
        .DATA_REQUEST_N(disabled_data),.CTRL_REQUEST_N(disabled_ctrl),.CTRL_PAD_OE(disabled_ctrl_oe)
    );

    integer checks=0,scenarios=0,trace_fd,snapshot_fd;
    integer width_bytes=4,respond_after=12,response_count=0,observed_beats=0;
    integer accepted_write_bytes=0,request_byte_count=4;
    integer response_mode=0; // 0 DSACK, 1 STERM read, 2 BERR, 3 zero-wait STERM write
    reg fixed_read=0;
    reg [31:0] fixed_read_value=0,transaction_address=0,transaction_payload=0;
    reg [31:0] responder_data=0;
    reg write_checked=0,monitor=0,suppress_monitor=0;
    reg [15:0] states_seen=0;
    reg [31:0] address_at_as=0;
    realtime last_da_change=0,latch_opened=0,latch_closed=0,last_pg_fall=0;
    reg zero_wait_write_ds_seen=0;
    reg hold_check_valid=0;
    integer i,j,w,s,n,target,loss_kind;
    reg [15:0] lo,hi,status;
    reg [31:0] expected;

    function automatic [7:0] mem_byte(input [31:0] address);
        mem_byte=address[7:0]^address[15:8]^address[23:16]^address[31:24]^8'ha5;
    endfunction
    function automatic [31:0] expected_read(input [31:0] address,input integer bytes);
        integer b; reg [31:0] value;
        begin value=0;for(b=0;b<bytes;b=b+1)value=(value<<8)|mem_byte(address+b);expected_read=value;end
    endfunction
    function automatic integer bytes_for_size(input [1:0] size);
        bytes_for_size=size==0 ? 1 : size==1 ? 2 : 4;
    endfunction
    function automatic integer transfer_amount(input integer remaining,input integer width,input [1:0] low);
        integer offset,avail;
        begin offset=width==1 ? 0 : width==2 ? low[0] : low;avail=width-offset;transfer_amount=remaining<avail ? remaining : avail;end
    endfunction
    always @* begin:read_source
        integer b; reg [31:0] base;
        responder_data=32'h5a6996c3;
        base=kel_a & ~(width_bytes-1);
        for(b=0;b<width_bytes;b=b+1)responder_data[31-8*b -: 8]=mem_byte(base+b);
        if(fixed_read)responder_data=fixed_read_value;
    end
    wire response_window=reset_n && !external_active && !kel_as_n && (!kel_ds_n || response_mode==3);
    assign kel_d=response_window && kel_rw ? responder_data : 32'bz;

    task automatic check(input bit ok,input string why);
        begin checks=checks+1;if(!ok)begin
            $display("DA_FAIL|time=%0t|engine=%0d|pad=%0d|%s",$time,engine_state,pad_state,why);
            $fatal(1,"V149 integrated DA check failed");end end
    endtask
    task automatic pass(input string label);
        begin scenarios=scenarios+1;$display("SCENARIO_PASS|%0d|%s",scenarios,label);end
    endtask
    task automatic ticks(input integer count);
        begin repeat(count)begin @(posedge clk);#2;end end
    endtask
    task automatic gpio_write(input [2:0] addr,input [15:0] value);
        begin
            @(negedge clk);pi_rd=1;pi_a=addr;pi_di=value;ticks(5);
            @(negedge clk);pi_wr=0;ticks(5);
            @(negedge clk);pi_wr=1;ticks(5);
        end
    endtask
    task automatic gpio_read(input [2:0] addr,output [15:0] value);
        begin
            @(negedge clk);pi_wr=1;pi_a=addr;pi_rd=0;ticks(5);
            check(pi_oe===16'hffff,"GPIO read must drive all Pi data bits");value=pi_do;
            @(negedge clk);pi_rd=1;ticks(4);
        end
    endtask
    task automatic wait_owned;
        integer cycles;
        begin cycles=0;while(!(permit && !ack && start_allowed && released) && cycles<2000)begin ticks(1);cycles=cycles+1;end
            check(permit && !ack && start_allowed && released,"CPLD acquisition timed out");end
    endtask
    task automatic fresh;
        begin
            suppress_monitor=1;pg=0;cdone=0;cpurst_n=0;arm=0;commissioning=0;
            br_n=1;bgack_n=1;external_active=0;pi_wr=1;pi_rd=1;
            bus_reset_n=1;halt_n=1;avec_n=1;response_mode=0;fixed_read=0;respond_after=12;
            ticks(20);pg=1;cdone=1;cpurst_n=1;arm=1;commissioning=1;
            ticks(8);suppress_monitor=0;wait_owned();gpio_write(7,16'ha101);
            check(armed && !fatal && !io_fault,"frontend commissioning failed");
        end
    endtask
    task automatic enqueue(input bit reading,input [31:0] addr,input [31:0] data,input [1:0] size);
        reg [15:0] commit;
        begin
            transaction_address=addr;transaction_payload=data;request_byte_count=bytes_for_size(size);
            observed_beats=0;accepted_write_bytes=0;
            gpio_write(5,0);gpio_write(6,16'h8000|{8'd0,addr[31:24]});gpio_write(2,addr[15:0]);
            if(!reading)begin gpio_write(0,data[15:0]);gpio_write(1,data[31:16]);end
            commit={2'd0,3'd5,reading,size,addr[23:16]};gpio_write(3,commit);
        end
    endtask
    task automatic wait_completion(input [2:0] wanted);
        integer loops;reg [15:0] value;
        begin loops=0;value=0;
            while(!front.protocol_core.done_valid[0] && loops<3000)begin ticks(1);loops=loops+1;end
            check(front.protocol_core.done_valid[0],"host completion timed out");
            check(front.protocol_core.result[0]===wanted,"wrong host result code");
            check(released && !actual_addr_en && !actual_data_en && !actual_ctrl_en && da_oe===0,
                  "host completion before physical-model release");
            if(wanted==1)check(!fatal && !sticky_fault && !cpld_fault,"unexpected fault after successful bus cycle");
        end
    endtask
    task automatic acknowledge_result;begin gpio_write(7,16'ha102);check(!front.protocol_core.done_valid[front.protocol_core.selected_slot],"result ACK failed");end endtask
    task automatic read_case(input [31:0] address,input [1:0] size,input integer width,input [31:0] wanted);
        begin width_bytes=width;enqueue(1,address,0,size);wait_completion(1);
            gpio_read(0,lo);gpio_read(1,hi);check({hi,lo}===wanted,"read data did not return through CBTD and DA permutation");
            check(completed_bytes==bytes_for_size(size),"wrong completed byte count");acknowledge_result();end
    endtask
    task automatic write_case(input [31:0] address,input [1:0] size,input integer width,input [31:0] data);
        begin width_bytes=width;enqueue(0,address,data,size);wait_completion(1);
            check(accepted_write_bytes==bytes_for_size(size),"write responder did not accept all requested bytes");
            check(completed_bytes==bytes_for_size(size),"wrong write completion byte count");acknowledge_result();end
    endtask
    task automatic wait_pad(input integer wanted);
        integer timeout;
        begin timeout=0;while(pad_state!=wanted && timeout<5000)begin ticks(1);timeout=timeout+1;end
            check(pad_state==wanted,"requested adapter phase not reached");end
    endtask
    task automatic wait_bg;
        integer timeout;
        begin timeout=0;while(!bg && timeout<5000)begin ticks(1);timeout=timeout+1;end
            check(bg && ack && released && !front_active && !actual_addr_en && !actual_data_en && !actual_ctrl_en,
                  "DMA grant before drain and isolation");end
    endtask
    // Stable snapshots are collected via real GPIO reads. The separately
    // compiled, unchanged C host transport consumes these in a replay test.
    // This is source-level host evidence, not a running Emu68 kernel.
    task automatic capture_snapshot(input string label);
        integer slot,regno,page;reg [15:0] value;
        begin
            for(slot=0;slot<2;slot=slot+1)begin
                gpio_write(5,slot);
                for(regno=0;regno<7;regno=regno+1)begin
                    gpio_read(regno,value);
                    $fdisplay(snapshot_fd,"%s,%0d,R,%0d,%04x",label,slot,regno,value);
                end
                for(page=0;page<9;page=page+1)begin
                    gpio_write(7,page);gpio_read(7,value);
                    $fdisplay(snapshot_fd,"%s,%0d,P,%0d,%04x",label,slot,page,value);
                end
            end
            gpio_write(5,0);
        end
    endtask

    always @(posedge clk or negedge reset_n) begin:respond
        integer b,offset,amount,remaining;reg [7:0] wanted_byte;
        if(!reset_n)begin response_count<=0;dsack_n<=3;sterm_n<=1;berr_n<=1;write_checked<=0;end
        else if(response_window)begin
            if(response_count<respond_after)response_count<=response_count+1;
            if(response_count>=respond_after)begin
                if(response_mode==1 || response_mode==3)sterm_n<=0;
                else if(response_mode==2)berr_n<=0;
                else dsack_n<=width_bytes==1 ? 2'b10 : width_bytes==2 ? 2'b01 : 2'b00;
            end
            if(!write_checked)begin
                observed_beats=observed_beats+1;write_checked<=1;
                if(!kel_rw)begin
                    remaining=request_byte_count-accepted_write_bytes;
                    amount=transfer_amount(remaining,width_bytes,kel_a[1:0]);
                    offset=width_bytes==1 ? 0 : width_bytes==2 ? kel_a[0] : kel_a[1:0];
                    check(kel_a==transaction_address+accepted_write_bytes,"write split subcycle address mismatch");
                    for(b=0;b<amount;b=b+1)begin
                        wanted_byte=(transaction_payload>>((request_byte_count-accepted_write_bytes-b-1)*8))&8'hff;
                        check(kel_d[31-(offset+b)*8 -: 8]===wanted_byte,"wrong byte on accepted KEL write lane");
                    end
                    accepted_write_bytes=accepted_write_bytes+amount;
                end
            end
        end else begin response_count<=0;dsack_n<=3;sterm_n<=1;berr_n<=1;write_checked<=0;end
    end
    always @(negedge kel_as_n)if(backend_reset_n && !external_active)begin
        address_at_as=kel_a;#1;
        check(phase_fall_seen,"AS asserted away from a real falling CPUCLK phase");
        check(kel_a===logical_address,"address latch permutation/settling mismatch at AS");
        check(actual_addr_en && actual_ctrl_en && actual_data_en && !addr_le,"banks not settled before AS");
        check(kel_fc==5 && kel_rw==mc_rw,"control tuple not stable at AS");
    end
    always @(da)begin
        if(backend_reset_n && monitor && !suppress_monitor && hold_check_valid)
            check($realtime-latch_closed>=20,"address not held for the digital hold contract after LE");
        last_da_change=$realtime;
    end
    always @(posedge addr_le)if(backend_reset_n && monitor && !suppress_monitor)begin
        check($realtime-last_da_change>=20,"DA address lacked the digital setup interval before LE");
        latch_opened=$realtime;hold_check_valid=0;
    end
    always @(negedge addr_le)if(backend_reset_n && monitor && !suppress_monitor)begin
        check($realtime-latch_opened>=20,"LE pulse shorter than the digital contract");
        latch_closed=$realtime;hold_check_valid=1;
    end
    always @(negedge backend_reset_n)hold_check_valid=0;
    always @(negedge pg)if(POWER_ROUTED && reset_n && armed)last_pg_fall=$realtime;
    always @(posedge fault_release_settled)if(POWER_ROUTED && reset_n && monitor)
        check($realtime-last_pg_fall>=40,"PG release certificate preceded four complete fabric periods");
    always @(negedge kel_ds_n)if(response_mode==3 && reset_n)zero_wait_write_ds_seen=1;
    always @(posedge clk)begin
        #1;
        if(monitor && !suppress_monitor)begin
            check(disabled_da_oe===0 && !disabled_le && disabled_addr && disabled_data && disabled_ctrl && !disabled_ctrl_oe,
                  "default adapter must remain disabled");
            if(reset_n)begin
                states_seen=states_seen|(16'b1<<pad_state);
                if(addr_le)check(!actual_data_en && !actual_addr_en && !actual_ctrl_en && da_oe===32'hffffffff,
                                 "latch open while a KEL bank is connected");
                if(backend_reset_n && !kel_as_n && !external_active)begin
                    check(kel_a===address_at_as,"address changed during active AS");
                    check(!addr_le,"latch re-opened inside an active physical subcycle");
                    check(stack.engine.phase_rise===phase_rise && stack.engine.phase_fall===phase_fall,
                          "CPUCLK phase was masked during active AS");
                    if(kel_rw)check(data_req_n===0 && actual_data_en && da_oe===0 && !write_intent,
                                    "READ must connect CBTD with all FPGA DA drivers Z");
                end
                if(released)check(!actual_addr_en && !actual_data_en && !actual_ctrl_en && da_oe===0,
                                  "release_certificate_before_external_isolation");
                if(ack)check(released && !front_active && !actual_addr_en && !actual_data_en && !actual_ctrl_en,
                             "quiescent ACK before physical-model isolation");
                if(bg)check(ack && released && !permit && !actual_addr_en && !actual_data_en && !actual_ctrl_en,
                            "BG overlaps CPU physical-model drive");
                if(done)check(released,"stack retires before adapter releases");
            end
            $fdisplay(trace_fd,"%0t,%0d,%0d,%b,%b,%b,%b,%b,%b,%b,%b,%b,%b,%b,%b,%b,%b,%08x,%08x,%08x,%b,%b,%b",
                $time,engine_state,pad_state,reset_n,phase_rise_seen,phase_fall_seen,kel_as_n,kel_ds_n,kel_rw,
                addr_le,addr_req_n,data_req_n,ctrl_req_n,actual_addr_en,actual_data_en,actual_ctrl_en,
                write_intent,kel_a,kel_d,da,ack,hold_req,bg);
        end
    end
    initial begin
        if($test$plusargs("UNSAFE_GUARD_DELAY"))guard_off_ns=200;
        trace_fd=$fopen("fpga_da_trace.csv","w");
        snapshot_fd=$fopen("host_pg_snapshots.csv","w");
        $fdisplay(snapshot_fd,"snapshot,slot,kind,index,value_hex");
        $fdisplay(trace_fd,"time_ps,engine_state,pad_state,reset_n,phase_rise,phase_fall,AS_n,DS_n,RW,ADDR_LE,ADDR_REQ_n,DATA_REQ_n,CTRL_REQ_n,addr_enable,data_enable,ctrl_enable,engine_write_intent,KEL_A,KEL_D,DA,ACK,HOLD,BG");
        $dumpfile("fpga_da_adapter.vcd");$dumpvars(0,tb_v149_fpga_da_adapter);
        #1;pg=0;monitor=1;fresh();
        read_case(32'h12345678,3,4,expected_read(32'h12345678,4));
        pass("GPIO_frontend_full_32bit_address_read_through_CBTD");
        write_case(32'h89abcdef,3,4,32'hc35aa596);
        pass("GPIO_write_unaligned_split_with_distinct_address_data_maps");

        for(i=0;i<32;i=i+1)begin
            fixed_read=0;read_case(32'h01000000|(32'b1<<i),0,4,expected_read(32'h01000000|(32'b1<<i),1));
        end
        pass("all_32_address_bits_walked_through_external_latches");
        fixed_read=1;
        for(i=0;i<32;i=i+1)begin fixed_read_value=32'b1<<i;read_case(32'h34567800,3,4,32'b1<<i);end
        fixed_read=0;
        pass("all_32_read_bits_walked_through_CBTD_and_inverse_map");
        for(i=0;i<32;i=i+1)write_case(32'h34567800,3,4,32'b1<<i);
        pass("all_32_write_bits_walked_through_DA_and_CBTD");

        for(w=1;w<=4;w=w*2)for(s=0;s<3;s=s+1)for(i=0;i<4;i=i+1)begin
            j=s==0 ? 0 : s==1 ? 1 : 3;
            read_case(32'h50607080+i,j[1:0],w,expected_read(32'h50607080+i,bytes_for_size(j[1:0])));
            write_case(32'h50607080+i,j[1:0],w,32'hc3a55a69);
        end
        pass("72_dynamic_width_alignment_read_write_cases");

        response_mode=1;read_case(32'ha1b2c3d0,3,4,expected_read(32'ha1b2c3d0,4));response_mode=0;
        pass("STERM_read_uses_same_bidirectional_path");
        response_mode=3;respond_after=0;zero_wait_write_ds_seen=0;
        write_case(32'h31415920,3,4,32'hc35a9669);
        check(!zero_wait_write_ds_seen,"zero-wait STERM write unexpectedly needed DS assertion");
        response_mode=0;respond_after=12;
        pass("zero_wait_STERM_write_accepts_AS_and_prepared_data_before_DS");

        fresh();respond_after=150;width_bytes=4;
        enqueue(1,32'h12345678,0,3);
        gpio_write(5,1);gpio_write(6,16'h80ab);gpio_write(2,16'hef00);gpio_write(3,16'h2fcd);
        n=0;while(front.protocol_core.done_valid!==2'b11 && n<5000)begin ticks(1);n=n+1;end
        check(front.protocol_core.done_valid===2'b11 && !fatal,"both queued slots must complete without overwrite");
        gpio_read(0,lo);gpio_read(1,hi);check({hi,lo}===expected_read(32'habcdef00,4),"slot1 data/sequence mixed");
        acknowledge_result();gpio_write(5,0);
        gpio_read(0,lo);gpio_read(1,hi);check({hi,lo}===expected_read(32'h12345678,4),"slot0 data/sequence mixed");
        acknowledge_result();
        pass("two_real_protocol_slots_complete_in_order_with_pad_release_between_them");

        fresh();respond_after=120;width_bytes=4;
        enqueue(1,32'h12345678,0,3);
        n=0;while(kel_as_n && n<2000)begin ticks(1);n=n+1;end
        check(!kel_as_n,"active cycle not reached for protocol-fault injection");
        gpio_write(4,16'hffff);
        check(fatal && !kel_as_n && fpga_ready && actual_addr_en && actual_data_en,
              "protocol fault cut an in-flight cycle or faked READY loss");
        n=0;while(!front.protocol_core.done_valid[0] && n<5000)begin ticks(1);n=n+1;end
        check(front.protocol_core.done_valid[0] && front.protocol_core.result[0]===1 && released && !sticky_fault,
              "admitted cycle failed to drain after frontend fault");
        gpio_read(0,lo);gpio_read(1,hi);check({hi,lo}===expected_read(32'h12345678,4),"fault drain lost read data");
        pass("frontend_protocol_fault_blocks_admission_but_drains_admitted_cycle");

        // BR may arrive in every preparation/active/release state. The
        // already admitted descriptor drains; no new descriptor starts in DMA.
        for(target=1;target<=10;target=target+1)begin
            fresh();width_bytes=4;respond_after=35;
            fork
                begin enqueue(1,32'h12345678,0,3);end
                begin wait_pad(target);br_n=0;end
            join
            wait_completion(1);wait_bg();acknowledge_result();
            bgack_n=0;br_n=1;external_active=1;ticks(40);
            enqueue(1,32'habcdef00,0,3);ticks(20);
            check(pi_busy && !front_active && !actual_addr_en && !actual_data_en && !actual_ctrl_en,
                  "queued descriptor began while external DMA owned the bus");
            external_active=0;bgack_n=1;
            wait_completion(1);gpio_read(0,lo);gpio_read(1,hi);
            check({hi,lo}===expected_read(32'habcdef00,4),"queued DMA descriptor lost after reacquisition");
            acknowledge_result();
        end
        pass("DMA_in_each_of_10_pad_phases_drains_and_replays_queued_work");

        for(loss_kind=0;loss_kind<3;loss_kind=loss_kind+1)begin
            for(target=1;target<=10;target=target+1)begin
                fresh();respond_after=35;
                fork
                    begin enqueue(0,32'h12345678,32'h55aa6996,3);end
                    begin
                        wait_pad(target);#1;
                        case(loss_kind)0:pg=0;1:cpurst_n=0;2:cdone=0;endcase
                        #1;
                        if(loss_kind!=0 || POWER_ROUTED)check(da_oe===0 && !addr_le && addr_req_n && data_req_n && ctrl_req_n,
                                 "asynchronous reset/config loss did not release FPGA intents");
                        else check(!addr_en && !data_en && !ctrl_en && !permit_at_fpga && !hold_at_fpga,
                                   "PG loss failed to close external authority and buffered handshakes");
                    end
                join
                ticks(25);check(!actual_addr_en && !actual_data_en && !actual_ctrl_en && !bg,
                                "safety loss failed to isolate external bank model");
                if(loss_kind==0 && POWER_ROUTED)check(power_fault && fatal && released &&
                    front.protocol_core.done_valid[0] && front.protocol_core.result[0]===4 && !front_active,
                    "PG abort must retire the active descriptor as an error, preserving frontend state");
            end
        end
        pass("30_PG_external_isolations_or_CPURST_configuration_aborts_across_all_pad_phases");

        if(!POWER_ROUTED)begin
        // Preserve the V148 missing-PG witness for old netlists.
        fresh();respond_after=120;
        fork
            begin enqueue(1,32'h12345678,0,3);end
            begin wait_pad(9);pg=0;end
        join
        ticks(100);check(front_active && !actual_addr_en && !actual_data_en && !actual_ctrl_en,
                         "PG witness must retain unfinished internal cycle while isolated");
        pg=1;ticks(150);
        check(front_active && hold_req && !permit && !ack && !bg && !actual_addr_en && !actual_data_en && !actual_ctrl_en,
              "PG return must not silently re-enable unfinished physical cycle");
        fresh();read_case(32'h12345678,3,4,expected_read(32'h12345678,4));
        pass("PG_without_FPGA_feedback_stays_HOLD_until_explicit_common_reset");
        end else begin
            // A sub-fabric-period pulse must trip asynchronously. The frontend
            // keeps both accepted sequence numbers; only the active descriptor
            // receives ENGINE_ERROR. Queued work stays quarantined under FATAL.
            fresh();respond_after=20000;
            enqueue(1,32'h12345678,0,3);
            gpio_write(5,1);gpio_write(6,16'h80ab);gpio_write(2,16'hef00);gpio_write(3,16'h2fcd);
            check(front_active && front.protocol_core.busy===2'b11,"PG host witness needs active and queued descriptors");
            capture_snapshot("before_pg");
            @(negedge clk);#1;pg=0;#1;
            check(power_fault && !backend_reset_n && da_oe===0 && !addr_le &&
                  addr_req_n && data_req_n && ctrl_req_n && !fpga_ready,
                  "short PG pulse did not asynchronously stop backend and latch fault");
            #1;pg=1;ticks(100);
            check(power_fault && fatal && !fpga_ready && !backend_reset_n && released &&
                  front.protocol_core.done_valid===2'b01 && front.protocol_core.busy===2'b10 &&
                  front.protocol_core.result[0]===4 && front.protocol_core.completed[0]===16'd1 &&
                  front.protocol_core.accepted[0]===16'd1 && front.protocol_core.accepted[1]===16'd1 &&
                  front.protocol_core.completed[1]===16'd0 && !front_active && rdata===0,
                  "PG recovery lost counters, replayed queued work, or published read success");
            capture_snapshot("after_pg_fault");
            n=observed_beats;ticks(150);
            check(observed_beats==n && !actual_addr_en && !actual_data_en && !actual_ctrl_en &&
                  !permit && !bg && !req_ready,"PG return silently resumed the old bus transaction");
            capture_snapshot("after_pg_recovery");
            pass("short_PG_pulse_preserves_host_counters_reports_error_and_quarantines_queued_work");
            // The old host context must observe unarmed state after a common
            // reset; a new GPIO ARM/read is a separate, explicit restart.
            cdone=0;ticks(10);cdone=1;ticks(100);
            check(!armed && !fatal && !power_fault && fpga_ready,"common reset failed to clear the recovery latch safely");
            capture_snapshot("after_common_reset");
            fresh();read_case(32'h12345678,3,4,expected_read(32'h12345678,4));
            pass("common_reset_requires_new_host_ARM_before_fresh_read");

            fresh();respond_after=12;
            fork
                begin enqueue(1,32'h12345678,0,3);end
                begin @(posedge backend_done);#1;pg=0;end
            join
            ticks(30);wait_completion(4);
            check(fatal && power_fault && front.protocol_core.result[0]===4,
                  "PG between backend done and frontend publication leaked an OK completion");
            pass("PG_between_backend_done_and_frontend_publication_cancels_success");

            fresh();enqueue(1,32'h12345678,0,3);wait_completion(1);
            pg=0;ticks(100);
            check(fatal && power_fault && !front_active && front.protocol_core.result[0]===1 &&
                  front.protocol_core.done_valid[0] && released,
                  "PG after immutable completion must retain diagnostics and add a fatal gate");
            capture_snapshot("after_success_pg");
            pass("PG_after_retirement_blocks_host_data_publication_without_rewriting_result");
        end

        fresh();response_mode=2;enqueue(1,32'h10203040,0,3);wait_completion(2);
        check(fatal && sticky_fault && released && fpga_ready,"BERR must stop admission without faking READY loss");
        pass("BERR_failure_drains_then_reports_without_READY_drop");
        fresh();gpio_write(5,0);gpio_write(6,16'h8010);gpio_write(2,16'h3040);gpio_write(3,16'h0420);wait_completion(4);
        check(fatal && released,"unsupported FC must fail closed");
        pass("invalid_FC_rejected_before_any_latch_or_bus_activity");

        check((states_seen&16'h07ff)==16'h07ff,"not all adapter states covered");
        $display("FPGA_DA_PASS|scenarios=%0d|checks=%0d|states=%04x",scenarios,checks,states_seen);
        monitor=0;$fclose(trace_fd);$fclose(snapshot_fd);$finish;
    end
    initial begin #20000000;$fatal(1,"global FPGA DA test timeout");end
endmodule
`default_nettype wire
