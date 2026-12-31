#!/usr/bin/env python3
"""Run with KiCad AppRun python3.11; native read-only source of pad/net mapping."""
import pcbnew,sys,json,hashlib,pathlib
p=pathlib.Path(sys.argv[1]);b=pcbnew.LoadBoard(str(p));out={}
for f in b.GetFootprints():
 if f.GetReference() in ('U1','U20'):
  out[f.GetReference()]={'value':f.GetValue(),'pins':{x.GetNumber():x.GetNetname() for x in f.Pads()}}
r={'pcb':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'components':out}
pathlib.Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n')
