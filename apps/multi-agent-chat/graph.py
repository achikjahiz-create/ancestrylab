"""LangGraph multi-agent chat with a local router and optional remote fallback."""
from __future__ import annotations
import re
from typing import Annotated, Literal, Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict
from config import Settings

_THINK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
ROUTER_PROMPT = (
    "Classify the latest user message. Return exactly SIMPLE or HARD.\n"
    "SIMPLE: greetings, short factual answers, rewriting, quick explanations.\n"
    "HARD: multi-step reasoning, mathematics, proofs, planning, debugging, research.\n"
    "Do not answer the user. Return one label only. /no_think"
)
LOCAL_PROMPT = "You are a helpful assistant. Be accurate, clear, and concise. /no_think"
HEAVY_PROMPT = (
    "You are a careful reasoning assistant. Analyze the task thoroughly and provide a "
    "clear, verifiable answer. Do not expose private chain-of-thought; provide concise "
    "reasoning summaries and the result."
)

class State(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    route: str
    answered_by: str

def clean(text: str) -> str:
    """Remove model-internal think tags from user-visible text."""
    return _THINK.sub("", text).strip()

def _text(msg: BaseMessage) -> str:
    """Normalize string and multimodal message content to displayable text."""
    content = msg.content
    if isinstance(content, str):
        return content
    parts: list[str] = []
    for part in content:
        if isinstance(part, str):
            parts.append(part)
        elif isinstance(part, dict) and isinstance(part.get("text"), str):
            parts.append(part["text"])
    return "".join(parts)

def build_models(s: Settings) -> tuple[BaseChatModel, Optional[BaseChatModel]]:
    """Create local Ollama and optional OpenRouter chat models."""
    from langchain_ollama import ChatOllama
    local = ChatOllama(model=s.local_model, base_url=s.ollama_base_url, temperature=0.3)
    heavy: Optional[BaseChatModel] = None
    if s.openrouter_api_key:
        from langchain_openai import ChatOpenAI
        heavy = ChatOpenAI(
            model=s.heavy_model, api_key=s.openrouter_api_key,
            base_url=s.openrouter_base_url, temperature=0.3,
            max_retries=1, timeout=120,
        )
    return local, heavy

def build_graph(local: BaseChatModel, heavy: Optional[BaseChatModel]):
    """Build a one-turn graph; remote errors safely fall back to local."""
    def router(state: State) -> dict:
        last_user = next(
            (m for m in reversed(state.get("messages", [])) if isinstance(m, HumanMessage)),
            None,
        )
        if heavy is None or last_user is None:
            return {"route": "local"}
        try:
            verdict = clean(_text(local.invoke([
                SystemMessage(content=ROUTER_PROMPT), last_user
            ]))).strip().upper()
        except Exception:
            return {"route": "local"}
        # Exact label matching avoids accidental matches such as "NOT HARD".
        label = verdict.split()[0].strip(" .,:;!\n") if verdict else ""
        return {"route": "heavy" if label == "HARD" else "local"}

    def pick(state: State) -> Literal["local_agent", "heavy_agent"]:
        return "heavy_agent" if state.get("route") == "heavy" and heavy else "local_agent"

    def local_agent(state: State) -> dict:
        reply = local.invoke([SystemMessage(content=LOCAL_PROMPT), *state.get("messages", [])])
        return {"messages": [AIMessage(content=clean(_text(reply)))], "answered_by": "local"}

    def heavy_agent(state: State) -> dict:
        try:
            assert heavy is not None
            reply = heavy.invoke([SystemMessage(content=HEAVY_PROMPT), *state.get("messages", [])])
            return {"messages": [AIMessage(content=clean(_text(reply)))], "answered_by": "heavy"}
        except Exception:
            reply = local.invoke([SystemMessage(content=LOCAL_PROMPT), *state.get("messages", [])])
            return {
                "messages": [AIMessage(content=clean(_text(reply)))],
                "answered_by": "local (heavy failed)",
            }

    graph = StateGraph(State)
    graph.add_node("router", router)
    graph.add_node("local_agent", local_agent)
    graph.add_node("heavy_agent", heavy_agent)
    graph.add_edge(START, "router")
    graph.add_conditional_edges("router", pick)
    graph.add_edge("local_agent", END)
    graph.add_edge("heavy_agent", END)
    return graph.compile(checkpointer=MemorySaver())
