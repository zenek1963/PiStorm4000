#!/usr/bin/env python3
"""Preserve a negative PG-pin preflight without altering live CAD or RTL."""
from pathlib import Path
from xml.etree import ElementTree as ET
from datetime import datetime,timezone
import argparse,hashlib,json,shutil
from derive_mapping import derive_power_route

HERE=Path(__file__).resolve().parent
STAGE=HERE.parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--netlist',type=Path,required=True)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    now=datetime.now(timezone.utc)
    out=args.out or STAGE/'reports/fpga_da_adapter'/('preflight_'+now.strftime('%Y%m%dT%H%M%S.%fZ'))
    assert not out.exists() or not any(out.iterdir()),'Use a new or empty output directory'
    out.mkdir(parents=True,exist_ok=True)
    original=args.netlist.resolve();frozen=out/'NETLIST_INPUT.xml'
    shutil.copyfile(original,frozen)
    for source in [Path(__file__),HERE/'derive_mapping.py']:
        shutil.copyfile(source,out/source.name)
    positive=derive_power_route(frozen)
    assert positive['source_topology']=='V149_power_ECO_TPS3703_dual_supervisor','This negative fixture targets the V149 TPS3703 PG/MR distinction'
    tree=ET.parse(frozen)
    nodes={int(node.attrib['pin']):node for net in tree.getroot().findall('./nets/net')
           for node in net.findall('node') if node.attrib['ref']=='U25'}
    assert 4 in nodes and 6 in nodes
    # Swap both assignments, preserving one unique occurrence of each pad.
    # This models a real wrong-pin ECO, not an invalid duplicated pad number.
    nodes[4].set('pin','6');nodes[6].set('pin','4')
    wrong=out/'NEGATIVE_U25_PG_MR_SWAPPED.xml';tree.write(wrong,encoding='UTF-8',xml_declaration=True)
    rejected=False;message=''
    try:derive_power_route(wrong)
    except AssertionError as error:rejected=True;message=str(error)
    expected='V149 U25.6 MR must not be mistaken for legacy PG'
    result={'status':'PASS_EXPECTED_NEGATIVE_PREFLIGHT' if rejected and message==expected else 'FAIL',
            'measured_utc':datetime.now(timezone.utc).isoformat(),'positive_preflight':positive,
            'negative_mutation':'Swap U25.4 PG and U25.6 MR only in private XML copy',
            'negative_rejected':rejected,'rejection_reason':message,'expected_rejection_reason':expected,
            'input':str(original),'input_sha256':sha(frozen),'input_unchanged':sha(original)==sha(frozen),
            'negative_xml_sha256':sha(wrong),'test_sha256':sha(out/Path(__file__).name),
            'mapping_script_sha256':sha(out/'derive_mapping.py'),
            'scope':'Static native XML preflight only; no new HDL/C simulation or final CAD measurement.'}
    (out/'PREFLIGHT_NEGATIVE_PG_RESULTS.json').write_text(json.dumps(result,indent=2)+'\n')
    (out/'observed.log').write_text('Positive actual topology accepted.\nNegative wrong-pin topology: '+message+'\n')
    print(json.dumps({key:result[key] for key in ['status','negative_rejected','rejection_reason','input_unchanged']},indent=2))
    print(out)
    assert result['status']=='PASS_EXPECTED_NEGATIVE_PREFLIGHT' and result['input_unchanged']

if __name__=='__main__':main()
