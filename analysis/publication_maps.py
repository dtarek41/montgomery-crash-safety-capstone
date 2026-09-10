"""Two source-backed geographic panels for the flagship presentation.

Uses public reference lines already imported by the Power BI report. The figure
is an analytical map, not a generated illustration or a substitute for native
Power BI map/interaction validation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from shapely.geometry import LineString


def build(repo, output):
    repo, output = Path(repo), Path(output)
    root = repo / 'powerbi/data'
    contract = json.loads((root / 'model_contract.json').read_text(encoding='utf-8'))
    for name in ['Network Segments', 'Network Vertices']:
        item = contract['tables'][name]
        assert hashlib.sha256((root / item['file']).read_bytes()).hexdigest() == item['sha256']
    vertices = pd.read_csv(root / 'Network_Vertices.csv')
    segments = pd.read_csv(root / 'Network_Segments.csv')
    assert len(vertices) == 6647 and len(segments) == 552
    lines = []
    for key, group in vertices.groupby('Path Key', sort=True):
        assert group['Segment Key'].nunique() == 1 and group['Vertex Order'].is_unique
        group = group.sort_values('Vertex Order')
        lines.append({'Segment Key': group['Segment Key'].iloc[0], 'geometry': LineString(zip(group.Longitude, group.Latitude))})
    geo = gpd.GeoDataFrame(lines, crs=4326).merge(segments, on='Segment Key', validate='many_to_one').to_crs(6487)
    base = gpd.read_file(repo / 'data/validated/segments_hin.geojson').to_crs(6487)
    fig, axes = plt.subplots(1, 2, figsize=(16, 6.5), facecolor='white')
    bounds = base.total_bounds
    for ax, layer in zip(axes, ['Official HIN (2015–19)', 'Project core screen (2020–24)']):
        base.plot(ax=ax, color='#DFE6E9', linewidth=.18)
        selected = geo.loc[geo['Network Layer'].eq(layer)]
        selected.plot(ax=ax, color='#B84A2B', linewidth=1.3)
        ax.set_xlim(bounds[0], bounds[2]); ax.set_ylim(bounds[1], bounds[3])
        ax.set_axis_off()
        ax.annotate('N', xy=(.93,.86), xytext=(.93,.76), xycoords='axes fraction',
                    arrowprops={'arrowstyle':'-|>', 'color':'#112E3A'}, ha='center', color='#112E3A', fontsize=12)
        x=bounds[0]+(bounds[2]-bounds[0])*.04;y=bounds[1]+(bounds[3]-bounds[1])*.13
        ax.plot([x,x+10000],[y,y],color='#112E3A',linewidth=1.4)
        ax.text(x+5000,y+800,'10 km',ha='center',fontsize=10,color='#112E3A')
    fig.subplots_adjust(left=.01,right=.99,bottom=.01,top=.99,wspace=.025)
    output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(output,dpi=120,facecolor='white');plt.close(fig)
    return {'reference_vertices': len(vertices), 'source_features_or_pieces': len(segments), 'coordinate_reference_system': 'EPSG:6487', 'same_bounds_both_panels': True}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(build(args.repo,args.output)))
