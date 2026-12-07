"""Synthetic AI-04 recommendation mode. The HTTP product path does not construct this pipeline."""
import asyncio
import json
import os
from time import monotonic

from langchain_core.prompts import ChatPromptTemplate
from langsmith import tracing_context

from .agent_provider import CloudflareTransport, MODEL, ProviderError
from .routine_review_analysis import analyze
from .routine_review_ai04_projection import project
from .routine_review_ai04_validation import InvalidRecommendation, resolve


SYSTEM = """너는 건강한 성인을 위한 합성 운동 루틴 점검을 돕는다. goal, priority와 여섯 축의
측정값·표본·기간·단위, 연구의 적용 조건·한계에 근거하여 한국어로 독립적인 개선안을 생성한다.
목표와 근거가 유지에 부합하면 변경하지 않아도 된다. 부위별 직접/보조 세트와 운동일/계획 세션을
구분한다. 서로 다른 기구와 단위의 추세를 합치지 않는다. 실제 순서나 휴식, 피로의 원인을
추정해 사실로 쓰지 않는다. 데이터가 부족하면 해당 항목의 판단을 보류한다.
도구를 호출하지 않고 keep,directions,defer,changes 배열만 있는 JSON 객체 하나를 작성한다.
keep/directions/defer 항목은 reason,uncertainty,facts,science 필드를 가진다. 근거 없는 보류에서만
facts,science가 비어도 된다. 다른 항목에는 요청에 제공된 사실과 연구를 인용한다.
facts는 id,value,unit을 원본과 일치시킨다. science에는 제공된 카드 최상위 evidence_id만 쓴다.
SCI-CTX-로 시작하는 배경 문헌은 유지·개선 방향·판단 보류의 이유에 개별 인용할 수 있다.
선택 가능한 변경에는 기존에 그 변경을 뒷받침하는 문헌도 인용한다. 미기록 RIR·RPE를 추정하지 않는다.
context_sources의 개별 논문과 주 연구를 구별하고 보조 문헌의 수치나 결과를 주 연구가 보고했다고 쓰지 않는다.
changes의 각 항목은 고유 key, target(별칭), kind, after, priority(중복 없는 양의 정수),
facts,science,reason,uncertainty,requires(선행 key 목록)를 갖는다. before는 서버에서 구한다.
sets,reps(하한·상한 쌍),rest_seconds,position만 선택 변경에 넣는다. 관련 대상 자신의 사실을 인용한다.
facts의 observed는 기록, planned는 계획, derived는 서버가 계산·분류한 지표다.
과부하 축의 samples는 각 구간의 기록 횟수 합계이고 eligible_samples는 단위·시점·기록 조건이 맞는
횟수다. 기구의 comparable은 모든 구간에 실제 비교값(comparison_fact)이 있다는 뜻이고 partial은
일부에만 있다는 뜻이다. progression 축의 comparable은 한 구간 이상에 비교값이 있다는 뜻이다.
targets 축에서는 모든 기구에 비교값이 있는 종목이 하나 이상이면 comparable이다. 공유 목표를
검토할 때는 변경 대상 종목의 기구별 근거를 확인한다. trend_assessed가 참인 구간에서만 장기 수행 추세가 판정됐다.
운동량 증가에는 관련된 각 기구의 같은 조건 수행 비교값, 현재 목표와 최근 직접 세트, 적용 가능한
볼륨 연구를 인용한다. 표본 수만으로 수행의 변화를 판단하지 않는다. 직접·간접 연구의 적용 범위를
구별하고 간접 적용에는 한계를 명시한다. 네가 제안한 개인 설정값을 연구가 입증한 최적값으로 쓰지 않는다. 종목 추가·삭제·교체·주간 배치는 directions에서만 논의한다. 원인·수치를 만들지 말고
구체적인 사실 값과 문헌은 인용으로 표현한다. 짧게 작성하고 변경이 없으면 changes는 빈 목록이다."""


def recommendation_mode():
    flags = tuple(os.getenv('WORKOUT_REVIEW_' + name + '_RECOMMENDATIONS', default)
                  for name, default in (('PYTHON', 'off'), ('GEMMA', 'on')))
    if flags == ('on', 'on'):
        raise ValueError('conflicting_recommendation_modes')
    modes = {('off', 'off'): 'analysis', ('on', 'off'): 'python', ('off', 'on'): 'gemma'}
    if flags not in modes:
        raise ValueError('invalid_recommendation_mode')
    return modes[flags]


def envelope(report, source, status, error=None):
    return {**report, 'source': 'model' if source.startswith('gemma_') else 'local',
            'recommendation': {'source': source, 'status': status, 'error_code': error}}


def model_request(projection):
    """Build the exact provider request used for inference and offline experiment sealing."""
    template = ChatPromptTemplate.from_messages([('system', SYSTEM), ('human', '{evidence}')])
    messages = template.format_messages(evidence=json.dumps(projection.model, ensure_ascii=False,
                                                             sort_keys=True, separators=(',', ':'), allow_nan=False))
    return {'model': MODEL, 'temperature': 0, 'max_tokens': 512, 'stream': False,
            'chat_template_kwargs': {'enable_thinking': False}, 'response_format': {'type': 'json_object'},
            'messages': [{'role': role, 'content': msg.content}
                         for role, msg in zip(('system', 'user'), messages)]}


async def _evaluate(case, transport, mode, live, deadline):
    if mode not in ('gemma', 'python', 'analysis'):
        raise ValueError('invalid_recommendation_mode')
    if live and mode != 'gemma':
        raise ValueError('invalid_synthetic_transport')
    if mode == 'gemma' and live != isinstance(transport, CloudflareTransport):
        raise ValueError('invalid_synthetic_transport')
    if live:
        # A development fixture ID (or an arbitrary dict) cannot authorize an actual invocation.
        from .routine_review_holdout import check_live_transport, resolve_registered
        snapshot, profile = resolve_registered(case)
        check_live_transport(case, transport)
    else:
        from .routine_review_synthesis import _fixture
        snapshot, profile = _fixture(case)
    with tracing_context(enabled=False):
        report = analyze(snapshot, profile, recommend=mode == 'python')
        report.update(goal=profile['goal'], priority=profile['priority'], science_evidence=[])
        if mode == 'analysis':
            return envelope(report, 'none', 'analysis_only')
        if mode == 'python':
            return envelope(report, 'python', 'recommended' if report['candidates'] else 'no_change')

        source = 'gemma_live' if live else 'gemma_mock'
        projection = project(snapshot, profile, report)
        body = model_request(projection)
        try:
            remaining = min(5, deadline - monotonic())
            if remaining <= 0:
                raise asyncio.TimeoutError
            completion = await asyncio.wait_for(transport.complete(body, remaining), remaining)
            status, checked = resolve(completion, projection, report)
            if monotonic() > deadline:
                raise asyncio.TimeoutError
            return envelope(checked, source, status)
        except asyncio.TimeoutError:
            return envelope(report, source, 'model_error', 'model_timeout')
        except ProviderError as exc:
            if exc.code == 'invalid_model_output':
                return envelope(report, source, 'validation_error', 'invalid_json')
            code = {'agent_quota_exhausted': 'model_quota', 'agent_rate_limited': 'model_rate_limited',
                    'agent_timeout': 'model_timeout'}.get(exc.code, 'model_unavailable')
            return envelope(report, source, 'model_error', code)
        except InvalidRecommendation as exc:
            category = 'model_error' if exc.code == 'model_truncated' else 'validation_error'
            return envelope(report, source, category, exc.code)
