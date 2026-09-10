"""Static notebook figures from regenerated aggregate outputs only."""
from pathlib import Path
import argparse
import json
import textwrap
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter, StrMethodFormatter

BROWN='#5C7580'; RED='#B84A2B'; CREAM='#FFFFFF'; GRAY='#5C7580'


def create_figures(data_dir, output_dir):
    data_dir=Path(data_dir);out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':['Arial','DejaVu Sans'],'font.size':12,
        'figure.facecolor':CREAM,'axes.facecolor':CREAM,'axes.spines.top':False,
        'axes.spines.right':False,'axes.edgecolor':'#B8C6CC','text.color':'#112E3A',
        'axes.labelcolor':'#112E3A','xtick.color':GRAY,'ytick.color':GRAY,
        'savefig.facecolor':CREAM})
    files=[]
    def read(name):return pd.read_csv(data_dir/(name+'.csv'))
    def save(fig,name,title,note):
        fig.suptitle(title,x=.04,ha='left',fontsize=20,fontweight='bold',y=.98)
        fig.text(.04,.025,note,fontsize=10,color=GRAY,va='bottom')
        fig.tight_layout(rect=[.02,.10,.99,.90])
        path=out/(name+'.png');fig.savefig(path,dpi=150);plt.close(fig);files.append(str(path))
    def grid(ax):ax.set_axisbelow(True);ax.grid(False);ax.tick_params(length=0)
    annual=read('yearly');fig,axes=plt.subplots(1,3,figsize=(14,5.5))
    for ax,col,color,title in zip(axes[:2],['crashes','recorded_ksi'],[BROWN,RED],['All crash reports','Crashes with recorded KSI']):
        ax.bar(annual.year.astype(str),annual[col],color=color,width=.62)
        ax.set_title(title,fontsize=13);ax.set_ylim(0,annual[col].max()*1.2)
        ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'));grid(ax)
        ax.yaxis.set_visible(False);ax.spines['left'].set_visible(False)
        for i,v in enumerate(annual[col]):ax.text(i,v+annual[col].max()*.025,f'{v:,}',ha='center',fontsize=11)
    axes[2].errorbar(annual.year.astype(str),annual.ksi_share,
        yerr=[annual.ksi_share-annual.wilson_low,annual.wilson_high-annual.ksi_share],fmt='o',color=RED,capsize=3)
    axes[2].set_title('Recorded KSI / all crash reports',fontsize=13);axes[2].set_ylim(0,.04)
    axes[2].yaxis.set_major_formatter(PercentFormatter(1));grid(axes[2])
    save(fig,'annual','Higher counts with similar endpoint shares',
         '2020–2024 | KSI: at least one recorded driver/non-motorist fatal or serious injury.\nShare intervals: 95% Wilson. Passenger records and a per-trip exposure denominator are unavailable.')
    monthly=read('calendar_month');fig,ax=plt.subplots(figsize=(12,5.5))
    ax.plot(np.arange(len(monthly)),monthly.recorded_ksi,color=RED,marker='o',markersize=3,lw=1.5)
    ax.set_xticks(range(0,len(monthly),6),monthly.calendar_month.iloc[::6],rotation=30,ha='right')
    ax.set_ylim(0,monthly.recorded_ksi.max()*1.2);ax.set_ylabel('Crashes with recorded KSI');grid(ax)
    save(fig,'monthly','Monthly counts vary across the five-year period',
         '60 complete months, January 2020–December 2024. Counts do not isolate traffic exposure, reporting changes or causes.')
    roads=read('named_roads').head(10).iloc[::-1];fig,ax=plt.subplots(figsize=(12,6))
    ax.barh(roads.road_name.str.title(),roads.recorded_ksi,color=RED)
    ax.set_xlim(0,roads.recorded_ksi.max()*1.18);ax.set_xlabel('Crashes with recorded KSI, assigned within 150 m')
    ax.set_xticks([]);ax.spines['bottom'].set_visible(False);ax.spines['left'].set_visible(False);ax.tick_params(length=0)
    for i,v in enumerate(roads.recorded_ksi):ax.text(v+1,i,str(v),va='center')
    save(fig,'road_burden','Named-road assignments identify places to investigate',
         '2020–2024 | One assignment per crash, shared by all outputs. Road aliases can change labels.\nCount burden is not exposure-adjusted risk, a validated corridor boundary or a treatment recommendation.')
    users=read('user_types');fig,axes=plt.subplots(1,2,figsize=(13,5.5))
    labels=['\n'.join(textwrap.wrap(v,24)) for v in users['group']];positions=np.arange(len(users))
    axes[0].barh(positions,users.recorded_ksi,color=RED);axes[0].set_yticks(positions,labels)
    axes[0].set_xlabel('Crashes with recorded KSI');axes[0].set_xlim(0,users.recorded_ksi.max()*1.15)
    axes[0].set_xticks([]);axes[0].spines['bottom'].set_visible(False);axes[0].spines['left'].set_visible(False);axes[0].tick_params(length=0)
    for i,r in enumerate(users.itertuples()):axes[0].text(r.recorded_ksi+3,i,str(r.recorded_ksi),va='center')
    axes[1].scatter(users.ksi_share,positions,color=RED,s=45);axes[1].set_yticks(positions,[f'n = {n:,}' for n in users.crashes])
    axes[1].set_xlim(0,users.ksi_share.max()*1.25);axes[1].xaxis.set_major_formatter(PercentFormatter(1))
    axes[1].set_xlabel('Recorded KSI / crash reports in group')
    for ax in axes:ax.invert_yaxis()
    save(fig,'user_groups','Recorded severity shares differ by road-user context',
         'Mutually exclusive groups: pedestrian first (including one pedestrian/cyclist report), then cyclist, other, none.\nDenominators are recorded crashes, not people, trips or distance travelled. Missing records do not prove absence.')
    coverage=read('missingness_by_year').pivot(index='field',columns='year',values='unknown_share')
    fig,ax=plt.subplots(figsize=(12,6.5));im=ax.imshow(coverage,vmin=0,vmax=1,cmap='YlOrBr',aspect='auto')
    ax.set_yticks(range(len(coverage)),[x.replace('drivers_','').replace('_',' ').title() for x in coverage.index])
    ax.set_xticks(range(len(coverage.columns)),coverage.columns)
    for i in range(len(coverage)):
        for j in range(len(coverage.columns)):
            v=coverage.iloc[i,j];ax.text(j,i,f'{v:.0%}',ha='center',va='center',color='white' if v>.6 else '#292421')
    fig.colorbar(im,ax=ax,format=PercentFormatter(1),label='Unknown share',shrink=.8)
    save(fig,'coverage','Unknown coding limits comparisons across years',
         'Unknown includes missing/unreported fields. The county changed the ACRS reporting schema in January 2024.\nA known negative behavior condition is kept separate from Unknown.')
    seg=gpd.read_file(data_dir/'segments_hin.geojson');fig,ax=plt.subplots(figsize=(12,5.7))
    for fields,ascending,label,color,style in [(['ksi_count','segment_id'],[False,True],'Segment ID tie order',RED,'-'),
            (['ksi_count','length_m','segment_id'],[False,True,True],'Shortest equal-count segments first',BROWN,'--'),
            (['ksi_count','length_m','segment_id'],[False,False,True],'Longest equal-count segments first',GRAY,':')]:
        s=seg.sort_values(fields,ascending=ascending);x=s.length_mi.cumsum()/s.length_mi.sum();y=s.ksi_count.cumsum()/s.ksi_count.sum()
        ax.plot(np.r_[0,x],np.r_[0,y],label=label,color=color,ls=style,lw=2)
    ax.axhline(.5,color=GRAY,ls='--',lw=.7);ax.set_xlim(0,.1);ax.set_ylim(0,1.02)
    ax.xaxis.set_major_formatter(PercentFormatter(1));ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_xlabel('Selected share of unique road miles (first 10% shown)');ax.set_ylabel('Cumulative share of assigned recorded KSI')
    ax.legend(loc='lower right',frameon=False,fontsize=10)
    save(fig,'concentration','Equal-count ties change the apparent concentration',
         'Segments sorted by recorded KSI count, then the stated tie rule. Outcome-defined, in-sample screening.\nMany selected segments have one KSI crash. This is not evidence of stable future risk or a validated official HIN.')
    geo=seg.to_crs(6487);fig,ax=plt.subplots(figsize=(10,8))
    geo.plot(ax=ax,color='#D4CFC6',linewidth=.35)
    geo.loc[geo.ksi_count.ge(2)].plot(ax=ax,color=RED,linewidth=2)
    ax.annotate('N',xy=(.92,.88),xytext=(.92,.78),xycoords='axes fraction',
                arrowprops={'arrowstyle':'-|>','color':BROWN},ha='center',fontsize=13,color=BROWN)
    xmin,ymin,xmax,ymax=geo.total_bounds
    sx=xmin+(xmax-xmin)*.04;sy=ymin+(ymax-ymin)*.16
    ax.plot([sx,sx+10000],[sy,sy],color=BROWN,lw=2)
    ax.text(sx+5000,sy+500,'10 km',ha='center',fontsize=10,color=BROWN)
    ax.set_axis_off();ax.text(.02,.04,'Red: segments with 2–4 recorded KSI crashes\nGray: selected public motor-road network',transform=ax.transAxes,fontsize=11)
    save(fig,'network','Repeated KSI observations guide a site-review shortlist',
         'Montgomery County | 2020–2024 | Unique TIGER 2024 road geometry, segments ≤500 m.\nNearest assignment within 150 m. No basemap or precise at-grade junction classification is implied.')
    sensitivity=read('priority_sensitivity');fig,ax=plt.subplots(figsize=(12,5.5))
    ax.barh(sensitivity.scenario.str.replace('_',' ').str.title(),sensitivity.top10_overlap_with_base,color=BROWN)
    ax.set_xlim(0,10.5);ax.set_xticks(range(0,11,2));ax.set_xlabel('Segments shared with base shortlist (out of 10)');ax.invert_yaxis()
    ax.set_xticks([]);ax.spines['bottom'].set_visible(False);ax.spines['left'].set_visible(False);ax.tick_params(length=0)
    for i,n in enumerate(sensitivity.top10_overlap_with_base):ax.text(n+.12,i,str(n),va='center')
    save(fig,'priorities','The shortlist changes with the chosen policy weights',
         'Base weights: normalized KSI 1, pedestrian/cyclist KSI 0.5, disadvantaged-tract KSI 0.25.\nSensitivity changes emphasis, not observed crashes. Weights are transparent assumptions, not fitted optimal values.')
    (out/'figure_manifest.json').write_text(json.dumps({'renderer':'Matplotlib','count':len(files),
        'figures':[Path(f).name for f in files],'source':'data/validated aggregate outputs'},indent=2))
    return files


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',required=True);p.add_argument('--output-dir',required=True)
    a=p.parse_args();print(json.dumps(create_figures(a.data_dir,a.output_dir),indent=2))
