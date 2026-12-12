"""Identify the four guest accesses and the lifetime of exception_context in the shipped AArch64 ELF and IMG."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

def audit(elf, image, prefix):
    def cmd(tool, *args):
        return subprocess.check_output([prefix + tool, *args], text=True)
    listing = cmd('objdump', '-d', '--disassemble=p4000_dispatch_pending', elf)
    symbols = {name:int(addr,16) for addr,name in re.findall(r'^([0-9a-f]+) \w (\S+)$',cmd('nm',elf),re.M)}
    flag = symbols['exception_context']
    entry = symbols['__bootstrap_start']
    raw = image.read_bytes()
    instructions = []
    for line in listing.splitlines():
        m=re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(\S+)\s*(.*)$',line)
        if m:
            pc=int(m[1],16)
            assert raw[pc-entry:pc-entry+4]==int(m[2],16).to_bytes(4,'little'), hex(pc)
            instructions.append((pc,m[3],m[4].split('//')[0].strip()))
    assert instructions[0][0] == symbols['p4000_dispatch_pending']
    calls=[j for j,(_,op,arg) in enumerate(instructions) if op=='bl' and '<p4000_irq_plan>' in arg]
    assert len(calls)==2
    end=calls[-1]
    assert instructions[end+1][1]=='cbnz'
    regs={}
    # The base of the global flag survives external calls in a callee-saved register.
    for _,op,arg in instructions[:end]:
        if op=='adrp':
            m=re.match(r'(x\d+), ([0-9a-f]+)',arg)
            if m:regs[m[1]]=int(m[2],16)
    flag_writes=[];accesses=[];flag_on=False
    for pc,op,arg in instructions[end+2:]:
        if op=='ret':break
        if op in ('ldp','ldr','ldrh'):
            for a in arg.split('[',1)[0].rstrip(', ').split(', '):
                regs.pop(a.replace('w','x'),None)
        if op=='add':
            a,b,n=arg.split(', ');a=a.replace('w','x');b=b.replace('w','x')
            if b in regs:regs[a]=regs[b]+int(n.lstrip('#'),0)
            else:regs.pop(a,None)
        elif op=='mov':
            a,b=arg.split(', ');a=a.replace('w','x')
            if b.startswith('#'):regs[a]=int(b[1:],0)
            elif b.replace('w','x') in regs:regs[a]=regs[b.replace('w','x')]
            else:regs.pop(a,None)
        elif op=='strb':
            m=re.fullmatch(r'(w\d+|wzr), \[(x\d+)(?:, #(\d+))?\]',arg)
            assert m and regs[m[2]]+int(m[3] or 0)==flag,(op,arg)
            val=0 if m[1]=='wzr' else regs[m[1].replace('w','x')]
            assert val in (0,1)
            flag_on=bool(val);flag_writes.append({'pc':hex(pc),'value':val})
        elif op in ('str','strh','ldr','ldrh') and re.fullmatch(r'w\d+, \[x\d+\]',arg):
            accesses.append({'pc':hex(pc),'operation':op,'asm':arg,'exception_context':flag_on})
        else:
            assert op in ('str','strh','ldr','ldrh','ldp','stp'),(op,arg)
    assert [x['operation'] for x in accesses]==['strh','str','strh','ldr'],accesses
    return {'ELF_sha256':hashlib.sha256(elf.read_bytes()).hexdigest(),'IMG_sha256':hashlib.sha256(raw).hexdigest(),
            'dispatcher_instruction_words_matched_in_IMG':len(instructions),'flag_address':hex(flag),
            'stores_to_flag':flag_writes,'stack_SR_PC_format_then_vector':accesses,
            'all_guest_accesses_inside_window':all(a['exception_context'] for a in accesses) and not flag_on}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('elf',type=Path);p.add_argument('img',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--prefix',default='aarch64-linux-gnu-')
    p.add_argument('--expect-unprotected',action='store_true')
    a=p.parse_args();out=audit(a.elf,a.img,a.prefix)
    assert out['all_guest_accesses_inside_window']!=a.expect_unprotected
    a.output.write_text(json.dumps(out,indent=2)+'\n')
