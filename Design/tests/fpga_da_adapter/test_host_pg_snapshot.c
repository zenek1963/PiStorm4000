/* SPDX-License-Identifier: MIT
 * Runs the current-stage host transport against stable register snapshots
 * captured through real simulated GPIO at the V149 PG interruption boundary.
 * Not live C/HDL co-simulation and not a running/booted Emu68 kernel.
 */
#include "p4000_transport.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct snapshot {
    char name[64];
    uint16_t reg[2][7], page[2][9];
    unsigned seen_reg[2], seen_page[2];
};
struct replay { const struct snapshot *view; unsigned slot, page, writes, payload_writes; };
static unsigned assertions;
static void check(int good, const char *why) {
    ++assertions;
    if (!good) { fprintf(stderr,"HOST_PG_FAIL|%s\n",why); exit(1); }
}
static int write_reg(void *opaque,uint8_t reg,uint16_t value) {
    struct replay *r=opaque;
    ++r->writes;
    if(reg==P4000_REG_SLOT && value<2) r->slot=value;
    else if(reg==P4000_REG_META && value<9) r->page=value;
    else { ++r->payload_writes; return -1; }
    return 0;
}
static int read_reg(void *opaque,uint8_t reg,uint16_t *value) {
    struct replay *r=opaque;
    if(reg<7) *value=r->view->reg[r->slot][reg];
    else if(reg==7) *value=r->view->page[r->slot][r->page];
    else return -1;
    return 0;
}
static void old_host(struct p4000_transport *c,struct replay *r,const struct snapshot *before) {
    struct p4000_backend backend={r,write_reg,read_reg,NULL};
    check(p4000_init(c,&backend)==P4000_OK,"host init");
    c->armed=true;
    for(unsigned slot=0;slot<2;++slot) {
        check(before->page[slot][P4000_PAGE_ACCEPTED]==1 &&
              before->page[slot][P4000_PAGE_COMPLETED]==0 &&
              (before->page[slot][P4000_PAGE_SLOT]&P4000_SLOT_BUSY),
              "snapshot must describe an actually accepted pending request");
        c->pending[slot]=(struct p4000_pending){.present=true,.accepted=true,.read=true,
            .size=P4000_SIZE_LONG,.previous_sequence=0,.expected_sequence=1};
    }
}
static const struct snapshot *find(const struct snapshot *s,unsigned n,const char *name) {
    for(unsigned i=0;i<n;++i) if(!strcmp(s[i].name,name)) return &s[i];
    fprintf(stderr,"missing snapshot: %s\n",name);exit(1);
}
int main(int argc,char **argv) {
    check(argc==2,"snapshot CSV argument");
    FILE *f=fopen(argv[1],"r");check(f!=NULL,"open GPIO snapshot CSV");
    struct snapshot snapshots[8]={0};unsigned n=0;
    char line[256],name[64],kind;unsigned slot,index,value;
    while(fgets(line,sizeof line,f)) {
        if(sscanf(line,"%63[^,],%u,%c,%u,%x",name,&slot,&kind,&index,&value)!=5) continue;
        unsigned at=0;while(at<n && strcmp(snapshots[at].name,name))++at;
        if(at==n) {check(n<8,"snapshot bound");strcpy(snapshots[n++].name,name);}
        check(slot<2 && value<=65535,"snapshot field bound");
        if(kind=='R') {check(index<7,"register index");snapshots[at].reg[slot][index]=value;snapshots[at].seen_reg[slot]|=1u<<index;}
        else {check(kind=='P' && index<9,"page index");snapshots[at].page[slot][index]=value;snapshots[at].seen_page[slot]|=1u<<index;}
    }
    fclose(f);
    check(n==5,"five real GPIO snapshots required");
    for(unsigned i=0;i<n;++i)for(unsigned s=0;s<2;++s)
        check(snapshots[i].seen_reg[s]==127 && snapshots[i].seen_page[s]==511,"complete GPIO snapshot");
    const struct snapshot *before=find(snapshots,n,"before_pg");
    const struct snapshot *fault=find(snapshots,n,"after_pg_fault");
    const struct snapshot *recovery=find(snapshots,n,"after_pg_recovery");
    const struct snapshot *reset=find(snapshots,n,"after_common_reset");
    const struct snapshot *late=find(snapshots,n,"after_success_pg");
    struct replay r={.view=fault};struct p4000_transport c;struct p4000_completion out;
    old_host(&c,&r,before);
    check(p4000_wait(&c,0,8,&out)==P4000_ERR_TERMINATION,"active PG abort must return termination error");
    check(c.halted && out.valid && out.result==P4000_RESULT_ENGINE && !out.data_valid && out.data==0,
          "active PG abort must not publish read data");
    check(c.pending[0].present && c.pending[1].present,"PG must not discard outstanding ownership");
    r.view=recovery;unsigned writes=r.writes;
    check(p4000_submit(&c,1,0xabcdef00,0,P4000_SIZE_LONG,true,false,5,8)==P4000_ERR_HALTED,
          "PG recovery must not resume old host context");
    check(r.writes==writes && r.payload_writes==0,"host must not replay a commit after PG return");
    check(p4000_probe_and_arm(&c)==P4000_ERR_STATE,"old context must not silently rearm");
    printf("HOST_SCENARIO_PASS|active_error_nonpublication_and_no_replay\n");
    r=(struct replay){.view=fault};old_host(&c,&r,before);
    check(p4000_wait(&c,1,8,&out)==P4000_ERR_FATAL,"queued descriptor must remain quarantined");
    check(c.halted && c.pending[1].present && !out.valid && !out.data_valid && !r.payload_writes,
          "queued descriptor must not produce fabricated completion");
    printf("HOST_SCENARIO_PASS|queued_descriptor_fatal_without_fake_completion\n");
    r=(struct replay){.view=recovery};old_host(&c,&r,before);
    check(p4000_wait(&c,0,8,&out)==P4000_ERR_TERMINATION && !out.data_valid && c.halted,
          "recovered PG retains the terminal error");
    printf("HOST_SCENARIO_PASS|PG_return_keeps_error_epoch\n");
    r=(struct replay){.view=reset};old_host(&c,&r,before);
    check(p4000_wait(&c,0,8,&out)==P4000_ERR_RESET && c.halted && !c.armed && !out.data_valid,
          "common reset invalidates old host epoch");
    printf("HOST_SCENARIO_PASS|common_reset_rejected_by_old_host_context\n");
    r=(struct replay){.view=late};old_host(&c,&r,before);c.pending[1].present=false;
    check(late->reg[0][0] || late->reg[0][1],"late PG snapshot must actually contain completed read data");
    check(p4000_wait(&c,0,8,&out)==P4000_ERR_FATAL && c.halted && out.valid &&
          out.result==P4000_RESULT_OK && !out.data_valid && out.data==0,
          "PG after OK retirement must still suppress host data publication");
    printf("HOST_SCENARIO_PASS|fatal_after_OK_retirement_suppresses_read_publication\n");
    printf("HOST_PG_PASS|scenarios=5|assertions=%u\n",assertions);
    return 0;
}
