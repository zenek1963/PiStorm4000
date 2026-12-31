/* SPDX-License-Identifier: MIT */
#ifndef P4000_IRQ_FRAME_H
#define P4000_IRQ_FRAME_H
#include <stdint.h>
#include "p4000_transport.h"
struct p4000_irq_plan {
    uint32_t stack, vector_address, saved_pc;
    uint16_t saved_sr, new_sr, format_vector;
};
struct p4000_irq_scheduler { unsigned previous_ipl; uint32_t nmi_sequence,nmi_accepted; };
struct p4000_irq_selection { unsigned level; bool physical; uint32_t nmi_sequence; };
bool p4000_irq_nmi_pending(struct p4000_irq_scheduler *state);
/* One observer core, one dispatch core. Only a stable transition into IPL7
 * latches NMI. Held7 is serviced once; a below7 sample rearms the edge. */
void p4000_irq_observe(struct p4000_irq_scheduler *state,unsigned stable_ipl);
struct p4000_irq_selection p4000_irq_select(struct p4000_irq_scheduler *state,
    unsigned physical_ipl,bool arm,bool arm_error,uint16_t sr);
void p4000_irq_accept(struct p4000_irq_scheduler *state,
                      struct p4000_irq_selection selection);
/* Format0 interrupt entry for non-master state. Pure planning, no memory I/O.
 * All three stack writes and the vector fetch require supervisor-data FC5.
 * Master mode needs the separate 68040 format1 path and remains unsupported. */
int p4000_irq_plan(uint16_t sr,uint32_t pc,uint32_t a7,uint32_t isp,uint32_t vbr,
                    unsigned level,uint8_t vector,struct p4000_irq_plan *out);
#endif
