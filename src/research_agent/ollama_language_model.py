
from langchain_ollama import ChatOllama

from research_agent.application.ports.language_model import (
    GenerationResult,
    LanguageModel,
    TokenUsage,
)
from research_agent import config


class OllamaLanguageModel:
    def __init__(self) -> None:
        self._model = ChatOllama(
            model=config.MODEL,
            reasoning=False,
            base_url="http://127.0.0.1:11434",
            client_kwargs={"trust_env": False},
        )

    def generate_structured(
        self,
        prompt: str,
        schema: type,
    ):
        structured_model = self._model.with_structured_output(schema)

        return structured_model.invoke(prompt)

    def generate(self, prompt: str) -> GenerationResult:
        response = self._model.invoke(prompt)

        usage_metadata = response.usage_metadata or {}

        usage = TokenUsage(
            input_tokens=usage_metadata.get("input_tokens"),
            output_tokens=usage_metadata.get("output_tokens"),
        )

        return GenerationResult(
            text=response.content,
            usage=usage,
        )
