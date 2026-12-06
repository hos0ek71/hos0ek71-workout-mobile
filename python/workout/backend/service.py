"""Shared Workout input normalization and target calculation."""
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from .workbook import Blocked, num


def today():
    return datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat()


BODYWEIGHT_EXERCISES=('풀업','딥스')

def set_weights(e):
    """Per-set weights of a record; older records hold one weight for every set."""
    return e.get('weights') or [e['weight']]*len(e['reps'])

def goal(e,n,lo,hi):
    if not e or not e['reps'] or all(w is None for w in set_weights(e)): return [{'weight':'','reps':'','unit':None} for _ in range(n)]
    weights=set_weights(e)
    reps=[min(hi,max(lo,x)) for x in e['reps'][:n]]
    while len(reps)<n: reps.append(lo)
    # increase total 1-2 reps at same weight where possible; don't assume available increments or RIR.
    budget=2
    for i in range(n):
        if reps[i]<hi and budget: reps[i]+=1; budget-=1
    return [{'weight':weights[min(i,len(weights)-1)] or '','reps':str(x),'unit':e['unit'],'bodyweight':e['bodyweight']} for i,x in enumerate(reps)]

class Service:
    mixed_weights = True

    def __init__(self, store):
        self.store = store

    def draft(self, id):
        return self.store.read(id)

    def save_draft(self, id, revision, data):
        encoded = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        if len(id) > 100 or len(encoded) > 100000:
            raise Blocked('임시 기록 크기 초과')
        return self.store.save(id, revision, encoded)

    def routine_config(self,routine):
        config=self.routines().get(routine)
        if config is None: raise Blocked(f'루틴을 찾을 수 없습니다: {routine}')
        return config

    def _normalize(self,p,cfg):
        d=date.fromisoformat(p['date']).isoformat(); names={a[0] for a in cfg['exercises']}; seen=set(); records=[]
        for rec in p['records']:
            name=rec['name']
            if name not in names: raise Blocked(f'{name}: 이 루틴에 없는 종목입니다.')
            if name in seen: raise Blocked(f'{name}: 같은 종목이 두 번 들어 있습니다.')
            seen.add(name); sets=rec['sets']; weights=[]; reps=[]; units=set()
            if not 1<=len(sets)<=20: raise Blocked(f'{name}: 세트는 1~20개여야 합니다.')
            for i,s in enumerate(sets,1):
                raw=str(s.get('weight') or '').strip()
                # Bodyweight is decided here from the numbers, not from the editor's per-set flag.
                if raw=='' and name in BODYWEIGHT_EXERCISES: raw='0'
                try: weights.append(num(raw))
                except Blocked: raise Blocked(f'{name} {i}세트: 중량을 0 이상의 숫자로 입력하세요.') from None
                r=str(s.get('reps') or '').strip()
                if not r.isdigit() or not 1<=int(r)<=500: raise Blocked(f'{name} {i}세트: 반복수를 1~500 사이 숫자로 입력하세요.')
                reps.append(int(r)); units.add(s.get('unit') or '')
            if len(units)!=1: raise Blocked(f'{name}: 세트마다 중량 단위가 다릅니다.')
            unit=units.pop()
            if unit not in ('','kg','lb'): raise Blocked(f'{name}: 중량 단위는 kg 또는 lb만 쓸 수 있습니다.')
            uniform=len(set(weights))==1
            if not uniform and not self.mixed_weights: raise Blocked(f'{name}: 세트마다 중량이 달라 원본 엑셀 형식에 저장할 수 없습니다.')
            body=name in BODYWEIGHT_EXERCISES and all(w=='0' for w in weights)
            suffix=' '+unit if unit else ''
            w='맨몸' if body else '중량 '+(weights[0] if uniform else ' / '.join(weights))+suffix
            text=name+'\n'+w+'\n'+str(len(reps))+'세트 · '+' / '.join(map(str,reps))+'회'
            record=dict(name=name,text=text,weight=weights[0] if uniform else None,reps=reps,unit=unit,bodyweight=body)
            if self.mixed_weights: record['weights']=weights
            records.append(record)
        if not records: raise Blocked('완료로 체크한 종목이 없습니다.')
        memo=str(p.get('memo','')).strip()
        if len(memo)>2000: raise Blocked('메모는 2,000자까지 쓸 수 있습니다.')
        return dict(date=d,routine=p['routine'],body=cfg['body'],records=records,memo=memo)
