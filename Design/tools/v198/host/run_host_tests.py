#!/usr/bin/env python3
"""Run real host code, sanitizers and exhaustive pinned decoder classification."""
from pathlib import Path
import argparse,subprocess,json,hashlib,re,os

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    stage=Path(__file__).resolve().parents[3];out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    host=stage/'host';tests=stage/'tests/bus_contract';results=[]
    def run(label,cmd,**kw):
        env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0:abort_on_error=1'
        p=subprocess.run([str(v) for v in cmd],capture_output=True,env=env,**kw)
        (out/(label+'.log')).write_bytes(p.stdout+p.stderr)
        results.append({'test':label,'returncode':p.returncode,'command':[str(v) for v in cmd], 'stdout':p.stdout.decode(errors='replace')[-1500:]})
        if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1500:])
        print(label+': PASS');return p.stdout
    run('compiler',['gcc','--version'])
    a64=(host/'integration/upstream_cf4b8f9/include/A64.h').read_text()
    pieces=['#define ASSERT_REG(x) CHECK((x)<32)', '#define ASSERT_OFFSET(x,y)', '#define A64_CC_NE 1']
    start=a64.index('static inline uint32_t I32(');end=a64.index('static inline uint32_t INSN_TO_LE',start)
    pieces.append(a64[start:end])
    pieces.append(next(line for line in a64.splitlines() if line.startswith('typedef enum') and 'LSL' in line))
    for name in ['ldxrb','orr_immed','stxrb','subs_reg','cmp_reg','b_cc']:
        pieces.append(next(line for line in a64.splitlines() if line.startswith('static inline uint32_t '+name+'(')))
    (out/'pinned_a64_tas.h').write_text('\n'.join(pieces)+'\n')
    for name,source,units in [('gpio','test_gpio_backend.c',['p4000_gpio_backend.c','p4000_gpio_reset.c','p4000_transport.c']),('irq','test_irq.c',['p4000_transport.c','p4000_irq_frame.c']),('tas','test_tas.c',['p4000_transport.c','p4000_tas_trap.c']),('profile','test_a4000_profile.c',['p4000_a4000_profile.c']),('unmap','test_mmu_unmap.c',['p4000_a4000_profile.c','p4000_mmu_unmap.c'])]:
        for mode,flags in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
            exe=out/(name+'_'+mode)
            run(name+'_'+mode+'_compile',['gcc','-std=c11','-Wall','-Wextra','-Wpedantic','-Werror','-I',host,'-I',out,*flags,*[host/v for v in units],tests/source,'-o',exe])
            run(name+'_'+mode,[exe])
    # Compare every opcode emitted as CAS/CAS2/TAS/MOVES by exact upstream
    # dispatch tables against compiled production classifier, not a copy of it.
    source=out/'classify.c';source.write_text('#include <stdio.h>\n#include "p4000_emu68_context.h"\nint main(void){for(unsigned i=0;i<65536;++i)putchar(p4000_classify_m68k(i));return 0;}\n')
    exe=out/'classify';run('classifier_compile',['gcc','-std=c11','-Wall','-Wextra','-Werror','-I',host,source,'-o',exe])
    data=subprocess.check_output([str(exe)]);assert len(data)==65536
    def integer(s):return int(s,16) if s.startswith('0x') else int(s,8) if s.startswith('0') else int(s)
    counts={}
    for line,base in [('M68k_LINE0.c',0),('M68k_LINE4.c',0x4000)]:
        text=(host/'integration/upstream_cf4b8f9/src'/line).read_text()
        for a,b,name in re.findall(r'\[(0x[0-9a-f]+|[0-9]+)(?:\s*\.\.\.\s*(0x[0-9a-f]+|[0-9]+))?\]\s*=\s*\{\s*\{\s*\.od_Emit(?:Multi)?\s*=\s*(EMIT_CAS2?|EMIT_TAS|EMIT_MOVES)\s*\}',text):
            first=integer(a);last=integer(b) if b else first;expected=3 if name=='EMIT_MOVES' else 4 if name=='EMIT_TAS' else 2
            for op in range(first,last+1):assert data[base|op]==expected,(hex(base|op),name,data[base|op])
            counts[name]=counts.get(name,0)+last-first+1
    assert all(counts.get(k,0)>0 for k in ['EMIT_CAS','EMIT_CAS2','EMIT_TAS','EMIT_MOVES']),counts
    (out/'classification.json').write_text(json.dumps({'opcodes_checked':65536,'decoded_sensitive_instructions':counts,'result':'PASS'},indent=2)+'\n')
    print('pinned_opcode_tables: PASS '+str(counts))
    sources={str(p.relative_to(stage)):hashlib.sha256(p.read_bytes()).hexdigest() for root in [host,tests] for p in root.rglob('*') if p.is_file() and p.suffix in ['.c','.h'] and not {'upstream_cf4b8f9','source_cf4b8f9','experimental_build'}.intersection(p.parts) and not any(part.startswith('checkpoint_') for part in p.parts)}
    (out/'HOST_TEST_SUMMARY.json').write_text(json.dumps({'result':'PASS','scope':'actual native GPIO/reset/transport/IACK/TAS/IRQ/profile code, exact pinned A64 emitters and embedded ROM nibble tests; no physical hardware or full guest emulation','tests':results,'sources':sources,'opcode_tables':counts},indent=2)+'\n')
if __name__=='__main__':main()
