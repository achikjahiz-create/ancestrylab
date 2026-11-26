"""Offline tests using fake chat models; no Ollama or API key required."""
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import HumanMessage
from graph import build_graph, clean

class Boom(FakeListChatModel):
    def _call(self, *args, **kwargs):
        raise RuntimeError("simulated remote rate limit")

def run(local, heavy, prompt):
    app = build_graph(local, heavy)
    return app.invoke(
        {"messages": [HumanMessage(content=prompt)]},
        {"configurable": {"thread_id": "offline-test"}},
    )

def test_simple_routes_local():
    out = run(FakeListChatModel(responses=["SIMPLE", "hi!"]),
              FakeListChatModel(responses=["unused"]), "hello")
    assert out["answered_by"] == "local"
    assert out["messages"][-1].content == "hi!"

def test_hard_routes_heavy():
    out = run(FakeListChatModel(responses=["HARD"]),
              FakeListChatModel(responses=["proof done"]), "prove x")
    assert out["answered_by"] == "heavy"
    assert out["messages"][-1].content == "proof done"

def test_heavy_failure_falls_back_to_local():
    out = run(FakeListChatModel(responses=["HARD", "local answer"]),
              Boom(responses=["unused"]), "prove x")
    assert out["answered_by"] == "local (heavy failed)"
    assert out["messages"][-1].content == "local answer"

def test_no_heavy_model_skips_router_call():
    out = run(FakeListChatModel(responses=["local answer"]), None, "prove x")
    assert out["answered_by"] == "local"
    assert out["messages"][-1].content == "local answer"

def test_router_does_not_match_hard_as_substring():
    out = run(FakeListChatModel(responses=["NOT HARD", "local answer"]),
              FakeListChatModel(responses=["unused"]), "hello")
    assert out["answered_by"] == "local"

def test_think_tags_are_removed():
    assert clean("<think>private reasoning</think>Answer") == "Answer"

def test_unclosed_think_tag_is_preserved():
    assert clean("<think>unfinished") == "<think>unfinished"
