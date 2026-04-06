from typing import Optional


def parse_int(name: str, value: str, minimum: Optional[int] = None) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if minimum is not None and parsed < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return parsed


def parse_optional_float(name: str, value: str) -> Optional[float]:
    clean = value.strip()
    if not clean:
        return None
    try:
        parsed = float(clean)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if parsed <= 0:
        raise ValueError(f"{name} must be > 0")
    return parsed


def required_text(name: str, value: str) -> str:
    clean = value.strip()
    if not clean:
        raise ValueError(f"{name} is required")
    return clean
