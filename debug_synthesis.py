print("DEBUG SCRIPT STARTED", flush=True)

from pathlib import Path
from research_agent.ollama_language_model import OllamaLanguageModel

prompt_path = Path("debug_synthesis_prompt.txt")

prompt = prompt_path.read_text(encoding="utf-8")

print("PROMPT LOADED", flush=True)

model = OllamaLanguageModel()

response = model.generate(prompt)

print("\n" + "=" * 80)
print("ISOLATED SYNTHESIS RESULT")
print("=" * 80)

print(response.text)
print(response.usage)
