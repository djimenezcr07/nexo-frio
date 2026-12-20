"""Single-column figures with embedded TrueType fonts; vector and 600 dpi raster."""
import os
import tempfile

import numpy as np
import pandas as pd


def draw(folder, dashboard, curves):
    with tempfile.TemporaryDirectory() as cache:
        os.environ.setdefault('MPLCONFIGDIR',cache)
        import matplotlib
        matplotlib.use('Agg')
        from matplotlib import pyplot as plt
        folder.mkdir(parents=True,exist_ok=True)
        with plt.rc_context({'font.size':8,'font.family':'sans-serif',
                'font.sans-serif':['Liberation Sans','DejaVu Sans'],'pdf.fonttype':42,
                'axes.spines.right':False,'axes.spines.top':False,'axes.linewidth':.6,
                'xtick.major.width':.6,'ytick.major.width':.6,
                'xtick.major.size':2.5,'ytick.major.size':2.5}):
            _plots(plt,folder,dashboard,curves)


def _plots(plt,folder,dash,curves):
    ink, teal, copper = '#142e49','#067163','#ad4d19'

    def panel(xlabel,ylabel):
        fig,ax = plt.subplots(figsize=(3.5,2.12))
        fig.subplots_adjust(left=.155,bottom=.215,right=.955,top=.935)
        ax.grid(axis='y', color='#d7dfe7',lw=.45)
        ax.set_axisbelow(True)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        return fig,ax

    def save(fig,stem):
        fig.savefig(folder/(stem+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
        fig.savefig(folder/(stem+'.png'),dpi=600)
        plt.close(fig)

    fig,ax = panel('Recall','Precision')
    styles = [('rule','Peak deviation',ink,'-.'),('logistic','Logistic',copper,'--'),
              ('boost','Boosting',teal,'-')]
    for model,name,color,style in styles:
        r,p = curves[model]
        ax.step(r,p,where='post',label=name,lw=.95,ls=style,color=color)
    ax.axhline(dash['test']['rejections']/dash['test']['lots'],label='Prevalence',
               color='0.35',lw=.8,ls=':')
    ax.set(xlim=(0,1),ylim=(0,1.02))
    ax.legend(frameon=False,loc='upper right',fontsize=8,labelspacing=.22)
    save(fig,'precision_recall')

    c = pd.DataFrame(dash['capacity'])
    fig,ax = panel('Inspections per day','Net savings (million CRC)')
    ax.plot(c.k,c.savings_crc/1e6,color=teal,lw=1.3)
    k = dash['assumptions']['capacity']
    height = float(c.loc[c.k==k,'savings_crc'].iloc[0])/1e6
    ax.vlines(k,0,height,color=ink,ls='--',lw=.8)
    ax.scatter([k],[height],color=copper,s=16,zorder=3)
    ax.annotate(f'{k}/day: {height:.2f}',(k,height),xytext=(6,4),
                textcoords='offset points',color=ink)
    ax.set(xlim=(0,30),ylim=(0,36),xticks=[0,5,10,15,20,25,30])
    save(fig,'capacity')

    d = pd.DataFrame(dash['daily'])
    fig,ax = panel('Day of holdout','Savings to date (million CRC)')
    cumulative = np.r_[0, d.savings_crc.cumsum()/1e6]
    low,high = np.array(dash['ci_crc'])/1e6
    final = cumulative[-1]
    ax.plot(np.arange(len(cumulative)),cumulative,color=teal,lw=1.3)
    ax.errorbar([len(d)],[final],yerr=[[final-low],[high-final]],color=copper,
                fmt='o',markersize=3,elinewidth=1,capsize=3,label='Final 95% interval')
    ax.set(xlim=(0,82),ylim=(0,39),xticks=[0,20,40,60,len(d)])
    ax.legend(frameon=False,loc='upper left')
    save(fig,'daily_savings')
