/* SPDX-License-Identifier: MIT. Force edge cases not controllable on physical hardware. */
#include "p4000_transport.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define CHECK(x) assert(x)
#include "register_test_backend.h"

enum phase { AFTER_COMMIT, IN_ACCEPT_READ, AFTER_SECOND_GLOBAL, AFTER_ACCEPT, OTHER_SLOT,
             WRONG_SEQUENCE, RESET_IN_RETIREMENT, OTHER_FATAL, BEFORE_SUBMIT };
enum command { ORDINARY,TAS_COMMAND,IACK_COMMAND };
struct fixture {
    struct mock hw;
    enum phase phase;
    unsigned global_reads, retirement_checks;
    bool fired;
};

static void finish_bus(struct fixture *f)
{
    tick(&f->hw);
    assert(f->hw.fatal && f->hw.slots[f->hw.selected].done);
    f->fired=true;
}
static int write_reg(void *opaque,uint8_t reg,uint16_t value)
{
    struct fixture *f=opaque;
    int error=mock_write(&f->hw,reg,value);
    if(error || reg!=P4000_REG_COMMIT) return error;
    if(f->phase==AFTER_COMMIT || f->phase==WRONG_SEQUENCE || f->phase==RESET_IN_RETIREMENT) {
        finish_bus(f);
        if(f->phase==WRONG_SEQUENCE) f->hw.slots[f->hw.selected].completed+=3;
    }
    if(f->phase==OTHER_SLOT || f->phase==OTHER_FATAL) {
        if(f->phase==OTHER_SLOT) {
            struct mock_slot *other=&f->hw.slots[1-f->hw.selected];
            other->done=true;
            other->result=P4000_RESULT_BERR;
            ++other->accepted;
            other->completed=other->accepted;
        }
        f->hw.fatal=true;
        f->hw.fatal_code=f->phase==OTHER_SLOT?P4000_FATAL_ENGINE:12;
        f->fired=true;
    }
    return 0;
}
static int read_reg(void *opaque,uint8_t reg,uint16_t *value)
{
    struct fixture *f=opaque;
    if(f->hw.commits && reg==P4000_REG_META) {
        if(f->hw.page==P4000_PAGE_GLOBAL) ++f->global_reads;
        if(f->phase==IN_ACCEPT_READ && !f->fired && f->hw.page==P4000_PAGE_ACCEPTED)
            finish_bus(f);
        if(f->phase==RESET_IN_RETIREMENT && f->hw.page==P4000_PAGE_SLOT &&
           ++f->retirement_checks==2) reset_hardware(&f->hw);
    }
    int rc=mock_read(&f->hw,reg,value);
    if(f->phase==AFTER_SECOND_GLOBAL && !f->fired && reg==P4000_REG_META &&
       f->hw.page==P4000_PAGE_GLOBAL && f->global_reads==2) finish_bus(f);
    return rc;
}
static void advance(void *opaque) { tick(&((struct fixture *)opaque)->hw); }

static void run(enum phase phase, enum command cmd, unsigned slot, unsigned seq)
{
    struct fixture f={0};
    struct p4000_transport c;
    setup(&f.hw,&c,false);
    f.phase=phase;
    f.hw.caps|=P4000_REQUIRED_V200;
    c.backend=(struct p4000_backend){&f,write_reg,read_reg,advance};
    assert(p4000_probe_and_arm(&c)==P4000_OK);
    f.hw.slots[slot].accepted=f.hw.slots[slot].completed=seq;
    f.hw.complete_delay=1;
    f.hw.fail_completion_at=1;
    f.hw.failure_result=cmd==IACK_COMMAND?P4000_RESULT_ENGINE:P4000_RESULT_BERR;
    if(phase==BEFORE_SUBMIT) { f.hw.fatal=true; f.hw.fatal_code=P4000_FATAL_ENGINE; }
    struct p4000_completion terminal={0};
    uint8_t untouched=0x67;
    int rc;
    if(cmd==ORDINARY) rc=p4000_transfer(&c,slot,0xf00000,0,P4000_SIZE_LONG,true,false,5,12,&terminal);
    else if(cmd==TAS_COMMAND) rc=p4000_tas(&c,0xf00000,5,12,&untouched);
    else rc=p4000_iack(&c,3,12,&untouched);
    assert(!terminal.data_valid && untouched==0x67 && !f.hw.acknowledgments && c.halted);
    if(phase==BEFORE_SUBMIT) {
        assert(rc==P4000_ERR_FATAL && !f.hw.commits && !c.pending[slot].present);
        return;
    }
    assert(f.hw.commits==1 && c.pending[slot].present);
    if(phase==WRONG_SEQUENCE) assert(rc==P4000_ERR_COUNTER && !terminal.valid);
    else if(phase==RESET_IN_RETIREMENT) assert(rc==P4000_ERR_RESET && !terminal.valid);
    else if(phase==OTHER_SLOT || phase==OTHER_FATAL)
        assert(rc==P4000_ERR_FATAL && !terminal.valid && !c.pending[slot].completion_observed);
    else {
        assert(rc==P4000_ERR_TERMINATION && f.hw.exec_count==1 && c.pending[slot].completion_observed);
        const struct p4000_completion *done=&c.pending[slot].completion;
        assert(done->valid && !done->data_valid && done->result==f.hw.failure_result &&
               done->sequence==(uint16_t)(seq+1));
        if(cmd==ORDINARY) assert(terminal.valid && terminal.result==done->result);
    }
}
int main(void)
{
    unsigned count=0;
    for(unsigned slot=0;slot<=1;++slot)
        for(unsigned wrap=0;wrap<=1;++wrap)
            for(enum phase phase=AFTER_COMMIT;phase<=BEFORE_SUBMIT;++phase) {
                run(phase,ORDINARY,slot,wrap?0xffff:17); ++count;
            }
    for(enum phase phase=AFTER_COMMIT;phase<=BEFORE_SUBMIT;++phase) {
        run(phase,TAS_COMMAND,0,97); run(phase,IACK_COMMAND,0,23); count+=2;
    }
    printf("%u\n",count);
    return 0;
}
