"""Interactive terminal chat. Run: python chat.py."""
import sys
import uuid
from langchain_core.messages import HumanMessage
from config import load_settings
from graph import build_graph, build_models

def main() -> None:
    settings = load_settings()
    local, heavy = build_models(settings)
    app = build_graph(local, heavy)
    thread = {"configurable": {"thread_id": str(uuid.uuid4())}}
    print(f"Local model: {settings.local_model} @ {settings.ollama_base_url}")
    print(f"Heavy model: {settings.heavy_model if heavy else 'disabled (no API key)'}")
    print("Type /quit or /exit to leave.\n")
    while True:
        try:
            prompt = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not prompt:
            continue
        if prompt.lower() in {"/quit", "/exit"}:
            break
        try:
            result = app.invoke({"messages": [HumanMessage(content=prompt)]}, thread)
        except Exception as exc:
            print(f"[error] {exc}\nCheck Ollama and run: ollama pull {settings.local_model}", file=sys.stderr)
            continue
        print(f"\n[{result['answered_by']}] {result['messages'][-1].content}\n")

if __name__ == "__main__":
    main()
