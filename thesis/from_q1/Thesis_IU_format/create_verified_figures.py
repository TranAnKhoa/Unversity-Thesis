"""Rebuild thesis figures from the immutable sourced CORE study; Python 3.13.

Run from this directory or the repository root. Source tables are not modified.
"""
from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / 'results' / '01_Computational_Results' / 'data' / 'locked_run'
FIG = HERE / 'figures'
OUT = HERE / 'figure_data'
FIG.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,
    'axes.titlesize':10,'legend.fontsize':8,'axes.spines.top':False,
    'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42,
    'savefig.bbox':'tight','figure.dpi':130})
BLUE,ORANGE,GREEN,PURPLE = '#27628C','#C56A24','#3D8068','#8064A2'

def jsonl(path):
    with path.open(encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]

def csvout(name, fields, records):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(records)

def save(fig,name):
    fig.savefig(FIG/(name+'.pdf'))
    fig.savefig(FIG/(name+'.png'),dpi=180)
    plt.close(fig)

def quantiles(values):
    q=np.percentile(values,[25,50,75])
    return [float(x) for x in q]

def fig_pools():
    rows=jsonl(DATA/'T_base.jsonl')
    assert len(rows)==600
    rows=[r for r in rows if r['n_gw']==3 and r['n_od']==3 and r['B']==3]
    out=[]
    for a in (.5,.9):
        for n in (10,15,20):
            subset=[r for r in rows if r['alignment']==a and r['n']==n]
            assert len(subset)==25
            for metric, vals in [('R',[r['pools']['R']['columns'] for r in subset]),
                                 ('Kstar',[r['pools']['Kstar']['columns'] for r in subset]),
                                 ('FD_rate',[100*r['pools']['Kstar']['vcg']['allocation']['fd_rate'] for r in subset])]:
                q1,med,q3=quantiles(vals)
                out.append(dict(alignment=a,n=n,metric=metric,replications=len(vals),q1=q1,median=med,q3=q3))
    csvout('pool_and_fd.csv',['alignment','n','metric','replications','q1','median','q3'],out)
    fig,axes=plt.subplots(1,2,figsize=(7.2,2.8),layout='constrained')
    for metric,color,marker,label in [('R',BLUE,'o','Pareto pool $R$'),('Kstar',ORANGE,'s','Frontier $K^*$')]:
        v=[r for r in out if r['alignment']==.9 and r['metric']==metric]
        x=[r['n'] for r in v]; m=[r['median'] for r in v]
        axes[0].plot(x,m,color=color,marker=marker,label=label,lw=1.7)
        axes[0].fill_between(x,[r['q1'] for r in v],[r['q3'] for r in v],color=color,alpha=.13)
    axes[0].set_yscale('log');axes[0].set_xticks([10,15,20]);axes[0].set_xlabel('Number of orders $n$')
    axes[0].set_ylabel('Route points (log scale)');axes[0].set_title('(a) Pool size; target $a=0.90$',loc='left');axes[0].legend(frameon=False)
    for a,color,marker in [(.5,PURPLE,'D'),(.9,GREEN,'o')]:
        v=[r for r in out if r['alignment']==a and r['metric']=='FD_rate']
        x=[r['n'] for r in v];m=[r['median'] for r in v]
        axes[1].plot(x,m,color=color,marker=marker,lw=1.7,label='Target $a=%.2f$'%a)
        axes[1].fill_between(x,[r['q1'] for r in v],[r['q3'] for r in v],color=color,alpha=.13)
    axes[1].set_xticks([10,15,20]);axes[1].set_ylim(-3,105);axes[1].set_xlabel('Number of orders $n$')
    axes[1].set_ylabel('Orders assigned to FD (%)');axes[1].set_title('(b) Fixed-fleet share',loc='left');axes[1].legend(frameon=False)
    for ax in axes: ax.grid(axis='y',color='#d9d9d9',lw=.55,alpha=.7)
    save(fig,'fig_core_pools_and_fd')

def fig_joint():
    with (DATA/'tables'/'final_statistics.csv').open(encoding='utf-8',newline='') as f:
        records=list(csv.DictReader(f))
    specs=[('GW-ONLY vs JOINT','GW only',BLUE,'o'),('OD-ONLY vs JOINT','OD only',ORANGE,'s'),
           ('GW-FIRST vs JOINT','GW first',GREEN,'D'),('OD-FIRST vs JOINT','OD first',PURPLE,'^')]
    result=[]
    for contrast,label,color,marker in specs:
        for a in (.1,.3,.5,.7,.9):
            v=[r for r in records if r['family']=='RQ1' and r['contrast']==contrast and
               r['profile']=='base' and float(r['alignment'])==a and int(r['n_orders'])==15 and
               int(r['n_gw'])==3 and int(r['n_od'])==3]
            assert len(v)==1 and int(v[0]['n'])==25
            r=v[0]
            result.append(dict(contrast=contrast,alignment=a,replications=25,
                mean=100*float(r['mean']),ci_low=100*float(r['mean_ci_low']),ci_high=100*float(r['mean_ci_high'])))
    csvout('rq1_joint_savings.csv',['contrast','alignment','replications','mean','ci_low','ci_high'],result)
    fig,ax=plt.subplots(figsize=(5.8,3.15),layout='constrained')
    for contrast,label,color,marker in specs:
        v=[r for r in result if r['contrast']==contrast]
        x=np.array([r['alignment'] for r in v]); y=np.array([r['mean'] for r in v])
        low=np.array([r['ci_low'] for r in v]);high=np.array([r['ci_high'] for r in v])
        ax.errorbar(x,y,yerr=np.maximum(0,np.vstack((y-low,high-y))),color=color,marker=marker,
                    capsize=2.4,lw=1.5,markersize=4,label=label)
    ax.axhline(0,color='#777777',lw=.65);ax.set_xticks([.1,.3,.5,.7,.9])
    ax.set_xlabel('Target alignment');ax.set_ylabel('Paired saving versus alternative (%)')
    ax.grid(axis='y',color='#d9d9d9',lw=.55,alpha=.7);ax.legend(frameon=False,ncol=2)
    save(fig,'fig_rq1_joint_savings')

def fig_scale():
    files=[DATA/'scale'/name for name in ('stage_probe.jsonl','stage_main.jsonl','stage_resource_retry_02.jsonl')]
    unique={}
    for file in files:
        for r in jsonl(file):
            if r.get('status')=='ok': unique[r['key']]=r
    assert len(unique)==442
    cells=defaultdict(list)
    for r in unique.values():
        if r['alignment']==.9 and r['n_gw']==3 and r['n_od']==3:
            gw=[d['ext'] for d in r['drivers'] if d['cls']=='GW']
            assert len(gw)==3
            cells[(r['B'],r['n'])].append(float(np.mean(gw)))
    out=[]
    for (B,n),v in sorted(cells.items()):
        q1,m,q3=quantiles(v)
        out.append(dict(B=B,n=n,replications=len(v),q1=q1,median=m,q3=q3))
    csvout('scale_gw_extensions.csv',['B','n','replications','q1','median','q3'],out)
    fig,ax=plt.subplots(figsize=(5.8,3.25),layout='constrained')
    for B,color,marker in [(3,BLUE,'o'),(4,ORANGE,'s'),(5,GREEN,'D')]:
        v=[r for r in out if r['B']==B]
        x=[r['n'] for r in v]; y=[r['median'] for r in v]
        ax.plot(x,y,color=color,marker=marker,linewidth=1.4,markersize=4,label='$B=%d$'%B)
    ax.set_xscale('log');ax.set_yscale('log')
    ax.set_xlabel('Number of orders $n$ (log scale)');ax.set_ylabel('GW label extensions per driver (log scale)')
    ax.grid(which='major',color='#dddddd',lw=.55);ax.legend(frameon=False)
    save(fig,'fig_scale_gw_extensions')

if __name__=='__main__':
    fig_pools();fig_joint();fig_scale()
    sources=[DATA/'T_base.jsonl',DATA/'tables'/'final_statistics.csv'] + [DATA/'scale'/n for n in ('stage_probe.jsonl','stage_main.jsonl','stage_resource_retry_02.jsonl')]
    manifest={'sources':{str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
              'units':'median with IQR unless otherwise stated; RQ1 mean and 95% instance bootstrap CI',
              'scope':'sourced CORE; synthetic; figures are descriptive and not causal'}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True),encoding='utf-8')
    print('Wrote 3 PDF figures, 3 PNG previews, and figure-data CSVs to',HERE)
