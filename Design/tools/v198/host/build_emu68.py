#!/usr/bin/env python3
"""Reproducible full BE AArch64 build; outputs remain engineering HOLD."""
from pathlib import Path
import argparse,subprocess,os,json,hashlib,shutil

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True);ap.add_argument('--jobs',type=int,default=4);args=ap.parse_args()
    stage=Path(__file__).resolve().parents[3];work=args.work.resolve();work.mkdir(parents=True,exist_ok=True)
    evidence=stage/'evidence/v198/host/full_build';evidence.mkdir(parents=True,exist_ok=True)
    source=work/'source';build=work/'build';host=stage/'host';commands=[]
    env=os.environ.copy();env['SOURCE_DATE_EPOCH']='1794355200'
    def run(label,cmd):
        cmd=[str(v) for v in cmd];p=subprocess.run(cmd,capture_output=True,env=env)
        (evidence/(label+'.log')).write_bytes(p.stdout+p.stderr)
        commands.append({'step':label,'command':cmd,'returncode':p.returncode})
        if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1000:])
        print(label+': PASS');return p.stdout
    run('prepare',['python3',Path(__file__).with_name('prepare_emu68.py'),'--output',source])
    run('compiler',['aarch64-linux-gnu-gcc','--version'])
    run('configure',['cmake','-S',source,'-B',build,'-G','Ninja','-DCMAKE_TOOLCHAIN_FILE='+str(source/'toolchains/aarch64-linux-gnu.cmake'),'-DTARGET=raspi64','-DVARIANT=pistorm4000','-DP4000_HOST_DIR='+str(host),'-DP4000_DOWNLOAD_BOOT_FILES=OFF','-DCMAKE_BUILD_TYPE=Release'])
    run('build',['cmake','--build',build,'-j',str(args.jobs)])
    header=run('elf_header',['aarch64-linux-gnu-readelf','-h',build/'Emu68.elf']).decode()
    assert 'big endian' in header and 'AArch64' in header
    undefined=run('undefined_symbols',['aarch64-linux-gnu-nm','-u',build/'Emu68.elf'])
    assert not undefined.strip(),undefined
    run('size',['aarch64-linux-gnu-size',build/'Emu68.elf'])
    disassembly=run('disassembly',['aarch64-linux-gnu-objdump','-d',build/'Emu68.elf'])
    assert all(('<'+name+'>:').encode() in disassembly for name in ['p4000_dispatch_pending','p4000_iack','p4000_tas','p4000_try_tas_fault','p4000_request_reset','p4000_finish_reset','p4000_flush_jit_after_reset','p4000_fpga_configure','p4000_boot_decode'])
    linkmap=(build/'Emu68.map').read_text()
    assert 'ps32_protocol.c.obj' not in linkmap and '/ps_protocol.c.obj' not in linkmap
    for name in ['p4000_transport.c','p4000_gpio_backend.c','p4000_fpga_boot.c','p4000_gpio_bcm2837.c','p4000_gpio_reset.c','p4000_irq_frame.c','p4000_tas_trap.c','p4000_a4000_profile.c','p4000_mmu_unmap.c','p4000_upstream_protocol.c']:assert name+'.obj' in linkmap,name
    target=host/'integration/experimental_build';target.mkdir(parents=True,exist_ok=True)
    artifacts={}
    for name in ['Emu68.elf','Emu68.img','Emu68.map']:
        dst=target/name;shutil.copy2(build/name,dst)
        artifacts[name]={'bytes':dst.stat().st_size,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest()}
    inputs={str(p.relative_to(stage)):hashlib.sha256(p.read_bytes()).hexdigest() for p in host.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc' and 'experimental_build' not in p.parts and 'upstream_cf4b8f9' not in p.parts and 'source_cf4b8f9' not in p.parts and not any(part.startswith('checkpoint_') for part in p.parts)}
    manifest={'result':'COMPILE_LINK_PASS','release':'ENGINEERING_HOLD_NOT_BOOT_QUALIFIED','source_date_epoch':env['SOURCE_DATE_EPOCH'],'target':'raspi64/pistorm4000 Cortex-A53 big-endian freestanding','boot_firmware_downloaded':False,'hardware_tested':False,'fpga_bitstream_provided_by_this_build':False,'cpld_jed_provided_by_this_build':False,'commands':commands,'artifacts':artifacts,'overlay_inputs':inputs}
    # Exact commit comes from the immutable full-source manifest.
    manifest['build_tools']={str(p.relative_to(stage)):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')}
    manifest['overlay_patch_sha256']=hashlib.sha256((host/'integration/emu68_cf4b8f9_v198.patch').read_bytes()).hexdigest()
    manifest['cold_boot_spi_x1']=True
    manifest['upstream_commit']=json.loads((host/'integration/UPSTREAM_FULL_MANIFEST.json').read_text())['upstream_commit']
    (target/'BUILD_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (evidence/'BUILD_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(artifacts,indent=2))
if __name__=='__main__':main()
