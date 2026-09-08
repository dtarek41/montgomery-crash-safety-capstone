import pandas as pd
import pytest
from analysis.core import build_crashes
from analysis.rebuild import exploratory_model


def test_crash_grain_survives_multiple_people_and_period_boundaries():
    inc=pd.DataFrame({'Report Number':['a','b','c'],
        'Crash Date/Time':['2020-01-01','2024-12-31 23:59:59','2025-01-01'],
        'Latitude':[39.1]*3,'Longitude':[-77.1]*3})
    for c in ['ACRS Report Type','Road Name','Route Type','Municipality','Intersection Type','Light','Weather','Surface Condition','Traffic Control']:
        inc[c]=None
    people=pd.DataFrame({'Report Number':['a','a','b'],'Person ID':['1','2','3'],
        'Injury Severity':['Suspected Serious Injury','No Apparent Injury','Fatal Injury'],
        'Driver Substance Abuse':['None Detected']*3,'Driver Distracted By':['Not Distracted']*3})
    nmo=pd.DataFrame({'Report Number':['a'],'Person ID':['4'],
        'Injury Severity':['Suspected Serious Injury'],'Pedestrian Type':['Pedestrian']})
    facts,qa=build_crashes({'incidents':inc,'drivers':people,'non_motorists':nmo})
    assert facts.report_no.tolist()==['a','b']
    assert len(facts)==2 and facts.drivers_person_count.sum()==3
    assert facts.ksi_people.tolist()==[2,1] and facts.recorded_ksi.tolist()==[True,True]
    assert qa['recorded_ksi_people']==3 and qa['recorded_ksi_crashes']==2
    assert facts.municipality.eq('Unknown').all()


def test_model_refuses_a_zero_event_category_before_fitting():
    facts=pd.DataFrame({'year':[2020]*100,'light':['Daylight']*80+['Dawn']*20,
        'ped_cycle_involved':[False]*100,'recorded_ksi':[True]*20+[False]*80})
    with pytest.raises(ValueError,match='light: fewer than 10'):
        exploratory_model(facts)
