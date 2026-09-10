"""Targeted descriptive associations with temporal and label-coverage checks.

These models investigate measured competing explanations, not intervention
effects. Their coefficients never feed the forecast or geographic score.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm

from .diagnostics import road_user_context,USER_GROUPS
from .prediction import fixed_areas


def prepare_context(facts,cei):
    areas=fixed_areas(cei)
    points=facts.loc[facts.coordinates_valid,['report_no','longitude','latitude']].copy()
    points=gpd.GeoDataFrame(points,geometry=gpd.points_from_xy(points.longitude,points.latitude),crs=4326).to_crs(areas.crs)
    match=gpd.sjoin(points,areas[['area_id','geometry']],how='left',predicate='intersects')
    counts=match.groupby('report_no').area_id.nunique()
    unique=match.loc[match.report_no.isin(counts.index[counts.eq(1)]),['report_no','area_id']].drop_duplicates('report_no')
    frame=facts.merge(pd.DataFrame(unique),on='report_no',how='left',validate='one_to_one')
    frame['road_user']=road_user_context(frame)
    frame['lighting']=frame.light.replace({'Dawn':'Dawn/Dusk','Dusk':'Dawn/Dusk'})
    frame.lighting=frame.lighting.where(frame.lighting.isin(['Daylight','Dark - Lighted','Dark - Unlighted','Dawn/Dusk']),'Other/unknown')
    frame['reported_route']=np.select([frame.route_type.eq('County'),frame.route_type.eq('Municipality'),
        frame.route_type.isin(['Maryland (State)','Us (State)'])],['County','Municipality','State or US'],default='Other/unknown')
    return frame


def fit_context(frame,scenario):
    """Four predeclared nominal families; tract-clustered covariance."""
    subset=frame.loc[frame.area_id.notna()].copy()
    references={'year':'2020','road_user':USER_GROUPS[3],'lighting':'Daylight','reported_route':'County'}
    fields=['year','road_user','lighting','reported_route']
    support=[];design=subset[fields].copy()
    for field in fields:
        design[field]=design[field].astype(str)
        grouped=subset.assign(level=design[field]).groupby('level').recorded_ksi.agg(['size','sum'])
        for level,row in grouped.iterrows():
            support.append({'scenario':scenario,'field':field,'level':level,'reports':int(row['size']),
                            'ksi':int(row['sum']),'non_ksi':int(row['size']-row['sum'])})
        if grouped['sum'].lt(10).any() or (grouped['size']-grouped['sum']).lt(10).any():
            raise ValueError('Conditional comparison has fewer than 10 events or non-events in a category: '+scenario+' / '+field)
        reference=references[field]
        if reference not in set(design[field]):raise ValueError('Missing declared reference category.')
        design[field]=pd.Categorical(design[field],categories=[reference]+sorted(set(design[field])-{reference}))
    x=sm.add_constant(pd.get_dummies(design,drop_first=True,dtype=float),has_constant='add')
    if np.linalg.matrix_rank(x.to_numpy())!=x.shape[1]:raise ValueError('Conditional model design is not full rank.')
    y=subset.recorded_ksi.astype(int)
    result=sm.GLM(y,x,family=sm.families.Binomial()).fit(maxiter=150,
        cov_type='cluster',cov_kwds={'groups':subset.area_id.to_numpy(),'use_correction':True})
    if not result.converged or not np.isfinite(result.params).all() or result.params.abs().max()>15:
        raise ValueError('Conditional model convergence/separation check failed.')
    intervals=result.conf_int()
    if not np.isfinite(intervals.to_numpy()).all():raise ValueError('Nonfinite conditional intervals.')
    odds=pd.DataFrame({'term':result.params.index,'odds_ratio':np.exp(result.params.to_numpy()),
        'ci_low':np.exp(intervals[0].to_numpy()),'ci_high':np.exp(intervals[1].to_numpy()),'scenario':scenario})
    # The exponentiated intercept is reference-group odds, never an odds ratio.
    odds=odds.loc[odds.term.ne('const')].reset_index(drop=True)
    qa={'scenario':scenario,'input_reports':len(frame),'model_reports':len(subset),
        'excluded_unassigned_area_reports':len(frame)-len(subset),'recorded_ksi':int(y.sum()),
        'parameters':x.shape[1],'tract_clusters':int(subset.area_id.nunique()),'converged':bool(result.converged),
        'covariance':'Tract-clustered sandwich; does not remove reporting bias or unmeasured confounding',
        'references':references,'purpose':'Descriptive conditional odds among recorded reports; not causal or forecast evidence.'}
    qa['reference_group_baseline_odds']={'value':float(np.exp(result.params['const'])),
        'ci_low':float(np.exp(intervals.loc['const',0])),'ci_high':float(np.exp(intervals.loc['const',1])),
        'measure_type':'Baseline odds for all declared reference categories; not an odds ratio'}
    return odds,pd.DataFrame(support),qa


def conditional_diagnostics(facts,cei):
    frame=prepare_context(facts,cei)
    known=frame.unknown_value_people.eq(0)&frame.drivers_person_count.gt(0)
    scenarios=[('2020–24 all reports with unique tract',frame),
               ('2020–23 before the 2024 coding change',frame.loc[frame.year.lt(2024)]),
               ('2020–24 known linked injury plus driver record',frame.loc[known])]
    odds=[];support=[];qa=[]
    for label,subset in scenarios:
        o,s,q=fit_context(subset,label);odds.append(o);support.append(s);qa.append(q)
    return {'conditional_odds':pd.concat(odds,ignore_index=True),
            'conditional_category_support':pd.concat(support,ignore_index=True)},qa
