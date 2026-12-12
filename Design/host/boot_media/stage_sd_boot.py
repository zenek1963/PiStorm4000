#!/usr/bin/env python3
"""Stage a SHA-verified Pi3A+ FAT boot-file directory; never write or format an SD device."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import argparse,json,hashlib,shutil
from fetch_verify import ROOT
from audit_boot_bundle import audit
from cold_bundle import read_implementation, encode
MASTER=ROOT.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=MASTER/'production/SD_BOOT_REVIEW')
    ap.add_argument('--implementation',type=Path,help='Fresh Efinity run directory with passive raw BIN and source receipt')
    ap.add_argument('--rom',type=Path,help='Optional private Kickstart ROM')
    a=ap.parse_args();out=a.output.resolve()
    if a.rom and not a.implementation:ap.error('--rom requires --implementation')
    payload=encode(read_implementation(a.implementation,MASTER),a.rom.read_bytes() if a.rom else b'') if a.implementation else None
    audit_result=audit();up=json.loads((ROOT/'UPSTREAM_FETCH_MANIFEST.json').read_text());build=MASTER/'host/integration/experimental_build';bm=json.loads((build/'BUILD_MANIFEST.json').read_text());kernel=build/'Emu68.img'
    assert bm['result']=='COMPILE_LINK_PASS';assert sha(kernel)==bm['artifacts']['Emu68.img']['sha256']
    mappings={name:ROOT/'raspberrypi'/name for name in up['boot_files']}
    mappings.update({'Emu68.img':kernel,'config.txt':MASTER/'host/integration/startup_example/config.txt','cmdline.txt':MASTER/'host/integration/startup_example/cmdline.txt','LICENCE.broadcom':ROOT/'raspberrypi/LICENCE.broadcom','COPYING.linux':ROOT/'raspberrypi/COPYING.linux','LICENSES/Emu68_LICENSE':MASTER/'host/integration/upstream_cf4b8f9/LICENSE','LICENSES/Pistorm4000_host_MIT.txt':MASTER/'host/LICENSE_MIT.txt'})
    for p in (MASTER/'host/integration/upstream_cf4b8f9/external').rglob('*'):
        if p.is_file() and (p.name.upper().startswith('LICENSE') or p.name.upper().startswith('LICENCE') or p.name.upper().startswith('COPYING')):mappings['LICENSES/Emu68_external/'+str(p.relative_to(MASTER/'host/integration/upstream_cf4b8f9/external'))]=p
    allowed=set(mappings)|{'SD_BOOT_MANIFEST.json','READ_ME_BEFORE_COPYING.txt'}
    if payload is not None: allowed.add('p4000.bin')
    if out.exists():
        unexpected=[str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and str(p.relative_to(out)) not in allowed]
        assert not unexpected,'Output contains unrelated files; use an empty directory: '+str(unexpected)
    out.mkdir(parents=True,exist_ok=True);files=[]
    for name,src in sorted(mappings.items()):
        dst=out/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);assert sha(dst)==sha(src)
        if name=='config.txt' and payload is not None:
            dst.write_text(dst.read_text()+'\ninitramfs p4000.bin followkernel\n')
        files.append(dict(path=name,source=str(src.relative_to(MASTER)),bytes=dst.stat().st_size,sha256=sha(dst)))
    if payload is not None:
        dst=out/'p4000.bin';dst.write_bytes(payload);files.append(dict(path=dst.name,source='matched Efinity passive binary + optional private ROM',bytes=len(payload),sha256=sha(dst)))
    note='''PISTORM4000 V205 — ENGINEERING HOLD / NOT HARDWARE BOOT QUALIFIED
This directory stages FAT boot files; it is not a complete partitioned SD image.
Use only Raspberry Pi 3A+ on the matching Pistorm4000 A4000 Desktop Rev.B hardware.
Copy file contents to the boot partition only after the release commissioning gates.
Do not rename bcm2710-rpi-3-b-plus.dtb: official firmware automatically uses it for Pi3A+.
No Kickstart ROM, Amiga OS, Caffeine image, disk image or custom overlay is supplied.
GPIO0..27 are configured as inputs until the Emu68 backend takes ownership; the
firmware applies this after startup, so earliest power/reset behavior remains untested.
FPGA/CPLD programming, rail measurements, and real Amiga boot/timing tests remain required.
Keep this directory with the complete MASTER: boot_media/dtb_source contains the exact
DTS/include source closure; host/integration contains Emu68 sources and the V205 build inputs.
Required upstream copyright/license notices are included and must be retained.
'''
    note += ('\nCold-boot SPI payload included. Verify native vendor timing and qualify on hardware.\n' if payload is not None else '\nThe vendor T8 image is missing. The kernel holds the FPGA in reset. Build and supply --implementation.\n')
    (out/'READ_ME_BEFORE_COPYING.txt').write_text(note)
    result=dict(result='STAGED_AND_HASH_VERIFIED_NOT_HARDWARE_QUALIFIED',firmware_commit=up['firmware_commit'],linux_dtb_source_commit=up['linux_source_commit'],emu68_upstream_commit=bm['upstream_commit'],emu68_build_manifest_sha256=sha(build/'BUILD_MANIFEST.json'),upstream_fetch_manifest_sha256=sha(ROOT/'UPSTREAM_FETCH_MANIFEST.json'),config_sha256=sha(out/'config.txt'),cold_boot_payload=payload is not None,gpio_input_request='BCM0..27 after firmware initialization; no pull change',hardware_tested=False,files=files)
    (out/'SD_BOOT_MANIFEST.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'output':str(out),'result':result['result'],'files':len(files),'kernel_sha256':sha(kernel)},indent=2))
if __name__=='__main__':main()
