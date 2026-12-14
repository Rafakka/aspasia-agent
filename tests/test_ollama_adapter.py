from unittest.mock import MagicMock, patch

from research_agent.ollama_language_model import OllamaLanguageModel


def test_generate_returns_text_and_usage():
    fake_response = MagicMock()
    fake_response.content = "Research report"
    fake_response.usage_metadata = {
        "input_tokens": 100,
        "output_tokens": 50,
    }

    with patch(
        "research_agent.ollama_language_model.ChatOllama"
    ) as chat_ollama:
        chat_ollama.return_value.invoke.return_value = fake_response

        model = OllamaLanguageModel()
        result = model.generate("Summarize this research")

    assert result.text == "Research report"
    assert result.usage.input_tokens == 100
    assert result.usage.output_tokens == 50
