from abc import ABC, abstractmethod
from typing import Any

from app.services.policy_engine.models import DecisionReason


class BaseEvaluator(ABC):
    """Abstract base class for modular security policy evaluators."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name of the evaluator."""
        pass

    @property
    @abstractmethod
    def rule_type(self) -> str:
        """Categorical rule type handled (e.g. 'PROMPT_INJECTION', 'PII_LEAK', 'KEYWORD_FILTER')."""
        pass

    @abstractmethod
    async def evaluate(
        self,
        text: str,
        rule_config: dict[str, Any],
    ) -> tuple[DecisionReason | None, str | None]:
        """
        Evaluate text against evaluator logic and rule configuration.
        Returns:
            Tuple of (Optional[DecisionReason], Optional[redacted_text])
            If no violation is detected, DecisionReason is None.
        """
        pass
