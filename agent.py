"""Capstone: a LangGraph agent answering research questions by orchestrating
two MCP services — CFTC COT positioning (:8000) and SEC-filing GraphRAG (:8001).
The agent never imports either service; it consumes them over MCP."""
import asyncio
import os
import sys

from langchain_anthropic import ChatAnthropic
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent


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
    agent = create_react_agent(llm, tools)

    question = " ".join(sys.argv[1:]).strip() or DEFAULT_Q
    print("\nQ:", question, "\n")
    result = await agent.ainvoke({"messages": [("user", question)]})
    print("A:", extract_text(result["messages"][-1]))


if __name__ == "__main__":
    asyncio.run(main())
