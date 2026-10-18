import re
import html

class InputValidator:
    """Rigorous server-side input validation and sanitization."""

    EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    ALLOWED_BOARDS = {"CBSE", "ICSE", "State Board", "IB", "Cambridge", "Other"}

    @classmethod
    def sanitize_string(cls, value: str, max_length: int = 500) -> str:
        """Strips leading/trailing whitespace, escapes HTML entities to prevent XSS, and caps length."""
        if not value:
            return ""
        clean = html.escape(str(value).strip())
        return clean[:max_length]

    @classmethod
    def validate_email(cls, email: str) -> tuple[bool, str]:
        """Validates format and length of email address."""
        if not email:
            return False, "Email address is required."
        clean = email.strip()
        if len(clean) > 254:
            return False, "Email address exceeds maximum length."
        if not cls.EMAIL_REGEX.match(clean):
            return False, "Invalid email address format."
        return True, clean.lower()

    @classmethod
    def validate_mark(cls, mark_value, subject_name: str = "Subject") -> tuple[bool, float, str]:
        """Validates that academic marks or percentages are strictly between 0.0 and 100.0."""
        try:
            val = float(mark_value)
        except (ValueError, TypeError):
            return False, 0.0, f"{subject_name} mark must be a valid number."
        
        if val < 0.0 or val > 100.0:
            return False, 0.0, f"{subject_name} mark must be between 0 and 100."
        return True, round(val, 2), ""

    @classmethod
    def validate_board(cls, board: str) -> tuple[bool, str]:
        """Validates school board against approved academic systems."""
        if not board or board.strip() not in cls.ALLOWED_BOARDS:
            return False, f"Board must be one of: {', '.join(sorted(cls.ALLOWED_BOARDS))}"
        return True, board.strip()

    @classmethod
    def validate_rating(cls, rating_val, min_val: int = 1, max_val: int = 5) -> tuple[bool, int]:
        """Validates Likert scale or interest ratings (1 to 5)."""
        try:
            val = int(rating_val)
            if min_val <= val <= max_val:
                return True, val
            return False, min_val
        except (ValueError, TypeError):
            return False, min_val
