"""Verify the placed carrier socket against the component-side J8 drawing, mirrored at assembly."""
import argparse,csv,hashlib,json
from pathlib import Path
import pcbnew as k
ap=argparse.ArgumentParser();ap.add_argument('board',type=Path);ap.add_argument('output',type=Path);args=ap.parse_args();b=k.LoadBoard(str(args.board.resolve()))
def xy(o):return tuple(v/1e6 for v in o.GetPosition())
pi=['3V3','5V','BCM2','5V','BCM3','GND','BCM4','BCM14','GND','BCM15','BCM17','BCM18','BCM27','GND','BCM22','BCM23','3V3','BCM24','BCM10','GND','BCM9','BCM25','BCM11','BCM8','GND','BCM7','BCM0','BCM1','BCM5','GND','BCM6','BCM12','BCM13','GND','BCM19','BCM16','BCM26','BCM20','GND','BCM21']
f=b.FindFootprintByReference('JGPIO');pads=list(f.Pads());holes=sorted([xy(b.FindFootprintByReference('HPI'+str(i))) for i in range(1,5)])
xs=sorted(set(x for x,y in holes));ys=sorted(set(y for x,y in holes))
assert len(xs)==len(ys)==2 and abs(xs[1]-xs[0]-58)<.001 and abs(ys[1]-ys[0]-49)<.001
assert f.GetLayer()==k.F_Cu and len(pads)==40
rows=[]
for i,function in enumerate(pi,1):
 # RPi 3A+ mechanical drawing. Column 1 is 4.87 mm inboard of the nearer standoff.
 # Looking through the Pi on top of the carrier reverses columns. Header holes and SMT leads have different Y positions.
 x=xs[1]-4.87-2.54*((i-1)//2)
 contact_y=ys[0]+(1.27 if i%2 else -1.27)
 land_y=ys[0]+(2.605 if i%2 else -2.605)
 found=[p for p in pads if abs(xy(p)[0]-x)<.002 and abs(xy(p)[1]-land_y)<.002]
 assert len(found)==1,(i,x,land_y)
 p=found[0];net=p.GetNetname()
 expected='unconnected-(JGPIO-PIN1-Pad1)' if i==1 else ('P32SRC_GPIO'+function[3:] if function.startswith('BCM') else {'3V3':'P32SRC_VCC_3.3','5V':'P32SRC_+5','GND':'P32SRC_GND'}[function])
 rows.append(dict(pin_Pi=i,Pi_signal=function,pad_carrier=int(p.GetNumber()),carrier_net=net,expected=expected,x_mm=round(x,3),J8_contact_y_mm=round(contact_y,3),SMT_land_y_mm=round(land_y,3),ok=int(p.GetNumber())==i and net==expected))
args.output.mkdir(parents=True,exist_ok=True)
with (args.output/'JGPIO_40.csv').open('w',newline='') as f0:
 wr=csv.DictWriter(f0,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
result={'board_sha256':hashlib.sha256(args.board.read_bytes()).hexdigest(),'configuration':'Unmodified Raspberry Pi 3 Model A+, factory J8 pins pointing down into the top SMT socket on HPI1–HPI4; USB-A left, viewed from the top of the carrier.','matches':sum(q['ok'] for q in rows),'contacts':len(rows),'standoffs_mm':holes,'land_pin_1_mm':xy(next(p for p in pads if p.GetNumber()=='1')),'fully_mapped':all(q['ok'] for q in rows),'physical_fit_measured':False}
(args.output/'JGPIO.json').write_text(json.dumps(result,indent=2)+'\n');print(result['matches'],'/ 40');raise SystemExit(0 if result['fully_mapped'] else 2)
