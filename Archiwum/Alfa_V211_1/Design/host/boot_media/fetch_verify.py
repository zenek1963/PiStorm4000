#!/usr/bin/env python3
"""Verify all pinned upstream bytes; --fetch downloads missing/mismatched files."""
from pathlib import Path
import argparse,hashlib,json,urllib.request,os
ROOT=Path(__file__).resolve().parent

def verify(root=ROOT,fetch=False):
    m=json.loads((root/'UPSTREAM_FETCH_MANIFEST.json').read_text()); checked=[]
    for item in m['files']:
        p=root/item['destination']; ok=p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
        if not ok and fetch:
            data=urllib.request.urlopen(item['url'],timeout=90).read()
            assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256'], 'Upstream content mismatch: '+item['url']
            p.parent.mkdir(parents=True,exist_ok=True); temp=p.with_name(p.name+'.download');temp.write_bytes(data);os.replace(temp,p)
        data=p.read_bytes();assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256'],str(p)
        if 'git_blob_sha1' in item:
            assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==item['git_blob_sha1'],str(p)
        checked.append(item['destination'])
    assert (root/'raspberrypi/git_hash').read_text().strip()==m['linux_source_commit']
    return m,checked

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--fetch',action='store_true');args=ap.parse_args();m,checked=verify(fetch=args.fetch)
    print(json.dumps({'result':'PASS','verified_files':len(checked),'firmware_commit':m['firmware_commit'],'linux_source_commit':m['linux_source_commit']},indent=2))
