from typing import Protocol


class VerifiedSourceReader(Protocol):
    """Port for reading verified source domains."""

    def list_verified_domains(self) -> set[str]:
        """Return the domains of all verified sources."""
        ...
