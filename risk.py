def drawdown(days, nav):
    peak = start = trough = days[0]
    losses = []
    worst = 0
    for day in days:
        if nav[day] >= nav[peak]:
            peak = day
        loss = nav[day]/nav[peak]-1
        losses.append(loss)
        if loss < worst:
            worst, start, trough = loss, peak, day
    recovery = next((d for d in days if d>trough and nav[d]>=nav[start]),None) if worst else None
    return dict(drawdowns=losses, deepest=worst,
                peak=start.isoformat() if worst else None,
                trough=trough.isoformat() if worst else None,
                recovered=recovery.isoformat() if recovery else None,
                recovery_days=(recovery-trough).days if recovery else None)
