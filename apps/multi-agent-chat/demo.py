"""Non-interactive run: python demo.py "your question"."""
import sys
import uuid
from langchain_core.messages import HumanMessage
from config import load_settings
from graph import build_graph, build_models

def main() -> None:
    settings = load_settings()
    local, heavy = build_models(settings)
    app = build_graph(local, heavy)
    prompts = sys.argv[1:] or ["Say hello in one sentence."]
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    for prompt in prompts:
        result = app.invoke({"messages": [HumanMessage(content=prompt)]}, config)
        print(f"\n> {prompt}\n[{result['answered_by']}] {result['messages'][-1].content}")

if __name__ == "__main__":
    main()
