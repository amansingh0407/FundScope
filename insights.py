from statistics import pstdev
from math import isclose


def findings(results, benchmark):
    def leaders(scores, choose=max):
        if not scores:
            return []
        best = choose(scores.values())
        return [k for k,v in scores.items() if isclose(v,best,abs_tol=1e-10)]
    def rank(metric,choose=max):
        return leaders({k:r[metric] for k,r in results.items() if r[metric] is not None},choose)
    spreads = {}
    for key,row in results.items():
        windows = row['rolling'][1]['windows']
        if len(windows)>=2:
            spreads[key] = pstdev(w[2] for w in windows)
    return dict(highest_value=rank('final'), highest_annualized=rank('annualized'),
                smallest_fall=rank('deepest'), fastest_recovery=rank('recovery_days',min),
                most_consistent=leaders(spreads,min),
                beat_benchmark=[k for k,r in results.items() if r['final']>benchmark['final']+.005]
                if benchmark else None)
