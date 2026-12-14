from dataclasses import dataclass
from typing import Protocol, TypeVar

from pydantic import BaseModel


T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class GenerationResult:
    text: str
    usage: TokenUsage | None = None


class LanguageModel(Protocol):
    def generate_structured(
        self,
        prompt: str,
        schema: type[T],
    ) -> T:
        ...

    def generate(self, prompt: str) -> GenerationResult:
        ...
