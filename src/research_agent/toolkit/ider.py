
from uuid import uuid4


def generate_id(prefix: str | None = None) -> str:
    identifier = str(uuid4())

    if prefix:
        return f"{prefix}_{identifier}"

    return identifier
