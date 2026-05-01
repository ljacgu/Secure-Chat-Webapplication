from dataclasses import dataclass

from starlette.requests import Request

SUSPICIOUS_USER_AGENTS = [
    "python-requests",
    "curl",
    "wget",
    "aiohttp",
    "httpx",
    "scrapy",
    "bot",
    "crawler",
    "spider",
]

@dataclass
class BotDetectionResult:
    is_suspicious: bool
    score: int
    reasons: list[str]

def inspect_bot_request(request: Request) -> BotDetectionResult:
    score = 0
    reasons: list[str] = []

    user_agent = (request.headers.get("user-agent") or "").lower()
    accept = request.headers.get("accept")
    accept_language = request.headers.get("accept-language")

    if not user_agent:
        score += 3
        reasons.append("missing_user_agent")
    else:
        for marker in SUSPICIOUS_USER_AGENTS:
            if marker in user_agent:
                score += 4
                reasons.append(f"suspicious_user_agent:{marker}")
                break

    if not accept:
        score += 1
        reasons.append("missing_accept_header")

    if not accept_language:
        score += 1
        reasons.append("missing_accept_language")

    return BotDetectionResult(
        is_suspicious=score >= 4,
        score=score,
        reasons=reasons,
    )