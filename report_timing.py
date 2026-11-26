"""Shared IST closing-evening eligibility; Windows triggers only poll for due work."""
import datetime as dt

IST=dt.timezone(dt.timedelta(hours=5,minutes=30))

def weekly_due_at(monday,holidays=(),closures=()):
    closed=set(holidays)|set(closures)
    sessions=[monday+dt.timedelta(days=i) for i in range(5) if monday+dt.timedelta(days=i) not in closed]
    # A fully closed week has no report. Wait until its Friday to mark it pending.
    last=max(sessions,default=monday+dt.timedelta(days=4))
    return dt.datetime.combine(last,dt.time(19),IST)

def due_weeks(first_week,now,holiday_provider,closures=()):
    monday=dt.date.fromisoformat(first_week) if isinstance(first_week,str) else first_week
    if monday.weekday()!=0:raise ValueError('first_week must be Monday')
    now=now.astimezone(IST);result=[];calendars={}
    while monday<=now.date():
        # Historical weeks are already closed; no old calendar request is needed.
        if now>=dt.datetime.combine(monday+dt.timedelta(days=4),dt.time(19),IST):
            result.append(monday)
        else:
            closed=set()
            for year in {monday.year,(monday+dt.timedelta(days=4)).year}:
                if year not in calendars:calendars[year]=holiday_provider(year)
                closed.update(calendars[year])
            if weekly_due_at(monday,closed,closures)<=now:result.append(monday)
        monday+=dt.timedelta(days=7)
    return result

def month_due_at(start):
    following=dt.date(start.year+(start.month==12),1 if start.month==12 else start.month+1,1)
    return dt.datetime.combine(following-dt.timedelta(days=1),dt.time(19),IST)
