import pandas as pd
import pytest
from analysis.capstone_story import weekday_peak

def test_weekday_narrative_uses_calendar_key_and_complete_population():
    # A Friday/Saturday distinction survives row shuffling and a larger partial-year count.
    complete=pd.DataFrame({'population':'Complete 2020-2025','day_of_week':[5,0,6,4,2,1,3],
                           'recorded_ksi':[12,1,2,11,3,4,5]})
    provisional=pd.DataFrame({'population':['2026 partial'],'day_of_week':[4],'recorded_ksi':[99]})
    assert weekday_peak(pd.concat([complete,provisional]))=={'days':['Saturday'],'recorded_ksi':12}
    tied=complete.copy();tied.loc[tied.day_of_week.eq(4),'recorded_ksi']=12
    assert weekday_peak(tied)['days']==['Friday','Saturday']

def test_weekday_narrative_rejects_an_incomplete_or_wrong_encoding():
    frame=pd.DataFrame({'population':'Complete 2020-2025','day_of_week':range(1,8),'recorded_ksi':range(7)})
    with pytest.raises(ValueError,match='Monday-zero'):
        weekday_peak(frame)
