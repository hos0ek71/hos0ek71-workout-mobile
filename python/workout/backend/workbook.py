"""Numeric validation shared by record and routine contracts."""
from decimal import Decimal, InvalidOperation


class Blocked(ValueError): pass

def num(v):
    try: d=Decimal(str(v))
    except (InvalidOperation, ValueError): raise Blocked('중량 형식 오류')
    if not d.is_finite() or d<0 or d>100000: raise Blocked('중량 범위 오류')
    return format(d.normalize(),'f')
