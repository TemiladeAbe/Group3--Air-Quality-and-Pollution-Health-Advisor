from datetime import datetime


class ValidationError(ValueError):
    """Raised when user-provided input is invalid."""


def parse_datetime(value: str) -> datetime:
    """Parse a date in YYYY-MM-DD format."""
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(
            f"Invalid date '{value}'. Use YYYY-MM-DD."
        ) from exc