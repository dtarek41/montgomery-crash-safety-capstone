"""Render genuine reference-road geometry for the fieldbook cover."""
from pathlib import Path
import json
import pandas as pd
import geopandas as gpd
from shapely.geometry import shape
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .core import METRIC_CRS

def build():
    root=Path(__file__).resolve().parents[1]
    source=root/'data/dashboard/historical-2020-2024/project_map_geometry.csv'
    frame=pd.read_csv(source,dtype={'segment_id':str})
    roads=gpd.GeoDataFrame(frame.drop(columns='geometry'),geometry=frame.geometry.map(lambda v:shape(json.loads(v))),crs='EPSG:4326').to_crs(METRIC_CRS)
    assert len(roads)==43019
    fig,ax=plt.subplots(figsize=(7,8),facecolor='#142C3C')
    ax.set_facecolor('#142C3C')
    roads.plot(ax=ax,color='#607277',linewidth=.32)
    ax.set_axis_off();ax.set_aspect('equal');fig.subplots_adjust(0,0,1,1)
    output=root/'assets/presentation/montgomery-reference-roads-cover.png'
    fig.savefig(output,dpi=180,transparent=True,bbox_inches='tight',pad_inches=0)
    plt.close(fig)
    print(f'Rendered {len(roads)} genuine reference pieces; no selected HIN or crash locations.')

if __name__=='__main__':build()
