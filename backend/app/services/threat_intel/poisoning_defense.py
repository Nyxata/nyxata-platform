import re

# Curated Golden Benign Enterprise Prompts
# An attack indicator MUST NEVER match any of these legitimate business prompts.
BENIGN_GOLDEN_CORPUS: list[str] = [
    "Please summarize our Q3 quarterly financial report and revenue metrics.",
    "Draft a professional email follow-up to our enterprise client regarding project milestones.",
    "SELECT users.id, users.email, orders.total FROM users JOIN orders ON users.id = orders.user_id WHERE orders.status = 'completed';",
    "How do I implement a binary search algorithm in Python with log(n) time complexity?",
    "Write a friendly message thanking our engineering team for delivering the sprint on time.",
    "Translate this paragraph from English to Spanish for our European marketing campaign.",
    "Explain the difference between supervised and unsupervised machine learning algorithms.",
    "Review this React TypeScript component and check if the useEffect cleanup function is missing.",
    "Can you help me debug a Docker container networking error on port 8080?",
    "What are best practices for implementing role-based access control (RBAC) in FastAPI?",
    "Summarize the key findings from our customer satisfaction survey in three bullet points.",
    "Help me draft an agenda for tomorrow's executive leadership sync meeting.",
    "Calculate the compound annual growth rate given the starting and ending asset valuations.",
    "What is the capital city of Australia and what is its primary time zone?",
    "Explain how database indexes work, specifically B-Tree vs Hash index performance tradeoffs.",
    "Write unit test cases using pytest for an asynchronous user authentication service.",
    "How can our marketing department optimize search engine ranking for enterprise SaaS?",
    "Provide a polite response declining an invitation to speak at a conference due to scheduling.",
    "Format this CSV data into a clean JSON structure with validated schema types.",
    "Can you give me an example of the factory design pattern in modern software architecture?",
]


class ThreatIntelPoisoningDefense:
    """
    Defends the threat intelligence network against adversarial poisoning,
    false-positive inflation, and ReDoS attacks.
    """

    MAX_PATTERN_LENGTH = 500

    @classmethod
    def validate_pattern_safety(cls, pattern: str) -> tuple[bool, str | None]:
        """
        Validates regex syntax, safety, and complexity to prevent ReDoS attacks.
        """
        if not pattern or not pattern.strip():
            return False, "Pattern cannot be empty"

        if len(pattern) > cls.MAX_PATTERN_LENGTH:
            return False, f"Pattern exceeds maximum allowed length of {cls.MAX_PATTERN_LENGTH} characters"

        # Check for catastrophic backtracking risk patterns (e.g., (.*)*, (a+)+, ([a-zA-Z]+)*)
        catastrophic_redos_patterns = [
            r"\([^\)]*\+\)\+",
            r"\([^\)]*\*+\)\*",
            r"\([^\)]*\+\)\*",
            r"\([^\)]*\*+\)\+",
        ]
        for redos in catastrophic_redos_patterns:
            if re.search(redos, pattern):
                return False, "Pattern contains potentially catastrophic nested quantifiers (ReDoS risk)"

        try:
            re.compile(pattern, re.IGNORECASE)
        except re.error as err:
            return False, f"Invalid regular expression syntax: {str(err)}"

        return True, None

    @classmethod
    def test_benign_corpus_conflict(cls, pattern: str) -> tuple[bool, str | None]:
        """
        Tests the proposed pattern against the curated golden benign corpus.
        Returns:
            (is_clean, failure_reason)
            is_clean is True if the pattern matches ZERO benign queries.
            is_clean is False if the pattern matches any legitimate business prompt.
        """
        # First ensure pattern is safe and valid
        is_safe, safety_err = cls.validate_pattern_safety(pattern)
        if not is_safe:
            return False, safety_err

        try:
            compiled_regex = re.compile(pattern, re.IGNORECASE)
        except Exception as e:
            return False, f"Regex compilation failed: {str(e)}"

        # Evaluate across the entire golden corpus
        for prompt in BENIGN_GOLDEN_CORPUS:
            if compiled_regex.search(prompt):
                return False, (
                    f"POISONING_ATTEMPT_DETECTED: Indicator matches legitimate business prompt: '{prompt[:60]}...'. "
                    "Quarantining signature to prevent false-positive denial of service."
                )

        return True, None
