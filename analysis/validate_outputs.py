"""Check fixed-snapshot aggregates against independent source controls."""
import argparse
import json
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd


def validate(data_dir):
    root=Path(data_dir);s=json.loads((root/'summary.json').read_text())
    assert s['crash_qa']['crashes']==48878
    assert s['crash_qa']['recorded_ksi_crashes']==1114
    assert s['crash_qa']['recorded_ksi_people']==1185
    assert s['crash_qa']['drivers_orphan_reports']==s['crash_qa']['non_motorists_orphan_reports']==0
    y=pd.read_csv(root/'yearly.csv').sort_values('year')
    assert y.year.tolist()==[2020,2021,2022,2023,2024]
    assert y.crashes.tolist()==[8070,9353,10056,10776,10623]
    assert y.recorded_ksi.tolist()==[193,213,226,232,250]
    assert np.allclose(y.ksi_share,y.recorded_ksi/y.crashes)
    monthly=pd.read_csv(root/'calendar_month.csv')
    assert len(monthly)==60 and monthly.crashes.sum()==48878 and monthly.recorded_ksi.sum()==1114
    assert s['equity_qa']['disadvantaged_ksi']==400 and s['equity_qa']['disadvantaged_tracts']==71
    users=pd.read_csv(root/'user_types.csv')
    assert users.crashes.tolist()==[1970,646,264,45998]
    assert users.recorded_ksi.tolist()==[301,63,34,716]
    scopes=pd.read_csv(root/'road_scope_sensitivity.csv')
    assert np.allclose(scopes.network_miles,[3939.7857419583343,3963.550725],atol=.002)
    assert scopes.assigned_ksi.tolist()==[554,554]
    assert scopes.total_assigned_ksi.tolist()==[1107,1107]
    for name in ['segments_hin','segments_priority']:
        seg=gpd.read_file(root/(name+'.geojson'))
        assert len(seg)==43019 and seg.segment_id.is_unique
        assert seg.length_m.max()<=500.000001
        assert np.isclose(seg.to_crs(6487).length.sum(),seg.length_m.sum(),rtol=1e-8)
        assert seg.ksi_count.sum()==1107 and seg.ped_cycle_ksi.sum()==358 and seg.equity_ksi.sum()==398
        assert (seg.ped_cycle_ksi<=seg.ksi_count).all() and (seg.equity_ksi<=seg.ksi_count).all()
        assert not {'report_no','Report Number','Person ID','Vehicle ID'} & set(seg.columns)
    fit=pd.read_csv(root/'exploratory_odds_ratios.csv')
    assert len(fit)==10 and 'const' not in set(fit.term) and np.isfinite(fit[['odds_ratio','ci_low','ci_high']]).all().all()
    assert fit.odds_ratio.gt(0).all() and fit.ci_low.le(fit.odds_ratio).all() and fit.ci_high.ge(fit.odds_ratio).all()
    for row in s['model']['category_support']:
        assert row['recorded_ksi']>=10 and row['crashes']-row['recorded_ksi']>=10
    return {'status':'pass','scope':'Fixed source controls, annual/monthly reconciliation, geometry, nested counts, model support and aggregate privacy.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',required=True)
    a=p.parse_args();print(json.dumps(validate(a.data_dir),indent=2))
