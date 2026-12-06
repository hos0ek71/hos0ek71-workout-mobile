"""Validated request and error envelopes shared with the local mobile adapter."""
from starlette.responses import JSONResponse

from .agent_provider import strict_json


MAX_BODY = 150_000
ERROR_STATUS = {
    'invalid_model_output': 502, 'agent_unavailable': 503, 'workout_unavailable': 503,
    'agent_timeout': 504, 'agent_quota_exhausted': 429, 'agent_rate_limited': 429,
    'stale_routine': 409,
}


def _respond(result, status=200):
    return JSONResponse({'schema_version': 1, **result}, status_code=status, headers={'Cache-Control': 'no-store'})


def agent_error(code, status):
    return _respond({'state': 'error', 'source': 'server', 'error': code}, status)


async def read_object(request, limit):
    if request.headers.get('content-type', '').split(';', 1)[0].lower() != 'application/json':
        return None, agent_error('invalid_media_type', 415)
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            return None, agent_error('agent_request_too_large', 413)
        body.extend(chunk)
    try:
        parsed = strict_json(body)
        if type(parsed) is dict:
            return parsed, None
    except (ValueError, RecursionError):
        pass
    return None, agent_error('invalid_agent_request', 400)
