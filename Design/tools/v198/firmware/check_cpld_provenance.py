"""Exercise the ISE provenance checker with temporary synthetic output bytes, never for programming."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from build_vendor import CPLD, ISE_PART, ROOT, cpld_inputs, cpld_evidence, require_outputs, verify_cpld_result
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--design',type=Path,default=ROOT)
ap.add_argument('--pcb',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args()
design=args.design;manifest=design/'evidence/v198/firmware/PIN_MANIFEST.json'
pcb_sha,inputs=cpld_inputs(design/'rtl',manifest)
if pcb_sha!=hashlib.sha256(args.pcb.read_bytes()).hexdigest():raise ValueError('Stale input manifest')
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);snapshot=root/'run';snapshot.mkdir()
    for relative in inputs:
        if not relative.startswith('rtl/'):continue
        target=snapshot/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(design/relative,target)
    shutil.copyfile(manifest,snapshot/'PIN_MANIFEST.json')
    project=snapshot/'rtl/board_v198'
    outputs=[project/(CPLD+ext) for ext in ('.vm6','.tim','.jed')]
    for p in outputs:p.write_bytes(b'temporary non-programmable verifier fixture '+p.suffix.encode())
    stages=[snapshot/'xst.syr',project/(CPLD+'.ngc'),project/(CPLD+'.ngd')]
    stages += [snapshot/(name+'.log') for name in ('xst','ngdbuild','cpldfit','taengine','hprep6')]
    for p in stages:p.write_bytes(b'synthetic provenance verifier fixture')
    receipt=snapshot/'implementation.json'
    receipt.write_text(json.dumps(dict(target='cpld',part=ISE_PART,pcb_sha256=pcb_sha,
        cpld_input_sha256=inputs,implementation_outputs_sha256=require_outputs(outputs),ise_evidence_sha256=cpld_evidence(snapshot))))
    verify_cpld_result(design,snapshot,args.pcb)
    tests=[]
    for p in [*outputs,*stages,receipt,project/(CPLD+'.ucf'),project/(CPLD+'.prj'),project/(CPLD+'.xst'),
              project/(CPLD+'_top.v'),snapshot/'PIN_MANIFEST.json']:
        old=p.read_bytes()
        p.write_bytes(old+(b'\n ' if p!=receipt else b'bad'))
        try:verify_cpld_result(design,snapshot,args.pcb)
        except (ValueError,RuntimeError):tests.append(p.name)
        else:raise AssertionError('Accepted modified input/output '+str(p))
        p.write_bytes(old)
    for field in ('pcb_sha256','part','target','cpld_input_sha256','ise_evidence_sha256'):
        saved=receipt.read_text();content=json.loads(saved);del content[field];receipt.write_text(json.dumps(content))
        try:verify_cpld_result(design,snapshot,args.pcb)
        except ValueError:tests.append('omitted '+field)
        else:raise AssertionError('Accepted missing '+field)
        receipt.write_text(saved)
    other=root/'other.pcb';other.write_bytes(b'different PCB')
    try:verify_cpld_result(design,snapshot,other)
    except ValueError:tests.append('different native board')
    else:raise AssertionError('Accepted different native board')
args.output.write_text(json.dumps(dict(actual_source_pcb=pcb_sha,input_file_count=len(inputs),rejected=tests,
    synthetic_positive_case_passed=True,vendor_implementation_run=False,programming_image_created=False),indent=2)+'\n')
print(len(tests),'negative tests passed')
