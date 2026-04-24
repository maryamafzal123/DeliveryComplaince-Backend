def is_email(value: str) -> bool:
    at = value.find("@")
    dot = value.rfind(".")
    return at != -1 and dot != -1 and dot > at