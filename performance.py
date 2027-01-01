from bisect import bisect_right
from investment import shift

HORIZONS = (1,3,5,7,10)


def returns(days, nav, calendar_end=None):
    trailing, rolling = {}, {}
    last = days[-1]
    for years in HORIZONS:
        target = shift(last,-12*years)
        i = bisect_right(days,target)-1
        trailing[years] = None if i < 0 else (nav[last]/nav[days[i]])**(365/(last-days[i]).days)-1
        windows = []
        for begin in days:
            end = shift(begin,12*years)
            if end > last:
                break
            finish = days[bisect_right(days,end)-1]
            if finish <= begin:
                continue
            rate = (nav[finish]/nav[begin])**(365/(finish-begin).days)-1
            windows.append([begin.isoformat(),finish.isoformat(),rate])
        rolling[years] = dict(windows=windows,
            profitable=sum(r>0 for _,_,r in windows)/len(windows) if windows else None)
    ends = {d.year:d for d in days}
    annual = {y:nav[d]/nav[ends[y-1]]-1 for y,d in ends.items()
              if y-1 in ends and ends[y-1].month==12 and d.month==12 and d.day>=28
              and (calendar_end is None or calendar_end[y]==d)}
    return dict(trailing=trailing, rolling=rolling, calendar=annual,
                best_year=max(annual,key=annual.get,default=None),
                worst_year=min(annual,key=annual.get,default=None),
                positive_years=sum(v>0 for v in annual.values()),
                negative_years=sum(v<0 for v in annual.values()))
