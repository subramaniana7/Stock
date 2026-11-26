import datetime as dt,unittest
from unittest.mock import patch
import report_timing as t
import nifty500_update as n
import monthly_update as m
import update_weekly_ohlc as u
import sys

class TimingTests(unittest.TestCase):
 def test_friday_threshold_and_next_morning(self):
  monday=dt.date(2026,11,23)
  for stamp,expected in [('2026-11-27T18:59:59',[]),('2026-11-27T19:00:00',[monday]),('2026-11-28T09:00:00',[monday])]:
   self.assertEqual(t.due_weeks(monday,dt.datetime.fromisoformat(stamp).replace(tzinfo=t.IST),lambda y:set()),expected)
 def test_friday_holiday_and_two_closures(self):
  monday=dt.date(2026,11,23);friday=monday+dt.timedelta(days=4)
  self.assertEqual(t.weekly_due_at(monday,{friday}).isoformat(),'2026-11-26T19:00:00+05:30')
  self.assertEqual(t.weekly_due_at(monday,{friday},[friday-dt.timedelta(days=1)]).day,25)
  self.assertEqual(t.due_weeks(monday,dt.datetime(2026,11,26,19,tzinfo=t.IST),lambda y:{friday}),[monday])
 def test_cross_year_calendars_and_leap_month(self):
  calls=[]
  def calendar(year):calls.append(year);return {dt.date(2027,1,1)}
  self.assertEqual(t.due_weeks('2026-12-28',dt.datetime(2026,12,31,19,tzinfo=t.IST),calendar),[dt.date(2026,12,28)])
  self.assertEqual(set(calls),{2026,2027})
  self.assertEqual(t.month_due_at(dt.date(2028,2,1)),dt.datetime(2028,2,29,19,tzinfo=t.IST))
 def test_weekend_month_end_and_identical_nifty_monthly_gate(self):
  before=dt.datetime(2026,10,31,18,59,tzinfo=t.IST);after=before.replace(hour=19,minute=0)
  self.assertEqual(m.due_months('2026-10',before),[])
  self.assertEqual(m.due_months('2026-10',after),[dt.date(2026,10,1)])
  self.assertEqual(n.pending_periods('monthly',n.DEFAULT_CONFIG,after),m.due_months('2026-10',after))
 def test_nifty_and_fo_weekly_gate_agree(self):
  now=dt.datetime(2026,11,12,19,tzinfo=t.IST);holiday={dt.date(2026,11,13)}
  with patch.object(n.nse,'trading_holidays',return_value=(holiday,{})):
   self.assertEqual(n.pending_periods('weekly',n.DEFAULT_CONFIG,now),t.due_weeks('2026-11-09',now,lambda year:holiday))
 def test_weekly_cli_accepts_closing_evening_and_rejects_early_run(self):
  real_datetime=dt.datetime
  class ReachedPrepare(Exception):pass
  for stamp,holiday,allowed in [('2026-11-27T19:00:00',set(),True),('2026-11-27T18:59:00',set(),False),('2026-11-26T19:00:00',{dt.date(2026,11,27)},True)]:
   class Clock(real_datetime):
    @classmethod
    def now(cls,tz=None):return real_datetime.fromisoformat(stamp).replace(tzinfo=t.IST)
   with patch.object(sys,'argv',['update_weekly_ohlc.py','--week-start','2026-11-23','--auto-holidays']),patch.object(u.dt,'datetime',Clock),patch.object(u,'trading_holidays',return_value=(holiday,{})),patch.object(u,'prepare',side_effect=ReachedPrepare):
    with self.assertRaises(ReachedPrepare if allowed else SystemExit):u.main()

if __name__=='__main__':unittest.main(verbosity=2)
