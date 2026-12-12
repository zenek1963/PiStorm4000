/* Independent oracle uses the pinned upstream emitter and A64 instruction
 * encoder, not the production decoder's opcode constants. */
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include "A64.h"
#include "p4000_tas_trap.h"
#include "upstream_tas_emit.inc"
void kprintf(const char *fmt,...) { (void)fmt; abort(); }
static unsigned long checks,plans;
#define CHECK(x) do { ++checks; if(!(x)) { fprintf(stderr,"TAS_HOST_FAIL line=%d: %s\n",__LINE__,#x); return 1; } } while(0)
int main(void) {
 const uint64_t start=UINT64_C(0xfffffff000000000),end=UINT64_C(0xfffffff004000000);
 uint32_t w[5],base[5];uint64_t r[32],saved[32];struct p4000_tas_trap p;
 for(unsigned ec=0;ec<64;ec++)for(unsigned dfsc=0;dfsc<64;dfsc++) {
   uint64_t esr=((uint64_t)ec<<26)|(1u<<25)|dfsc;
   CHECK(p4000_tas_syndrome(esr)==(ec==0x25 && dfsc>=5 && dfsc<=7));
 }
 for(unsigned flag=6;flag<=10;flag++)CHECK(!p4000_tas_syndrome(UINT64_C(0x96000005)|(1u<<flag)));
 CHECK(!p4000_tas_syndrome(UINT64_C(0x94000005))); // 16-bit IL cannot be this A64 instruction
 for(unsigned mode=0;mode<32;mode++) CHECK(!!p4000_guest_jit_fault(start,0xf00003c0u|mode)==(mode==5));
 CHECK(!p4000_guest_jit_fault(start-4,5));CHECK(p4000_guest_jit_fault(start,5));
 CHECK(p4000_guest_jit_fault(end-4,5));CHECK(!p4000_guest_jit_fault(end,5));
 for(unsigned i=1;i<4;i++) CHECK(!p4000_guest_jit_fault(start+i,5));
 for(unsigned a=0;a<31;a++) for(unsigned old=0;old<31;old++)
 for(unsigned n=0;n<31;n++) for(unsigned status=0;status<31;status++) {
   if(a==old||a==n||a==status||old==n||old==status||n==status)continue;
   for(unsigned i=0;i<32;i++)r[i]=UINT64_C(0x88889999aaaa0000)+i;
   r[a]=0x12345679;emit(w,a,old,n,status);
   CHECK(p4000_tas_decode(w,r,r[a],start,5,false,P4000_JIT_TAS,&p)==0);
   CHECK(p.address_reg==a&&p.old_reg==old&&p.new_reg==n&&p.status_reg==status);plans++;
 }
 emit(base,13,2,3,4);for(unsigned i=0;i<32;i++)r[i]=0x12340000+i;r[13]=0xffffffffu;
 CHECK(p4000_tas_decode(base,r,r[13],end-20,5,false,P4000_JIT_TAS,&p)==0);
 for(unsigned old=0;old<256;old++) {
   memcpy(saved,r,sizeof r);p4000_tas_complete(&p,(uint8_t)old,r);
   CHECK(r[2]==old&&r[3]==(old|0x80u)&&r[4]==0);
   for(unsigned i=0;i<32;i++)if(i!=2&&i!=3&&i!=4)CHECK(r[i]==saved[i]);
 }
 for(unsigned word=0;word<5;word++)for(unsigned bit=0;bit<32;bit++) {
   memcpy(w,base,sizeof w);w[word]^=1u<<bit;
   CHECK(p4000_tas_decode(w,r,r[13],start,5,false,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);
 }
 for(unsigned i=1;i<=4;i++)CHECK(p4000_tas_decode(base,r,r[13],end-20+4*i,5,false,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);
 for(unsigned k=0;k<4;k++)CHECK(p4000_tas_decode(base,r,r[13],start,5,false,k,&p)==P4000_ERR_UNSUPPORTED);
 CHECK(p4000_tas_decode(base,r,r[13],start,5,true,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);
 CHECK(p4000_tas_decode(base,r,r[13]-1,start,5,false,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);
 r[13]=UINT64_C(0x100000000);CHECK(p4000_tas_decode(base,r,r[13],start,5,false,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);
 // Native STXR fault cannot become a second hardware TAS.
 memcpy(w,base,sizeof w);w[0]=base[2];r[13]=0x12345678;
 CHECK(p4000_tas_decode(w,r,r[13],start+8,5,true,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);
 // Forbidden aliases/SP/ZR, even when the five words agree with each other.
 unsigned regs[4]={13,2,3,4};
 for(unsigned x=0;x<4;x++)for(unsigned y=0;y<4;y++)if(x!=y) {
   unsigned t[4];memcpy(t,regs,sizeof t);t[x]=t[y];emit(w,t[0],t[1],t[2],t[3]);
   CHECK(p4000_tas_decode(w,r,r[t[0]],start,5,false,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);
 }
 for(unsigned x=0;x<4;x++){unsigned t[4];memcpy(t,regs,sizeof t);t[x]=31;emit(w,t[0],t[1],t[2],t[3]);CHECK(p4000_tas_decode(w,r,r[t[0]],start,5,false,P4000_JIT_TAS,&p)==P4000_ERR_UNSUPPORTED);}
 printf("TAS_HOST_ACCEPT_PASS|plans=%lu|checks=%lu\n",plans,checks);return 0;
}
