/* Independent production scheduler regression: new NMI between selection and
 * acknowledgement must survive. No replication of the scheduler algorithm. */
#include <stdio.h>
#include "p4000_irq_frame.h"
static int checks;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"IRQ_EDGE_FAIL line=%d: %s\n",__LINE__,#x); return 1; } } while(0)
int main(void) {
 struct p4000_irq_scheduler s={0};
 p4000_irq_observe(&s,7);
 struct p4000_irq_selection first=p4000_irq_select(&s,7,false,false,0x2700);
 CHECK(first.physical && first.level==7);
 p4000_irq_observe(&s,0);
 p4000_irq_observe(&s,7); /* A new edge arrives while the first IACK executes. */
 p4000_irq_accept(&s,first);
 struct p4000_irq_selection second=p4000_irq_select(&s,7,false,false,0x2700);
 CHECK(second.physical && second.level==7);
 p4000_irq_accept(&s,second);
 for(int i=0;i<100;++i) {
  p4000_irq_observe(&s,7);
  CHECK(p4000_irq_select(&s,7,false,false,0x2700).level==0);
 }
 p4000_irq_observe(&s,0);p4000_irq_observe(&s,7);
 struct p4000_irq_selection third=p4000_irq_select(&s,7,false,false,0x2700);
 CHECK(third.physical && third.level==7);
 CHECK(p4000_irq_select(&s,0,true,false,0x2700).level==7); /* pending edge survives physical drop */
 p4000_irq_accept(&s,third);
 CHECK(p4000_irq_select(&s,0,true,false,0x2700).level==0); /* synthetic6 masked */
 struct p4000_irq_selection synthetic=p4000_irq_select(&s,0,true,false,0x2500);
 CHECK(synthetic.level==6 && !synthetic.physical);
 printf("IRQ_EDGE_PASS checks=%d\n",checks);return 0;
}
