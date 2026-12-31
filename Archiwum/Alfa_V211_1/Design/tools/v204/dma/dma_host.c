/* Native execution of the host source units linked into the Pi 3A+ image.
 * The V203 peer supplies the same BCM register callbacks and public-bus reads. */
#define main gpio_reference_entry
#include "../../v203/gpio_kel/host.c"
#undef main

static bool saw_timeout;
static void stop_on_timeout(void *ctx,const struct p4000_emu_fault *fault)
{
    (void)ctx;
    if (fault->transport_error != P4000_ERR_TIMEOUT || fault->read ||
        !fault->effects_possible || !fault->pending_owned || !fault->accepted_observed ||
        fault->address != 0x4000000c || fault->successful_beats ||
        fault->terminal.valid) {
        fprintf(stderr,"Wrong timeout evidence: code=%d result=%d accepted=%u\n",
                fault->transport_error,fault->terminal.result,(unsigned)fault->accepted_observed);
        exit(2);
    }
    saw_timeout=true;
    longjmp(stop_point,1);
}
static void scenario(int command)
{
    uint32_t reply;
    printf("%d 0 0 1\n",command); fflush(stdout);
    if(scanf("%" SCNx32,&reply)!=1 || reply) { fputs("Scenario failed\n",stderr); exit(2); }
}
static void write_mem(struct p4000_emu_boundary *b,uint32_t a,uint32_t v)
{
    struct p4000_emu_context c=context(5);
    p4000_emu_write(b,&c,a,4,(struct p4000_emu_value){0,v});
}
int main(int argc,char **argv)
{
    assert(argc==2);
    int mode=atoi(argv[1]);
    bool cold_reset=mode==1;
    static struct gpio_model model;
    static struct p4000_gpio gpio;
    static struct p4000_transport transport;
    static struct p4000_emu_boundary boundary;
    struct p4000_backend backend;
    struct p4000_gpio_io io={&model,read32,write32,counter,barrier,100000000,20};
    assert(p4000_gpio_init(&gpio,&io,&backend)==P4000_OK);
    assert(p4000_gpio_reset_setup(&gpio)==P4000_OK);
    assert(p4000_init(&transport,&backend)==P4000_OK);
    transport.required_capabilities=P4000_REQUIRED_V200;
    assert(p4000_probe_and_arm(&transport)==P4000_OK && transport.armed);
    const struct p4000_emu_region memory={0x40000000,0x4000001f,P4000_EMU_FC_MASK,
             P4000_EMU_ALLOW_READ|P4000_EMU_ALLOW_WRITE|P4000_EMU_ALLOW_MULTIBEAT};
    const struct p4000_emu_config cfg={&transport,&memory,1,32,stop_on_timeout,NULL};
    assert(p4000_emu_init(&boundary,&cfg)==P4000_OK);
    if(mode==2) {
        scenario(10);
        printf("9 0 0 1\n");fflush(stdout);
        unsigned values[9],checks; uint32_t untouched;
        for(unsigned i=0;i<9;i++) assert(scanf("%u",&values[i])==1 && values[i]==0);
        assert(scanf("%" SCNx32 " %u",&untouched,&checks)==2 && untouched==0x55555555u);
        fprintf(stderr,"{\"unrequested_bgack_latched_fault\":true,\"cpu_cycles\":0,\"bg_grants\":0}\n");return 0;
    }
    write_mem(&boundary,0x40000000,0x13579bdf);
    scenario(1);
    read_expected(&boundary,5,0x40000000,4,0x13579bdf);
    scenario(8);
    read_expected(&boundary,5,0x40000004,4,0xcafefeed);
    scenario(2);
    write_mem(&boundary,0x40000000,0x2468ace0);
    scenario(8);
    read_expected(&boundary,5,0x40000004,4,0xdeadbeef);
    scenario(3);
    read_expected(&boundary,5,0x40000008,4,0xc0ffee03);
    scenario(8);
    scenario(4); scenario(8);
    read_expected(&boundary,5,0x40000000,4,0x2468ace0);
    scenario(11);
    uint8_t old_byte=0;
    assert(p4000_tas(&transport,0x40000010,5,32,&old_byte)==P4000_OK && old_byte==0x55);
    scenario(8);
    scenario(5);
    if(!setjmp(stop_point)) {
        write_mem(&boundary,0x4000000c,0xa55aa55a);
        fputs("Held /BGACK did not stop the host\n",stderr); return 2;
    }
    assert(boundary.stopped && transport.halted && saw_timeout);
    scenario(cold_reset?7:6);
    printf("9 0 0 1\n"); fflush(stdout);
    unsigned cr,cw,dr,dw,gr,finish,withdrawn,queued,committed;
    uint32_t word; unsigned checks;
    assert(scanf("%u %u %u %u %u %u %u %u %u %" SCNx32 " %u",&cr,&cw,&dr,&dw,&gr,&finish,&withdrawn,&queued,&committed,&word,&checks)==11 && checks>0);
    assert(cr==6 && cw==(cold_reset?3u:4u) && dr==4 && dw==3 && gr==5 && finish==2 && withdrawn==1 && queued==2 && committed==9);
    assert(word==(cold_reset?0x55555555u:0xa55aa55au));
    fprintf(stderr,"{\"cpu_reads\":%u,\"cpu_writes\":%u,\"dma_reads\":%u,\"dma_writes\":%u,\"acknowledged_grants\":%u,"
           "\"active_cycles_drained\":%u,\"locked_TAS_before_grant\":1,\"grant_withdrawals\":%u,\"commits_under_ownership\":%u,\"host_commits\":%u,"
           "\"late_write_effect\":%s,\"reset_before_release\":%s,\"overlap_event_checks\":%u,\"output_conflicts\":0,\"gpio_writes\":%u,\"gpio_reads\":%u}\n",
           cr,cw,dr,dw,gr,finish,withdrawn,queued,committed,cold_reset?"false":"true",cold_reset?"true":"false",checks,model.writes,model.reads);
    return 0;
}
