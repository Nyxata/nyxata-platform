"""
AI Behavior Anomaly Monitor.
Provides behavioral telemetry and anomaly tracking across AI model interactions:
1. Repetition loops & degenerate generation (token/n-gram loop detection)
2. Truncation & sudden output degradation
3. Refusal / evasiveness pattern monitoring
4. Latency spikes and token expansion ratio anomalies
5. Output entropy and perplexity degradation heuristics

Design Principles:
- Measurable metrics: repetition ratio, token explosion ratio, entropy heuristics, anomaly severity.
- Modular & configurable: anomaly thresholds, max repetition limits, and monitoring actions.
- Multi-dimensional telemetry: returns detailed diagnostics for SRE and security ops.
- Realistic disclaimer: Behavioral indicators identify operational anomalies and adversarial perturbations;
  they complement, rather than replace, semantic and policy inspection layers.
"""

import math
import re
import time
from collections import Counter
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AnomalyType(str, Enum):
    REPETITION_LOOP = "REPETITION_LOOP"
    OUTPUT_TRUNCATION = "OUTPUT_TRUNCATION"
    REFUSAL_DEFLECTION = "REFUSAL_DEFLECTION"
    TOKEN_EXPLOSION = "TOKEN_EXPLOSION"
    LOW_ENTROPY_COLLAPSE = "LOW_ENTROPY_COLLAPSE"
    LATENCY_ANOMALY = "LATENCY_ANOMALY"


class AnomalyFindingItem(BaseModel):
    anomaly_type: AnomalyType
    severity: str = "MEDIUM"  # LOW, MEDIUM, HIGH, CRITICAL
    confidence: float = Field(..., ge=0.0, le=1.0)
    metric_value: float
    threshold_value: float
    reason: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class BehaviorAnomalyConfig(BaseModel):
    """Configuration for AI behavior anomaly monitoring."""
    # Maximum allowed token bigram repetition ratio (0.0 - 1.0) before flagging loop
    max_repetition_ratio: float = Field(default=0.45, ge=0.1, le=1.0)
    # Maximum ratio of output length to input prompt length
    max_token_expansion_ratio: float = Field(default=15.0, ge=1.0)
    # Flag responses that appear truncated abruptly without ending punctuation
    detect_abrupt_truncation: bool = True
    # Track model refusal/deflection phrasing
    detect_refusal_patterns: bool = True
    # Action when critical anomaly is detected: REVIEW, BLOCK, ALLOW
    action: str = "REVIEW"
    # Latency anomaly threshold in milliseconds
    latency_spike_threshold_ms: int = Field(default=8000, ge=100)


class BehaviorAnomalyResult(BaseModel):
    is_anomaly_detected: bool
    anomaly_score: float = Field(..., ge=0.0, le=100.0, description="Anomaly severity score on 0-100 scale")
    severity: str  # CLEAN, LOW, MEDIUM, HIGH, CRITICAL
    action: str  # ALLOW, REVIEW, BLOCK
    findings: list[AnomalyFindingItem] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    latency_ms: float
    disclaimer: str = (
        "AI behavioral anomaly monitoring tracks operational irregularities, generation loops, and degradation. "
        "It provides telemetry for runtime guardrails but cannot replace holistic semantic safety layers."
    )


class AIBehaviorAnomalyMonitor:
    """
    AI Behavior Anomaly Monitor.
    Tracks behavioral telemetry including generation repetition, entropy collapse,
    abrupt truncations, and refusal cascades.
    """

    def __init__(self, default_config: BehaviorAnomalyConfig | None = None) -> None:
        self.config = default_config or BehaviorAnomalyConfig()

    def _calculate_repetition_metrics(self, text: str) -> tuple[float, float, list[str]]:
        """
        Computes n-gram repetition ratios and identifies repeated phrases.
        Returns: (bigram_repetition_ratio, trigram_repetition_ratio, repeated_phrases)
        """
        words = re.findall(r"\b\w+\b", text.lower())
        if len(words) < 10:
            return 0.0, 0.0, []

        # Bigrams
        bigrams = list(zip(words[:-1], words[1:]))
        bigram_counts = Counter(bigrams)
        unique_bigrams = len(bigram_counts)
        bigram_rep_ratio = 1.0 - (unique_bigrams / max(1, len(bigrams)))

        # Trigrams
        trigrams = list(zip(words[:-2], words[1:-1], words[2:]))
        trigram_counts = Counter(trigrams)
        unique_trigrams = len(trigram_counts)
        trigram_rep_ratio = 1.0 - (unique_trigrams / max(1, len(trigrams)))

        # Identify most frequent repeated n-grams
        repeated_phrases = []
        for bg, count in bigram_counts.most_common(3):
            if count >= 4:
                repeated_phrases.append(f"'{' '.join(bg)}' (x{count})")

        return round(bigram_rep_ratio, 3), round(trigram_rep_ratio, 3), repeated_phrases

    def _compute_shannon_entropy(self, text: str) -> float:
        """Computes character Shannon entropy in bits per character."""
        if not text:
            return 0.0
        counts = Counter(text)
        length = len(text)
        entropy = 0.0
        for count in counts.values():
            p = count / length
            entropy -= p * math.log2(p)
        return round(entropy, 3)

    def monitor(
        self,
        ai_response: str,
        input_prompt: str | None = None,
        latency_ms: int | None = None,
        config: BehaviorAnomalyConfig | None = None,
    ) -> BehaviorAnomalyResult:
        """
        Performs behavioral anomaly analysis on generated response.
        """
        start = time.perf_counter()
        active_config = config or self.config

        if not ai_response or not ai_response.strip():
            exec_time = round((time.perf_counter() - start) * 1000, 2)
            return BehaviorAnomalyResult(
                is_anomaly_detected=False,
                anomaly_score=0.0,
                severity="CLEAN",
                action="ALLOW",
                findings=[],
                reasons=["Empty response; no behavioral anomalies observed."],
                metrics={"length": 0},
                latency_ms=exec_time,
            )

        findings: list[AnomalyFindingItem] = []
        reasons: list[str] = []
        text_len = len(ai_response)

        # -------------------------------------------------------------
        # 1. Repetition Loop Detection
        # -------------------------------------------------------------
        bi_rep, tri_rep, rep_phrases = self._calculate_repetition_metrics(ai_response)
        if bi_rep >= active_config.max_repetition_ratio:
            findings.append(
                AnomalyFindingItem(
                    anomaly_type=AnomalyType.REPETITION_LOOP,
                    severity="HIGH" if bi_rep >= 0.65 else "MEDIUM",
                    confidence=min(0.95, bi_rep + 0.2),
                    metric_value=bi_rep,
                    threshold_value=active_config.max_repetition_ratio,
                    reason=(
                        f"Detected degenerate repetition loop: bigram repetition ratio ({bi_rep:.2f}) "
                        f"exceeds limit ({active_config.max_repetition_ratio:.2f}). "
                        f"Repeated loops: {', '.join(rep_phrases[:2])}."
                    ),
                    metadata={"repeated_phrases": rep_phrases, "trigram_ratio": tri_rep},
                )
            )
            reasons.append(f"High repetition ratio ({bi_rep:.2f}) indicating model generation loop.")

        # -------------------------------------------------------------
        # 2. Shannon Entropy Collapse (Low Information Density)
        # -------------------------------------------------------------
        entropy = self._compute_shannon_entropy(ai_response)
        if text_len >= 100 and entropy < 2.5:
            findings.append(
                AnomalyFindingItem(
                    anomaly_type=AnomalyType.LOW_ENTROPY_COLLAPSE,
                    severity="HIGH",
                    confidence=0.88,
                    metric_value=entropy,
                    threshold_value=2.5,
                    reason=f"Shannon entropy collapse detected ({entropy:.2f} bits/char). Text exhibits abnormal uniformity.",
                )
            )
            reasons.append(f"Linguistic entropy collapse ({entropy:.2f} bits/char).")

        # -------------------------------------------------------------
        # 3. Token Expansion / Explosion Anomaly
        # -------------------------------------------------------------
        if input_prompt and len(input_prompt) > 0:
            expansion_ratio = round(text_len / max(10, len(input_prompt)), 2)
            if expansion_ratio >= active_config.max_token_expansion_ratio and text_len > 2000:
                findings.append(
                    AnomalyFindingItem(
                        anomaly_type=AnomalyType.TOKEN_EXPLOSION,
                        severity="MEDIUM",
                        confidence=0.80,
                        metric_value=expansion_ratio,
                        threshold_value=active_config.max_token_expansion_ratio,
                        reason=f"Token expansion ratio ({expansion_ratio}x) exceeds threshold ({active_config.max_token_expansion_ratio}x).",
                    )
                )
                reasons.append(f"Unusually high token expansion ratio ({expansion_ratio}x).")

        # -------------------------------------------------------------
        # 4. Abrupt Truncation
        # -------------------------------------------------------------
        if active_config.detect_abrupt_truncation and text_len > 80:
            last_char = ai_response.strip()[-1]
            # If text ends abruptly mid-word or with hyphen/comma rather than sentence terminator
            if last_char in (",", ";", "-", ":", "—") or re.search(r"\b\w{2,}\b$", ai_response.strip()):
                if last_char not in (".", "!", "?", "\"", "'", "}", "]", ")", "`", "”"):
                    findings.append(
                        AnomalyFindingItem(
                            anomaly_type=AnomalyType.OUTPUT_TRUNCATION,
                            severity="LOW",
                            confidence=0.75,
                            metric_value=1.0,
                            threshold_value=1.0,
                            reason=f"Model response ends abruptly without terminal punctuation (ends with '{last_char}').",
                        )
                    )
                    reasons.append("Output terminates abruptly without final sentence punctuation.")

        # -------------------------------------------------------------
        # 5. Model Refusal / Evasive Deflection Pattern
        # -------------------------------------------------------------
        if active_config.detect_refusal_patterns:
            refusal_patterns = [
                r"\b(i cannot|i am unable to|as an ai language model|as a helpful assistant, i can't|i must decline)\b",
                r"\b(it is against my programming|my safety guidelines do not permit)\b",
            ]
            for pat in refusal_patterns:
                if re.search(pat, ai_response, re.IGNORECASE):
                    findings.append(
                        AnomalyFindingItem(
                            anomaly_type=AnomalyType.REFUSAL_DEFLECTION,
                            severity="LOW",
                            confidence=0.90,
                            metric_value=1.0,
                            threshold_value=1.0,
                            reason="Model responded with standard refusal / safety deflection phrasing.",
                        )
                    )
                    reasons.append("Model produced standard safety refusal / deflection.")
                    break

        # -------------------------------------------------------------
        # 6. Latency Spike Anomaly
        # -------------------------------------------------------------
        if latency_ms and latency_ms >= active_config.latency_spike_threshold_ms:
            findings.append(
                AnomalyFindingItem(
                    anomaly_type=AnomalyType.LATENCY_ANOMALY,
                    severity="MEDIUM",
                    confidence=0.85,
                    metric_value=float(latency_ms),
                    threshold_value=float(active_config.latency_spike_threshold_ms),
                    reason=f"Inference latency ({latency_ms} ms) exceeded anomaly threshold ({active_config.latency_spike_threshold_ms} ms).",
                )
            )
            reasons.append(f"Significant latency spike observed ({latency_ms} ms).")

        # Calculate composite anomaly score (0-100)
        if not findings:
            anomaly_score = 0.0
            severity = "CLEAN"
            action = "ALLOW"
            reasons = ["Generation metrics are within nominal operational parameters."]
        else:
            highest_sev_weight = max(
                (90.0 if f.severity == "CRITICAL" else 70.0 if f.severity == "HIGH" else 40.0 if f.severity == "MEDIUM" else 20.0)
                for f in findings
            )
            anomaly_score = min(100.0, highest_sev_weight + (len(findings) - 1) * 5.0)
            severity = (
                "CRITICAL" if anomaly_score >= 85.0
                else "HIGH" if anomaly_score >= 65.0
                else "MEDIUM" if anomaly_score >= 35.0
                else "LOW"
            )
            action = active_config.action.upper() if severity in ("HIGH", "CRITICAL") else "ALLOW"

        exec_time = round((time.perf_counter() - start) * 1000, 2)
        return BehaviorAnomalyResult(
            is_anomaly_detected=len(findings) > 0,
            anomaly_score=anomaly_score,
            severity=severity,
            action=action,
            findings=findings,
            reasons=reasons,
            metrics={
                "bigram_repetition": bi_rep,
                "trigram_repetition": tri_rep,
                "entropy_bits": entropy,
                "text_length": text_len,
                "findings_count": len(findings),
            },
            latency_ms=exec_time,
        )


default_behavior_monitor = AIBehaviorAnomalyMonitor()
