"""Render public reference-road evidence with identical projected bounds."""
import json
from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.geometry import shape
from .core import METRIC_CRS

ROOT = Path(__file__).resolve().parents[1]


def build():
    def geometry(file):
        frame = pd.read_csv(file, dtype={'segment_id': str})
        return gpd.GeoDataFrame(frame.drop(columns='geometry'),
                                geometry=frame.geometry.map(lambda v: shape(json.loads(v))),
                                crs='EPSG:4326').to_crs(METRIC_CRS)
    source = ROOT / 'data/dashboard/historical-2020-2024'
    roads = geometry(source / 'project_map_geometry.csv')
    hin = geometry(source / 'official_map_geometry.csv')
    ranking = pd.read_csv(ROOT / 'data/capstone-2026-09-11/screen_ranking.csv', dtype={'segment_id': str})
    selection = set(ranking.loc[ranking.population.eq('Complete 2020-2025') & ranking.in_screen, 'segment_id'])
    screen = roads.loc[roads.segment_id.isin(selection)]
    assert len(screen) == 538 and len(hin) == 88
    bounds = roads.total_bounds
    fig, axes = plt.subplots(1, 2, figsize=(17.72, 4.45), facecolor='#FAF7EF')
    for ax, selected in zip(axes, [hin, screen]):
        roads.plot(ax=ax, color='#CBD0CD', linewidth=.21)
        # Darker gold and a stronger stroke remain legible at slide-view size.
        selected.plot(ax=ax, color='#805016', linewidth=2.0)
        ax.set_xlim(bounds[0], bounds[2]); ax.set_ylim(bounds[1]-3000, bounds[3])
        ax.set_aspect('equal'); ax.set_axis_off()
        x, y = bounds[0]+5000, bounds[1]-1000
        ax.plot([x, x+10000], [y, y], color='#142C3C', linewidth=2)
        ax.text(x+5000, y+1100, '10 km', ha='center', color='#142C3C', fontsize=11)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=.02, wspace=.08)
    destination = ROOT / 'assets/presentation/capstone-network-2026-09-11.png'
    fig.savefig(destination, dpi=170, facecolor=fig.get_facecolor()); plt.close(fig)
    print({'reference_roads': len(roads), 'legacy_hin_features': len(hin), 'screen_pieces': len(screen)})


if __name__ == '__main__':
    build()
