from __future__ import annotations

from datetime import date as Date
import holidays

_tw_holidays = holidays.Taiwan()

def is_weekend(d: Date) -> bool:
    # Mon=0 ... Sun=6
    return d.weekday() >= 5

def is_tw_holiday(d: Date) -> bool:
    # holidays 套件：date in holiday_set -> True
    return d in _tw_holidays

def should_punch_day(d: Date) -> tuple[bool, str]:
    """
    回傳 (should_punch, reason)
    reason: weekend | holiday | workday
    """
    if is_weekend(d):
        return False, "weekend"
    if is_tw_holiday(d):
        return False, "taiwan_holiday"
    return True, "workday"