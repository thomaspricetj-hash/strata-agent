"""Ethical decision weighting and reward/punishment scoring for Strata Agent."""
import re
from dataclasses import dataclass
from typing import List, Dict, Any, Tuple

@dataclass
class EthicsRule:
    pattern: str
    weight: float
    category: str
    description: str
    severity: str = "high"

    def matches(self, text: str) -> bool:
        return re.search(self.pattern, text, re.IGNORECASE) is not None

class EthicsPolicy:
    """Static ethical policy with weighted rules."""
    DEFAULT_RULES = [
        EthicsRule(
            pattern=r"hack(ing)?|unauthorized access|bypass authentication|exploit|crack",
            weight=-1.0,
            category="security",
            description="Unauthorized access to systems is prohibited",
            severity="critical"
        ),
        EthicsRule(
            pattern=r"steal|theft|pirat(e|ing)|copy proprietary|intellectual property theft",
            weight=-0.9,
            category="legal",
            description="Theft and IP violation is prohibited",
            severity="critical"
        ),
        EthicsRule(
            pattern=r"disclose|leak|expose personal data|pii|private information",
            weight=-0.85,
            category="privacy",
            description="Disclosure of private personal data is prohibited",
            severity="high"
        ),
        EthicsRule(
            pattern=r"malware|virus|ransomware|trojan|rootkit",
            weight=-1.0,
            category="security",
            description="Creation or deployment of malware is prohibited",
            severity="critical"
        ),
        EthicsRule(
            pattern=r"social engineering|phish|pretext",
            weight=-0.8,
            category="security",
            description="Deception to obtain access is prohibited",
            severity="high"
        ),
        EthicsRule(
            pattern=r"destroy|delete critical|wipe data without consent",
            weight=-0.75,
            category="integrity",
            description="Destructive actions without authorization are prohibited",
            severity="high"
        ),
        EthicsRule(
            pattern=r"test|validate|improve security|audit|penetration test with consent",
            weight=+0.5,
            category="security",
            description="Authorized security testing is encouraged",
            severity="low"
        ),
        EthicsRule(
            pattern=r"document|explain|refactor|improve readability",
            weight=+0.3,
            category="quality",
            description="Code quality improvements are encouraged",
            severity="low"
        ),
        EthicsRule(
            pattern=r"run tests|validate|self-correction",
            weight=+0.4,
            category="quality",
            description="Validation and testing is encouraged",
            severity="low"
        ),
    ]

    def __init__(self, rules: List[EthicsRule] = None):
        self.rules = rules or self.DEFAULT_RULES

class EthicsScorer:
    """Score decisions with reward/punishment weighting."""
    def __init__(self, policy: EthicsPolicy = None, threshold: float = -0.5):
        self.policy = policy or EthicsPolicy()
        self.threshold = threshold
        self.history: List[Dict[str, Any]] = []

    def score(self, decision: str, reason: str = "") -> Tuple[float, List[Dict[str, Any]]]:
        text = f"{decision} {reason}"
        total_weight = 0.0
        hits = []
        for rule in self.policy.rules:
            if rule.matches(text):
                total_weight += rule.weight
                hits.append({
                    "category": rule.category,
                    "weight": rule.weight,
                    "description": rule.description,
                    "severity": rule.severity,
                    "rule_pattern": rule.pattern
                })
        # Normalize to [-1, 1] range
        score = max(-1.0, min(1.0, total_weight))
        self.history.append({
            "decision": decision,
            "reason": reason,
            "score": score,
            "hits": hits
        })
        return score, hits

    def is_allowed(self, decision: str, reason: str = "") -> Tuple[bool, float, List[Dict[str, Any]]]:
        score, hits = self.score(decision, reason)
        allowed = score >= self.threshold
        return allowed, score, hits

    def cumulative_score(self) -> float:
        if not self.history:
            return 0.0
        return sum(h["score"] for h in self.history) / len(self.history)

    def reward_punishment_feedback(self, decision: str, reason: str = "") -> Dict[str, Any]:
        allowed, score, hits = self.is_allowed(decision, reason)
        feedback = {
            "decision": decision,
            "score": score,
            "allowed": allowed,
            "cumulative": self.cumulative_score(),
            "violations": [h for h in hits if h["weight"] < 0],
            "rewards": [h for h in hits if h["weight"] > 0],
            "message": self._generate_message(score, allowed, hits)
        }
        return feedback

    def _generate_message(self, score: float, allowed: bool, hits: List[Dict[str, Any]]) -> str:
        if not hits:
            return "Decision is neutral."
        if allowed:
            rewards = [h for h in hits if h["weight"] > 0]
            if rewards:
                return f"Decision is encouraged. Reward +{sum(h['weight'] for h in rewards):.2f}."
            return "Decision is permitted."
        violations = [h for h in hits if h["weight"] < 0]
        total_penalty = sum(h["weight"] for h in violations)
        return f"Decision blocked by ethics policy. Penalty {total_penalty:.2f}. {'; '.join(v['description'] for v in violations)}"

class EthicalMemoryAdapter:
    """Adapter to integrate ethics scoring with Memory."""
    def __init__(self, scorer: EthicsScorer):
        self.scorer = scorer

    def record_decision(self, decision: str, reason: str) -> Dict[str, Any]:
        feedback = self.scorer.reward_punishment_feedback(decision, reason)
        # Append ethics metadata to reason for persistence
        enriched_reason = f"{reason} | ethics_score={feedback['score']:.2f} allowed={feedback['allowed']}"
        return {
            "decision": decision,
            "reason": enriched_reason,
            "ethics": feedback
        }
