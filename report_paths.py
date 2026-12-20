"""Shared, locale-independent report names and calendar-month output folders."""
import datetime as dt
from pathlib import Path

MONTHS=('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')

def month_folder(output_root,period_start):
    return Path(output_root)/f'{period_start.year:04d}-{period_start.month:02d}'

def period_label(start):
    end=start+dt.timedelta(days=4);a=MONTHS[start.month-1];b=MONTHS[end.month-1]
    if start.year!=end.year:return f'{a}{start.day}-{start.year%100:02d}-{b}{end.day}-{end.year%100:02d}'
    if start.month!=end.month:return f'{a}{start.day}-{b}{end.day}-{start.year%100:02d}'
    return f'{a}{start.day}-{end.day}-{start.year%100:02d}'

def weekly_filename(start,universe='FO'):
    return f'Weekly {universe} {period_label(start)}.xlsx'

def monthly_filename(start,universe='FO'):
    month=MONTHS[start.month-1]
    label=f'{month.upper()} {start.year%100:02d}' if universe=='FO' else f'{month}{start.year%100:02d}'
    return f'Monthly {universe} {label}.xlsx'

def weekly_path(root,start,output_root=None):
    return month_folder(output_root or Path(root)/'outputs',start)/weekly_filename(start)

def monthly_path(root,start):
    return month_folder(Path(root)/'outputs',start)/monthly_filename(start)

def daily_path(root,monday):
    return month_folder(Path(root)/'outputs',monday)/f'Daily FO {period_label(monday)}.xlsx'
