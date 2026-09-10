import pandas as pd
import pytest
from analysis.conditional_diagnostics import fit_context
from analysis.diagnostics import USER_GROUPS


def test_reference_only_intercept_is_baseline_odds_not_an_odds_ratio():
    frame=pd.DataFrame({'area_id':[str(i//20) for i in range(200)],'year':[2020]*200,
        'road_user':[USER_GROUPS[3]]*200,'lighting':['Daylight']*200,'reported_route':['County']*200,
        'recorded_ksi':[i%5==0 for i in range(200)]})
    odds,support,qa=fit_context(frame,'synthetic reference only')
    assert odds.empty and 'const' not in set(odds.term)
    assert qa['reference_group_baseline_odds']['value']==pytest.approx(.25)
    assert qa['parameters']==1 and qa['recorded_ksi']==40
