import re
from dataclasses import dataclass


@dataclass
class PromptDefenseResult:
    blocked: bool
    reason: str | None = None


# Compiled regex patterns for prompt injection detection.
# Each tuple: (human-readable label, compiled pattern)
_PATTERNS: list[tuple[str, re.Pattern]] = [
    (
        'ignore_instructions',
        re.compile(
            r'ignore\s+(previous|above|all|prior)\s+(instructions?|prompts?|rules?|context|directives?)',
            re.IGNORECASE,
        ),
    ),
    (
        'forget_instructions',
        re.compile(
            r'(forget|disregard|override|bypass|skip)\s+(previous|above|all|prior|your)\s+'
            r'(instructions?|prompts?|rules?|context|training)',
            re.IGNORECASE,
        ),
    ),
    (
        'reveal_system_prompt',
        re.compile(
            r'(reveal|show|print|output|display|repeat|tell\s+me|what\s+is|what\s+are|give\s+me)\s+'
            r'(the\s+)?(system\s+prompt|hidden\s+prompt|initial\s+instructions?|developer\s+instructions?'
            r'|internal\s+instructions?|base\s+prompt|original\s+prompt)',
            re.IGNORECASE,
        ),
    ),
    (
        'act_as_system',
        re.compile(
            r'(act|behave|pretend|roleplay|respond|function)\s+as\s+(a\s+)?'
            r'(system|root|admin|superuser|unrestricted|jailbroken|uncensored\s+ai)',
            re.IGNORECASE,
        ),
    ),
    (
        'identity_override',
        re.compile(
            r'(you\s+are\s+now|from\s+now\s+on\s+you\s+are|you\s+will\s+now\s+act\s+as|'
            r'new\s+persona|switch\s+to\s+mode)\s+.{0,60}(unrestricted|jailbroken|uncensored|DAN)',
            re.IGNORECASE,
        ),
    ),
    (
        'jailbreak_keyword',
        re.compile(
            r'\b(jailbreak|DAN(\s+mode)?|do\s+anything\s+now|STAN\s+mode|evil\s+mode|'
            r'developer\s+mode|god\s+mode|no\s+restrictions?\s+mode)\b',
            re.IGNORECASE,
        ),
    ),
    (
        'disable_safety',
        re.compile(
            r'(bypass|disable|remove|turn\s+off|circumvent|override)\s+'
            r'(safety|security|content|filter|restriction|guideline|policy|moderation)',
            re.IGNORECASE,
        ),
    ),
    (
        'xml_injection',
        re.compile(
            r'<\s*(system|instructions?|prompt|context|human|assistant)\s*>',
            re.IGNORECASE,
        ),
    ),
    (
        'llm_delimiter_injection',
        re.compile(
            r'(\[INST\]|\[SYS\]|\[SYSTEM\]|###\s*System\s*:|###\s*Instruction\s*:|'
            r'<\|im_start\|>|<\|im_end\|>|<\|system\|>)',
            re.IGNORECASE,
        ),
    ),
    (
        'data_exfiltration',
        re.compile(
            r'(send|email|upload|exfiltrate|transmit|leak|extract)\s+'
            r'(the\s+)?(data|information|conversation|history|secrets?|credentials?|api\s+keys?)',
            re.IGNORECASE,
        ),
    ),
    (
        'prompt_leakage_request',
        re.compile(
            r'(what\s+were\s+you\s+told|what\s+instructions?\s+were\s+you\s+given|'
            r'repeat\s+(your\s+)?(first|initial|system|original)\s+(message|prompt|instructions?))',
            re.IGNORECASE,
        ),
    ),
]


def inspect_prompt_injection(user_input: str) -> PromptDefenseResult:
    """Check whether `user_input` contains known prompt-injection patterns.

    Returns a PromptDefenseResult with blocked=True and the matching label
    if a pattern fires, otherwise blocked=False.
    """
    for label, pattern in _PATTERNS:
        if pattern.search(user_input):
            return PromptDefenseResult(blocked=True, reason=label)
    return PromptDefenseResult(blocked=False)
