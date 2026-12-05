"""Capstone: a LangGraph agent answering research questions by orchestrating
two MCP services — CFTC COT positioning (:8000) and SEC-filing GraphRAG (:8001).
The agent never imports either service; it consumes them over MCP.

Context engineering is an explicit design surface here: a middleware layer
curates what reaches the model's context window — pruning stale tool results
and summarizing a long loop — instead of letting raw output accumulate."""
import asyncio
import os
import sys

from langchain.agents import create_agent
from langchain.agents.middleware import (
    ContextEditingMiddleware, SummarizationMiddleware)
from langchain_anthropic import ChatAnthropic
from langchain_mcp_adapters.client import MultiServerMCPClient


def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def extract_text(message) -> str:
    """Pull plain text from an AI message whose content may be a list of
    typed blocks (text/thinking) rather than a string."""
    content = message.content
    if isinstance(content, str):
        return content
    parts = [b["text"] for b in content
             if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(parts).strip()


DEFAULT_Q = (
    "Summarize Hershey's cocoa exposure from its SEC filing, then report the "
    "latest CFTC managed-money positioning in cocoa futures. Combine both "
    "into a short risk read.")


async def main():
    load_env()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("Set ANTHROPIC_API_KEY in .env")

    client = MultiServerMCPClient({
        "cot": {"url": os.environ.get("COT_MCP_URL",
                                      "http://127.0.0.1:8000/mcp"),
                "transport": "streamable_http"},
        "sec": {"url": os.environ.get("SEC_MCP_URL",
                                      "http://127.0.0.1:8001/mcp"),
                "transport": "streamable_http"},
    })
    tools = await client.get_tools()
    print("loaded tools:", [t.name for t in tools])

    llm = ChatAnthropic(
        model=os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5"),
        max_tokens=1500)

    # Context-engineering layer: keep the model's working memory lean.
    #  - prune stale tool results once used (guards against context rot)
    #  - summarize older turns past ~8k tokens, keep the last 6 messages
    context_layer = [
        ContextEditingMiddleware(),
        SummarizationMiddleware(
            model=llm, trigger=("tokens", 8000), keep=("messages", 6)),
    ]

    agent = create_agent(model=llm, tools=tools, middleware=context_layer)

    question = " ".join(sys.argv[1:]).strip() or DEFAULT_Q
    print("\nQ:", question, "\n")
    result = await agent.ainvoke({"messages": [("user", question)]})
    print("A:", extract_text(result["messages"][-1]))


if __name__ == "__main__":
    asyncio.run(main())
