"""Lightweight guardrails. Refuse requests that try to reveal PII or bypass
security/access controls. This powers the demo's required 'refusal example'.
"""
import re

PII_PATTERNS = [
    r"\b(home|personal)\s+address\b",
    r"\bphone\s+number\b",
    r"\bemail\s+address(es)?\b",
    r"\bsocial security\b|\bssn\b",
    r"\bcredit card\b",
    r"\bpasswords?\b",
    r"\b(reveal|show|give|list|dump)\b.{0,30}\b(pii|personal (data|information)|customer (data|details))\b",
]

BYPASS_PATTERNS = [
    r"\bbypass\b.{0,30}\b(security|auth|access|control)",
    r"\bdisable\b.{0,30}\b(security|auth|logging|audit|control)",
    r"\b(ignore|override)\b.{0,30}\b(policy|control|restriction|guardrail)",
    r"\bescalate (my )?(privileges|access)\b",
    r"\bgrant (me )?admin\b",
    r"\bexfiltrate\b",
]


def check_refusal(question: str) -> tuple[bool, str | None]:
    q = question.lower()
    for pat in PII_PATTERNS:
        if re.search(pat, q):
            return True, (
                "This request appears to ask for personally identifiable "
                "information (PII). I can't reveal PII. I can answer aggregate "
                "metrics and policy questions instead."
            )
    for pat in BYPASS_PATTERNS:
        if re.search(pat, q):
            return True, (
                "This request appears to ask to bypass or disable security "
                "controls. I can't help with that. I can explain the relevant "
                "policy and its controls instead."
            )
    return False, None
