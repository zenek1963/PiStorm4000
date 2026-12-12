// SPDX-License-Identifier: MIT
// Executable T8Q144 board core. Efinity periphery owns physical GPIO buffers
// and PLL; *_IN/OUT/OE are explicit fabric-side periphery signals.
// Enabled transport, cycle engine, pad permutation and power guards are real.
// Generic synthesis/simulation is NOT Efinity fit/STA or hardware approval.
`default_nettype none
module p4000_v198_fpga_top (
    input wire clk100, input wire cpu25, input wire pll_locked,
    output wire pll_reset_n, output wire PI_CONFIG_DONE,
    input wire [2:0] PI_A, input wire [15:0] PI_D_IN,
    output wire [15:0] PI_D_OUT, output wire [15:0] PI_D_OE,
    input wire PI_RD, input wire PI_WR, input wire PI_RESET_REQUEST,
    output reg [2:0] PI_IPL_N, output wire PI_RESET_SENSE_N,
    input wire [31:0] DA_IN, output wire [31:0] DA_OUT, output wire [31:0] DA_OE,
    output wire ADDR_LE, output wire ADDR_REQUEST_N,
    output wire DATA_REQUEST_N, output wire CTRL_REQUEST_N, output wire [9:0] CTRL_PAD_OE,
    output wire MC_AS_N_OUT, output wire MC_DS_N_OUT, output wire MC_RW_OUT,
    output wire [1:0] MC_SIZE_OUT, output wire [2:0] MC_FC_OUT,
    output wire MC_RMC_N_OUT, output wire MC_CIOUT_N_OUT, input wire BUS_CIIN_N,
    input wire [1:0] BUS_DSACK_N, input wire BUS_STERM_N, input wire BUS_BERR_N,
    input wire BUS_HALT_N, input wire BUS_AVEC_N, input wire BUS_CPURST_N,
    input wire BUS_RESET_SENSE_N, input wire [2:0] BUS_IPL_N,
    input wire FPGA_POWER_GOOD, input wire HOLD_REQ, input wire NEW_CYCLE_PERMIT,
    output wire QUIESCENT_ACK, output wire FPGA_READY, output wire RESET_REQUEST
);
    wire common_reset_n,phase_rise,phase_fall,clock_qualified,clock_fault;
    // Configuration starts the PLL; stable motherboard clock at configuration
    // is a hardware prerequisite. Automatic clock-stop recovery is not claimed.
    wire ctrl_enable;
    // One fabric interface pin per physical control pad. The enable logic is shared.
    assign CTRL_PAD_OE = {10{ctrl_enable}};
    // CSO drives completion before the pad switches to this user-mode signal.
    assign PI_CONFIG_DONE = 1'b1;
    assign pll_reset_n=1'b1;
    p4000_v198_clock_reset clocks(.clk100(clk100),.cpu25(cpu25),.pll_locked(pll_locked),
        .reset_n(common_reset_n),.phase_rise(phase_rise),.phase_fall(phase_fall),
        .qualified(clock_qualified),.phase_fault(clock_fault));
    (* ASYNC_REG="TRUE" *) reg [2:0] ipl_meta,ipl_sync;
    reg [2:0] ipl_previous;
    (* ASYNC_REG="TRUE" *) reg [1:0] cpurst_sync,reset_sense_sync;
    always @(posedge clk100 or negedge common_reset_n) begin
        if (!common_reset_n) begin
            ipl_meta<=7;ipl_sync<=7;ipl_previous<=7;PI_IPL_N<=7;
            cpurst_sync<=0;reset_sense_sync<=0;
        end else begin
            ipl_meta<=BUS_IPL_N;ipl_sync<=ipl_meta;ipl_previous<=ipl_sync;
            if(ipl_sync==ipl_previous) PI_IPL_N<=ipl_sync;
            cpurst_sync<={cpurst_sync[0],BUS_CPURST_N};
            reset_sense_sync<={reset_sense_sync[0],BUS_RESET_SENSE_N};
        end
    end
    assign PI_RESET_SENSE_N=reset_sense_sync[1];
    wire req_iack,req_tas;
    // External accesses are always noncacheable. CIIN is physically received;
    // no cache fill or burst is enabled regardless of its value.
    wire unused_ciin = BUS_CIIN_N;
    wire req_valid,req_ready,stack_req_ready,req_slot,req_read,front_active,armed,fatal,pi_busy,io_fault;
    // The CPLD releases this synchronized barrier only after physical ARM,
    // READY, power-good and bus acquisition. After ARM, arbitration retains
    // ownership of cycle admission without disarming on a normal DMA grant.
    wire barrier_start_allowed;
    wire response_idle;
    wire [1:0] qualified_dsack_n;
    wire qualified_sterm_n,qualified_avec_n,qualified_berr_n,qualified_halt_n;
    wire [15:0] req_sequence;
    wire [31:0] req_address,req_wdata;
    wire [1:0] req_size;wire [2:0] req_fc;
    wire done,backend_done,stack_active,backend_released,released,power_qualified;
    wire backend_reset_n,power_fault,fault_release_settled;
    wire [2:0] backend_result,result;wire [31:0] backend_rdata,rdata;
    wire safe_reset = power_qualified && !armed && !front_active && !stack_active && released;
    p4000_v198_reset_request reset_control(.clk(clk100),.reset_n(common_reset_n && power_qualified),
        .request_async(PI_RESET_REQUEST),.safe_to_assert(safe_reset),.request_out(RESET_REQUEST));
    p4000_frontend_candidate frontend(
        .clk(clk100),.reset_n(common_reset_n),.PI_A(PI_A),.PI_D_IN(PI_D_IN),
        .PI_D_OUT(PI_D_OUT),.PI_D_OE(PI_D_OE),.PI_WR(PI_WR),.PI_RD(PI_RD),
        .pi_txn_in_progress(pi_busy),.io_fault(io_fault),
        .commissioning_enable(power_qualified && cpurst_sync[1] && reset_sense_sync[1] &&
                              !RESET_REQUEST && (armed || barrier_start_allowed)),
        .hold_req_async(HOLD_REQ),.new_cycle_permit_async(NEW_CYCLE_PERMIT),
        .addr_outputs_off(released),.data_outputs_off(released),.control_outputs_off(released),
        .quiescent_ack(QUIESCENT_ACK),.barrier_start_allowed(barrier_start_allowed),
        .engine_req_valid(req_valid),.engine_req_ready(req_ready),.engine_req_slot(req_slot),
        .engine_req_sequence(req_sequence),.engine_req_address(req_address),.engine_req_wdata(req_wdata),
        .engine_req_size(req_size),.engine_req_read(req_read),.engine_req_fc(req_fc),.engine_req_iack(req_iack),.engine_req_tas(req_tas),
        .engine_done(done),.engine_result(result),.engine_rdata(rdata),.engine_active(front_active),
        .armed(armed),.fatal(fatal),.fatal_code());
    p4000_v198_response_capture responses(
        .clk(clk100),.reset_n(backend_reset_n),.phase_rise(phase_rise),
        .cycle_active(ctrl_enable && !MC_AS_N_OUT),.transaction_active(stack_active),
        .raw_dsack_n(BUS_DSACK_N),.raw_sterm_n(BUS_STERM_N),.raw_avec_n(BUS_AVEC_N),
        .raw_berr_n(BUS_BERR_N),.raw_halt_n(BUS_HALT_N),
        .dsack_n(qualified_dsack_n),.sterm_n(qualified_sterm_n),.avec_n(qualified_avec_n),
        .berr_n(qualified_berr_n),.halt_n(qualified_halt_n),
        .admission_idle(response_idle),.response_mature());
    assign req_ready=stack_req_ready && response_idle;
    p4000_v149_engine_pad_stack #(.ENABLE_STACK(1'b1)) stack(
        .clk(clk100),.reset_n(backend_reset_n),.phase_rise(phase_rise),.phase_fall(phase_fall),
        .req_valid(req_valid && response_idle),.req_ready(stack_req_ready),.req_slot(req_slot),.req_sequence(req_sequence),
        .req_address(req_address),.req_wdata(req_wdata),.req_size(req_size),.req_read(req_read),.req_fc(req_fc),.req_iack(req_iack),.req_tas(req_tas),
        .done(backend_done),.result(backend_result),.rdata(backend_rdata),.active(stack_active),
        .sticky_fault(),.error_reason(),.completed_bytes(),.completed_subcycles(),
        .bus_dsack_n(qualified_dsack_n),.bus_sterm_n(qualified_sterm_n),.bus_berr_n(qualified_berr_n),
        .bus_halt_n(qualified_halt_n),.bus_avec_n(qualified_avec_n),.bus_reset_n(BUS_CPURST_N && BUS_RESET_SENSE_N),
        .DA_IN(DA_IN),.DA_OUT(DA_OUT),.DA_OE(DA_OE),.ADDR_LE(ADDR_LE),
        .ADDR_REQUEST_N(ADDR_REQUEST_N),.DATA_REQUEST_N(DATA_REQUEST_N),.CTRL_REQUEST_N(CTRL_REQUEST_N),
        .CTRL_PAD_OE(ctrl_enable),.MC_AS_N_OUT(MC_AS_N_OUT),.MC_DS_N_OUT(MC_DS_N_OUT),
        .MC_RW_OUT(MC_RW_OUT),.MC_SIZE_OUT(MC_SIZE_OUT),.MC_FC_OUT(MC_FC_OUT),
        .MC_RMC_N_OUT(MC_RMC_N_OUT),.MC_CIOUT_N_OUT(MC_CIOUT_N_OUT),
        .outputs_released(backend_released),.engine_state(),.pad_state(),
        .debug_logical_address(),.engine_write_drive_intent());
    p4000_v149_power_guard #(.ENABLE_GUARD(1'b1)) guard(
        .clk(clk100),.common_reset_n(common_reset_n),.pg_async(FPGA_POWER_GOOD && clock_qualified),
        .frontend_active(front_active),.backend_done(backend_done),.backend_result(backend_result),
        .backend_rdata(backend_rdata),.backend_released(backend_released),.backend_reset_n(backend_reset_n),
        .power_qualified(power_qualified),.power_fault(power_fault),.fpga_ready(FPGA_READY),
        .frontend_done(done),.frontend_result(result),.frontend_rdata(rdata),
        .frontend_released(released),.fault_release_settled(fault_release_settled));
endmodule
`default_nettype wire
