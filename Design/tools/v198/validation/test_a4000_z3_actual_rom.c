#include <stdint.h>
#include <stdio.h>
#include "p4000_a4000_profile.h"
#include "actual_devicetree_rom.h"
int main(void){unsigned failures=0,checks=0;uint64_t hi,lo;
 /* Commodore8.1: ZIII register pair N/N+0x100, while retained actual ROM
  * contains its original ZII pairs N/N+2. Compare full16 logical ROM bytes. */
 for(unsigned reg=0;reg<0x40;reg+=4){
  if(p4000_a4000_config_read(devicetree_bin,sizeof devicetree_bin,0xff000000u+reg,1,&hi,0)||p4000_a4000_config_read(devicetree_bin,sizeof devicetree_bin,0xff000100u+reg,1,&lo,0))return 2;
  unsigned actual=(hi&0xf0)|(lo>>4),expected=(devicetree_bin[reg]&0xf0)|(devicetree_bin[reg+2]>>4);
  checks++;if(actual!=expected){failures++;printf("Z3_REG_FAIL reg=%02x expected=%02x actual=%02x\n",reg,expected,actual);}
 }
 printf("Z3_ACTUAL_ROM_%s checks=%u failures=%u\n",failures?"FAIL":"PASS",checks,failures);return failures?1:0;
}
