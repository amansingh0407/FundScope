"""Calendar-based investment simulation. Rates are fractions, not percentages."""
from calendar import monthrange
from datetime import timedelta
from bisect import bisect_left
from math import exp, expm1, isfinite, fsum


def shift(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return day.replace(year=year, month=month+1,
                       day=min(day.day, monthrange(year, month+1)[1]))


def schedule(dates, amount, strategy='lump', step=0, anchor=None):
    if not isfinite(amount) or amount < .01 or amount > 1e15 or strategy not in ('sip','lump'):
        raise ValueError('Choose lump or sip and a positive investment')
    if not 0 <= step <= .2 or (strategy == 'lump' and step):
        raise ValueError('Annual increase must be 0-20% for SIP only')
    first = anchor or dates[0]
    if strategy == 'lump':
        return {dates[0]: amount}
    cash = {}
    month = 0
    while (due := shift(first, month)) < dates[-1]:
        day = dates[bisect_left(dates, due)]
        if day < dates[-1]:
            cash[day] = cash.get(day, 0) + round(amount*(1+step)**(month//12), 2)
        month += 1
    return cash


def xirr(cash, end, value):
    # All contributions precede the single redemption, so there is one root.
    terms = [((end-day).days/365, amount/value) for day,amount in cash.items()]
    if not terms or any(t <= 0 or a <= 0 for t,a in terms):
        raise ValueError('Expected positive payments before redemption')
    lo, hi = -1., 1.
    def balance(rate):
        return fsum(a*exp(min(600,rate*t)) for t,a in terms)-1
    while balance(lo)>0:
        lo *= 2
    while balance(hi)<0:
        hi *= 2
    for _ in range(80):
        mid = (lo+hi)/2
        if balance(mid)>0:
            hi = mid
        else:
            lo = mid
    return expm1((lo+hi)/2) if hi < 709 else None


def simulate(dates, nav, cash):
    units = paid = 0
    values, invested = [], []
    for day in dates:
        payment = cash.get(day,0)
        paid += payment
        units += payment/nav[day]
        invested.append(paid)
        values.append(units*nav[day])
    final = values[-1]
    return dict(units=units, invested=paid, final=final, profit=final-paid,
                absolute=final/paid-1, annualized=xirr(cash, dates[-1], final),
                values=values, contributions=invested)
