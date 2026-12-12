// SPDX-License-Identifier: MIT
// Pistorm4000 V146: draft-1 register/queue frontend. NOT an Efinix top-level.
// No physical m68k engine, pin mapping, PLL or approved bitstream is supplied.
// Register writes, commissioning_enable and the engine interface are synchronous
// to clk. The GPIO adapter has a separate, explicit bundled-data CDC contract.
`default_nettype none
module p4000_protocol32_candidate (
    input wire clk,
    input wire reset_n,
    input wire commissioning_enable,
    input wire io_fault,
    input wire reg_wr,
    input wire [2:0] reg_addr,
    input wire [15:0] reg_wdata,
    output reg [15:0] reg_rdata,
    output wire pi_txn_in_progress,

    input wire hold_req_async,
    input wire new_cycle_permit_async,
    input wire addr_outputs_off,
    input wire data_outputs_off,
    input wire control_outputs_off,
    output wire quiescent_ack,
    output wire barrier_start_allowed,

    // Revocable admission offer, NOT AXI: a stalled offer may be withdrawn
    // by HOLD or a fault. Transfer occurs only at posedge valid && ready.
    // Payload stays owned by its slot until a real completion and host ACK.
    output wire engine_req_valid,
    input wire engine_req_ready,
    output wire engine_req_slot,
    output wire [15:0] engine_req_sequence,
    output wire [31:0] engine_req_address,
    output wire [31:0] engine_req_wdata,
    output wire [1:0] engine_req_size,
    output wire engine_req_read,
    output wire engine_req_iack,
    output wire engine_req_tas,
    output wire [2:0] engine_req_fc,
    input wire engine_done,
    input wire [2:0] engine_result, // 1 OK, 2 BERR, 3 RESET, 4 ENGINE_ERROR
    input wire [31:0] engine_rdata,
    output reg engine_active,
    output reg armed,
    output reg fatal,
    output reg [7:0] fatal_code
);
    localparam [15:0] ABI_ID = 16'h5034;
    localparam [15:0] ABI_DRAFT = 16'h0001;
    localparam [15:0] ABI_CAPS = 16'h077f; // bit10 V200 pin contract, bit9 TAS, bit8 IACK; general ATOMIC(bit7) remains absent
    localparam [15:0] CMD_DISARM = 16'ha100;
    localparam [15:0] CMD_ARM = 16'ha101;
    localparam [15:0] CMD_ACK_RESULT = 16'ha102;

    localparam [7:0] E_UNARMED = 8'd1, E_LOCKED = 8'd2, E_FRAME = 8'd3,
        E_FORMAT = 8'd4, E_CONTROL = 8'd5, E_ARM = 8'd6,
        E_DISARM = 8'd7, E_ACK = 8'd8, E_ENGINE = 8'd9,
        E_COMMISSION = 8'd10, E_QUEUE = 8'd11, E_IO = 8'd12;

    reg selected_slot;
    reg [3:0] read_page;
    reg [31:0] slot_address [0:1];
    reg [31:0] slot_wdata [0:1];
    reg [31:0] slot_rdata [0:1];
    reg [15:0] slot_commit_word [0:1];
    reg [15:0] accepted [0:1];
    reg [15:0] completed [0:1];
    reg [2:0] result [0:1];
    reg [1:0] busy, done_valid;
    reg [1:0] valid_low, valid_ext, valid_data_low, valid_data_high;

    reg queue_slot [0:1];
    reg queue_rd, queue_wr;
    reg [1:0] queue_count;
    reg active_slot;
    reg [15:0] active_sequence;
    wire head_slot = queue_slot[queue_rd];
    wire all_outputs_off = addr_outputs_off && data_outputs_off && control_outputs_off;
    wire any_staging = |(valid_low | valid_ext | valid_data_low | valid_data_high);
    wire selected_locked = busy[selected_slot] || done_valid[selected_slot];
    wire [1:0] requested_size = reg_wdata[9:8];
    wire requested_read = reg_wdata[10];
    wire requested_iack = reg_wdata[14];
    wire requested_tas = reg_wdata[15];
    wire tas_format_valid = requested_read && requested_size==0 &&
        (reg_wdata[13:11]==1 || reg_wdata[13:11]==5);
    wire [31:0] commit_address = {slot_address[selected_slot][31:24],
        reg_wdata[7:0],slot_address[selected_slot][15:0]};
    wire iack_format_valid = requested_read && requested_size==0 &&
        reg_wdata[13:11]==7 && (commit_address & 32'hfffffff1)==32'hfffffff1 &&
        commit_address[3:1]!=0;
    reg [7:0] write_error;
    reg [7:0] runtime_error;

    // The unchanged V143/V145 barrier now directly gates a real two-slot
    // admission point. V198 adds a strictly encoded IACK descriptor/capability.
    // A TAS descriptor spans its read and write inside one engine_active interval.
    // No second queue admission/continuation bypass is needed. CAS remains absent.
    p4000_fpga_quiesce_candidate barrier (
        .clk(clk), .reset_n(reset_n),
        .hold_req_async(hold_req_async),
        .new_cycle_permit_async(new_cycle_permit_async),
        .cycle_active(engine_active),
        .atomic_sequence_active(1'b0), .atomic_continuation(1'b0),
        .addr_outputs_off(addr_outputs_off),
        .data_outputs_off(data_outputs_off),
        .control_outputs_off(control_outputs_off),
        .start_allowed(barrier_start_allowed), .quiescent_ack(quiescent_ack)
    );

    always @* begin
        runtime_error = 8'd0;
        if (io_fault)
            runtime_error = E_IO;
        else if (armed && !commissioning_enable)
            runtime_error = E_COMMISSION;
        else if (engine_done && (!engine_active || engine_result != 3'd1))
            runtime_error = E_ENGINE;
    end

    // Validate before *any* payload mutation. Busy and completed/unacknowledged
    // slots are immutable, including on their completion clock edge.
    always @* begin
        write_error = 8'd0;
        if (reg_wr) begin
            case (reg_addr)
                3'd0, 3'd1, 3'd2, 3'd3, 3'd6: begin
                    if (!armed || fatal)
                        write_error = E_UNARMED;
                    else if (runtime_error != 0)
                        write_error = runtime_error;
                    else if (selected_locked)
                        write_error = E_LOCKED;
                    else begin
                        case (reg_addr)
                            3'd0: if (valid_data_low[selected_slot]) write_error = E_FRAME;
                            3'd1: if (valid_data_high[selected_slot]) write_error = E_FRAME;
                            3'd2: if (valid_low[selected_slot]) write_error = E_FRAME;
                            3'd6: begin
                                if (reg_wdata[15:8] != 8'h80) write_error = E_FORMAT;
                                else if (valid_ext[selected_slot]) write_error = E_FRAME;
                            end
                            3'd3: begin
                                if (requested_size == 2'd2 || (requested_iack && requested_tas) ||
                                    (requested_iack && !iack_format_valid) ||
                                    (requested_tas && !tas_format_valid))
                                    write_error = E_FORMAT;
                                else if (!valid_low[selected_slot] || !valid_ext[selected_slot])
                                    write_error = E_FRAME;
                                else if (!requested_read &&
                                         !(valid_data_low[selected_slot] && valid_data_high[selected_slot]))
                                    write_error = E_FRAME;
                                else if (requested_read &&
                                         (valid_data_low[selected_slot] || valid_data_high[selected_slot]))
                                    write_error = E_FRAME;
                                else if (queue_count == 2)
                                    write_error = E_QUEUE;
                            end
                            default: write_error = E_FORMAT;
                        endcase
                    end
                end
                // Old CONTROL has primary-master/reset side effects that
                // draft 1 deliberately does not inherit from A1200 firmware.
                3'd4: write_error = E_CONTROL;
                3'd5: if (reg_wdata[15:1] != 0) write_error = E_FORMAT;
                3'd7: begin
                    if (reg_wdata <= 16'd8) begin end // diagnostic page selection
                    else if (reg_wdata == CMD_ARM) begin
                        if (armed || fatal || runtime_error != 0 || !commissioning_enable ||
                            engine_active || busy != 0 || queue_count != 0 ||
                            done_valid != 0 || any_staging)
                            write_error = E_ARM;
                    end else if (reg_wdata == CMD_DISARM) begin
                        if (engine_active || busy != 0 || queue_count != 0 || any_staging)
                            write_error = E_DISARM;
                    end else if (reg_wdata == CMD_ACK_RESULT) begin
                        if (busy[selected_slot] || !done_valid[selected_slot])
                            write_error = E_ACK;
                    end else write_error = E_FORMAT;
                end
                default: write_error = E_FORMAT;
            endcase
        end
    end

    wire do_write = reg_wr && write_error == 0;
    wire push_queue = do_write && reg_addr == 3'd3;
    assign engine_req_valid = reset_n && armed && !fatal && commissioning_enable &&
        runtime_error == 0 && write_error == 0 && !engine_active && queue_count != 0 &&
        barrier_start_allowed && all_outputs_off;
    wire pop_queue = engine_req_valid && engine_req_ready;
    assign engine_req_slot = head_slot;
    assign engine_req_sequence = accepted[head_slot];
    assign engine_req_address = slot_address[head_slot];
    assign engine_req_wdata = slot_wdata[head_slot];
    assign engine_req_size = slot_commit_word[head_slot][9:8];
    assign engine_req_read = slot_commit_word[head_slot][10];
    assign engine_req_iack = slot_commit_word[head_slot][14];
    assign engine_req_tas = slot_commit_word[head_slot][15];
    assign engine_req_fc = slot_commit_word[head_slot][13:11];
    assign pi_txn_in_progress = busy[selected_slot];

    always @* begin
        reg_rdata = 16'd0;
        case (reg_addr)
            3'd0: reg_rdata = slot_rdata[selected_slot][15:0];
            3'd1: reg_rdata = slot_rdata[selected_slot][31:16];
            3'd2: reg_rdata = slot_address[selected_slot][15:0];
            3'd3: reg_rdata = slot_commit_word[selected_slot];
            3'd4: begin
                reg_rdata[7] = busy[selected_slot];
                reg_rdata[6] = done_valid[selected_slot] && result[selected_slot] == 3'd1;
            end
            3'd5: reg_rdata = {15'd0, selected_slot};
            3'd6: reg_rdata = {valid_ext[selected_slot], 7'd0, slot_address[selected_slot][31:24]};
            3'd7: begin
                case (read_page)
                    4'd0: reg_rdata = ABI_ID;
                    4'd1: reg_rdata = ABI_DRAFT;
                    4'd2: reg_rdata = ABI_CAPS;
                    4'd3: begin
                        reg_rdata[0] = armed;
                        reg_rdata[1] = fatal;
                        reg_rdata[2] = engine_active;
                        reg_rdata[3] = quiescent_ack;
                        reg_rdata[4] = barrier_start_allowed;
                        reg_rdata[5] = engine_req_ready;
                        reg_rdata[6] = selected_slot;
                        reg_rdata[9:8] = busy;
                        reg_rdata[11:10] = done_valid;
                        reg_rdata[13:12] = valid_ext;
                        reg_rdata[14] = commissioning_enable;
                    end
                    4'd4: reg_rdata = {8'd0, fatal_code};
                    4'd5: reg_rdata = {5'd0, result[selected_slot], 6'd0,
                                                   done_valid[selected_slot], busy[selected_slot]};
                    4'd6: reg_rdata = accepted[selected_slot];
                    4'd7: reg_rdata = completed[selected_slot];
                    4'd8: reg_rdata = {12'd0, (queue_count != 0 && head_slot), engine_active, queue_count};
                    default: reg_rdata = 16'd0;
                endcase
            end
            default: reg_rdata = 16'd0;
        endcase
    end

    integer i;
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            selected_slot <= 1'b0;
            read_page <= 4'd0;
            armed <= 1'b0;
            fatal <= 1'b0;
            fatal_code <= 8'd0;
            busy <= 2'd0;
            done_valid <= 2'd0;
            valid_low <= 2'd0;
            valid_ext <= 2'd0;
            valid_data_low <= 2'd0;
            valid_data_high <= 2'd0;
            queue_rd <= 1'b0;
            queue_wr <= 1'b0;
            queue_count <= 2'd0;
            queue_slot[0] <= 1'b0;
            queue_slot[1] <= 1'b0;
            engine_active <= 1'b0;
            active_slot <= 1'b0;
            active_sequence <= 16'd0;
            for (i = 0; i < 2; i = i + 1) begin
                slot_address[i] <= 32'd0;
                slot_wdata[i] <= 32'd0;
                slot_rdata[i] <= 32'd0;
                slot_commit_word[i] <= 16'd0;
                accepted[i] <= 16'd0;
                completed[i] <= 16'd0;
                result[i] <= 3'd0;
            end
        end else begin
            // Sticky first-failure diagnostics; faults stop admission, never
            // cut short the active cycle or silently flush queued requests.
            if (!fatal) begin
                if (runtime_error != 0) begin
                    fatal <= 1'b1;
                    fatal_code <= runtime_error;
                end else if (write_error != 0) begin
                    fatal <= 1'b1;
                    fatal_code <= write_error;
                end
            end

            if (do_write) begin
                case (reg_addr)
                    3'd0: begin
                        slot_wdata[selected_slot][15:0] <= reg_wdata;
                        valid_data_low[selected_slot] <= 1'b1;
                    end
                    3'd1: begin
                        slot_wdata[selected_slot][31:16] <= reg_wdata;
                        valid_data_high[selected_slot] <= 1'b1;
                    end
                    3'd2: begin
                        slot_address[selected_slot][15:0] <= reg_wdata;
                        valid_low[selected_slot] <= 1'b1;
                    end
                    3'd3: begin
                        slot_address[selected_slot][23:16] <= reg_wdata[7:0];
                        slot_commit_word[selected_slot] <= reg_wdata;
                        // Read requests have no write payload in draft 1.
                        if (requested_read) slot_wdata[selected_slot] <= 32'd0;
                        accepted[selected_slot] <= accepted[selected_slot] + 16'd1;
                        busy[selected_slot] <= 1'b1;
                        done_valid[selected_slot] <= 1'b0;
                        result[selected_slot] <= 3'd0;
                        valid_low[selected_slot] <= 1'b0;
                        valid_ext[selected_slot] <= 1'b0;
                        valid_data_low[selected_slot] <= 1'b0;
                        valid_data_high[selected_slot] <= 1'b0;
                        queue_slot[queue_wr] <= selected_slot;
                        queue_wr <= !queue_wr;
                    end
                    3'd5: selected_slot <= reg_wdata[0];
                    3'd6: begin
                        slot_address[selected_slot][31:24] <= reg_wdata[7:0];
                        valid_ext[selected_slot] <= 1'b1;
                    end
                    3'd7: begin
                        if (reg_wdata <= 16'd8) read_page <= reg_wdata[3:0];
                        else if (reg_wdata == CMD_ARM) armed <= 1'b1;
                        else if (reg_wdata == CMD_DISARM) armed <= 1'b0;
                        else if (reg_wdata == CMD_ACK_RESULT) begin
                            done_valid[selected_slot] <= 1'b0;
                            result[selected_slot] <= 3'd0;
                        end
                    end
                    default: begin end
                endcase
            end

            case ({push_queue, pop_queue})
                2'b10: queue_count <= queue_count + 2'd1;
                2'b01: queue_count <= queue_count - 2'd1;
                default: begin end
            endcase
            if (pop_queue) begin
                queue_rd <= !queue_rd;
                engine_active <= 1'b1;
                active_slot <= head_slot;
                active_sequence <= accepted[head_slot];
            end
            if (engine_done && engine_active) begin
                engine_active <= 1'b0;
                busy[active_slot] <= 1'b0;
                done_valid[active_slot] <= 1'b1;
                completed[active_slot] <= active_sequence;
                slot_rdata[active_slot] <= engine_rdata;
                if (engine_result >= 3'd1 && engine_result <= 3'd4)
                    result[active_slot] <= engine_result;
                else result[active_slot] <= 3'd4;
            end
        end
    end
endmodule
`default_nettype wire
