#!/usr/bin/env python3
"""Capture and draw the physical-signal sequence in the indexed CPU-read arbitration case."""
import argparse,csv,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

LABELS=['/BR','/AS','/DS','/DSACK0','HOLD_REQ','QUIESCENT_ACK','bufory CPU¹','/BG','/BGACK','bufory DMA¹']
VARS=['kel_br_n','KEL_AS_N','KEL_DS_N','BUS_DSACK_N[0]','HOLD_REQ','QUIESCENT_ACK',
      '(|{addr_bank_enable,data_bank_enable,ctrl_bank_enable})','KEL_BG_N','kel_bgack_n','ext_drive']

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('design','runtime','netlist','pcb','outdir'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();here=Path(__file__).resolve().parent;sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    for name in ('design','runtime','netlist','pcb','outdir'):
        setattr(a,name,getattr(a,name).resolve())
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t)
        for n in ['dma_host.c','run.py']:shutil.copy2(here/n,temp/n)
        raw=(here/'tb_dma.sv').read_text()
        assert raw.count('endmodule')==1
        ext="""
integer recorder=0;reg trace_live=0;
task capture_trace;
 begin
  if(trace_live) $fdisplay(recorder,"%0.1f,%b",$realtime,{SIGNALS});
 end
endtask
always @(SIGNALS) begin #0;capture_trace;end
initial begin
 wait(scenario==1 && KEL_AS_N===0 && KEL_DS_N===0);
 recorder=$fopen("trace.csv","w");trace_live=1;#0;capture_trace;
 wait(done_case);wait(NEW_CYCLE_PERMIT && !HOLD_REQ);#12;capture_trace;trace_live=0;$fclose(recorder);
end
"""
        (temp/'tb_dma.sv').write_text(raw.replace('endmodule',ext.replace('@(SIGNALS)','@('+ ' or '.join(VARS) +')').replace('SIGNALS',','.join(VARS))+'endmodule'))
        receipt=temp/'run.json'
        subprocess.run([sys.executable,'-B',temp/'run.py','--design',a.design,'--netlist',a.netlist,'--pcb',a.pcb,'--runtime',a.runtime,'--output',receipt,'--smoke'],cwd=temp,check=True,stdout=subprocess.DEVNULL)
        prev=None;events=[]
        for t,bits in csv.reader((temp/'trace.csv').open()):
            pair=(float(t),bits)
            if pair!=prev:
                if events and events[-1][0]==pair[0]:events[-1]=pair
                else:events.append(pair)
            prev=pair
        if not events or any(len(b)!=len(LABELS) or set(b)-set('01') for t,b in events):raise ValueError('Unknown pin level in capture')
        t0=next(t for t,b in events if b[0]=='0')
        x=[t-t0 for t,b in events];a.outdir.mkdir(exist_ok=True,parents=True)
        tab=a.outdir/'Arbitraz_DMA_przebieg.csv'
        with tab.open('w',newline='') as file:
            w=csv.writer(file);w.writerow(['t_ns_from_BR',*LABELS]);w.writerows([[n,*bits] for n,(_,bits) in zip(x,events)])
        fig,ax=plt.subplots(figsize=(10.8,5.6));fig.subplots_adjust(left=.17,right=.98,bottom=.21,top=.79)
        fig.patch.set_facecolor('#fafbf8');ax.set_facecolor('#fafbf8')
        for idx,name in enumerate(LABELS):
            y=len(LABELS)-1-idx;c='#a04e2b' if idx in (0,8,9) else '#176b72' if idx in (4,5,6,7) else '#3e4f75'
            ax.step(x,[y+.55*int(bits[idx]) for _,bits in events],where='post',c=c,lw=1.65)
        ax.axvline(0,c='#888980',lw=.85,ls='--')
        ax.set(yticks=[len(LABELS)-1-i+.28 for i in range(len(LABELS))],yticklabels=LABELS,
               xlim=(min(x)-5,max(x)+5),xlabel='Czas od zgłoszenia /BR [ns]')
        ax.grid(axis='x',alpha=.16)
        for k in ('left','right','top'):ax.spines[k].set_visible(False)
        ax.spines['bottom'].set_color('#c3cac2');ax.tick_params(axis='y',length=0,labelsize=9)
        fig.text(.035,.934,'Oddanie magistrali KEL w trakcie odczytu CPU',size=20,weight='bold',color='#223d39')
        fig.text(.035,.856,'PiStorm4000 V204 · symulacja RTL z kodem Emu68 i zewnętrznym masterem DMA · CPUCLK 25 MHz',size=10,color='#415f5a')
        fig.text(.035,.075,'¹ Poziom wysoki oznacza, że dany master włączył bufor. /BG i /BGACK są aktywne w stanie niskim.',size=9,color='#43534e')
        fig.text(.035,.034,'Rysunek pokazuje kolejność cyfrową. Model używa idealnych elementów I/O. Czasy na gotowej karcie wymagają pomiaru.',size=9,color='#43534e')
        out=a.outdir/'Arbitraz_DMA_przebieg.png';fig.savefig(out,dpi=150);plt.close(fig)
        proof=json.loads(receipt.read_text());meta={'PCB_SHA256':sha(a.pcb),'netlist_SHA256':sha(a.netlist),'trace_SHA256':sha(tab),'png_SHA256':sha(out),'testbench_original_SHA256':sha(here/'tb_dma.sv'),'testbench_with_passive_observer_SHA256':sha(temp/'tb_dma.sv'),'samples':len(events),'case':'1ns phase, ordinary CPU read, BR/grant, external read and external write, release','simulated':True,'selected_image_SHA256':proof['host_image_sha256']}
        (a.outdir/'Arbitraz_DMA_przebieg.json').write_text(json.dumps(meta,indent=2)+'\n')
        print(json.dumps(meta))
if __name__=='__main__':main()
