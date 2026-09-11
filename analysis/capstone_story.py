"""Small source-derived labels used by the dated technical fieldbook."""
import pandas as pd

WEEKDAY_NAMES=('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')

def weekday_peak(frame):
    """Return a named observed peak under the Monday-zero source contract."""
    selected=frame.loc[frame.population.eq('Complete 2020-2025')]
    if len(selected)!=7 or set(selected.day_of_week)!={0,1,2,3,4,5,6}:
        raise ValueError('Expected each Monday-zero weekday exactly once in the complete-year population.')
    maximum=selected.recorded_ksi.max()
    tied=selected.loc[selected.recorded_ksi.eq(maximum)].sort_values('day_of_week')
    return {'days':[WEEKDAY_NAMES[int(v)] for v in tied.day_of_week], 'recorded_ksi':int(maximum)}
