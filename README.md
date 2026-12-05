# langgraph-research-agent

A LangGraph agent that answers research questions by orchestrating two
independent MCP services — it never imports either, it consumes them over the
MCP protocol:

- **CFTC COT positioning** — [cftc-cot-mcp](https://github.com/ajstehle2001/cftc-cot-mcp) (`:8000`)
- **SEC-filing GraphRAG** — [sec-graphrag](https://github.com/ajstehle2001/sec-graphrag) (`:8001`)

It loads both servers' tools via `MultiServerMCPClient`, reasons with an
Anthropic LLM, and calls whichever tools a question needs.

## Architecture

```mermaid
flowchart TD
  U[Question] --> A[LangGraph react agent + Anthropic LLM]
  A -->|MCP / HTTP| C[cftc-cot-mcp :8000 - COT tools]
  A -->|MCP / HTTP| S[sec-graphrag :8001 - query_filings]
  C --> A
  S --> A
  A --> R[Synthesized answer]
```

Each service is a separate repo, venv, and process. The only thing crossing a
boundary is an MCP tool call — change any service's internals and the agent is
unaffected as long as the tool contract holds.

## Design decisions

- **Protocol boundary, not code coupling.** The agent imports neither upstream
  repo and knows no file paths — it talks to two URLs. Separate dependency
  trees, so llama-index (SEC) and the MCP SDK (COT) can't collide with the
  agent's langgraph/langchain stack.
- **Config by URL.** `COT_MCP_URL` and `SEC_MCP_URL` come from `.env`.
- **Tools discovered at startup** from whatever servers are reachable.
- **Context engineering as a design surface.** A middleware layer (prune stale tool results + summarize long loops) curates what reaches the model's context window instead of letting raw output accumulate — guarding against context rot and lost-in-the-middle.

## Quick start

Prereq: both MCP servers running (see their repos). Then:

```bash
git clone https://github.com/ajstehle2001/langgraph-research-agent.git
cd langgraph-research-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # set ANTHROPIC_API_KEY (+ URLs if not default)
python agent.py          # runs the default cocoa risk-read
```

Ask your own: `python agent.py "Which company has more commodity risk?"`

## Worked example

> **Q:** Summarize Hershey's cocoa exposure from its SEC filing, then report
> the latest CFTC managed-money positioning in cocoa futures. Combine both
> into a short risk read.
>
> **A (abridged):** Hershey's chocolate depends on cocoa sourced ~70% from
> West Africa — a concentration risk. Managed money is net short ~20,268 ICE
> cocoa contracts, in the bottom ~4% of its 3-year range (an extreme). The
> crowded short plus single-region sourcing means a West African supply shock
> could trigger sharp short-covering and fast input-cost pressure that hedges
> only partly absorb.

The SEC half comes from the GraphRAG server, the COT numbers from the COT
server; the agent combined them.

## License

MIT

## Part of a 3-repo system

Three repos that compose into one research agent:

- **[cftc-cot-mcp](https://github.com/ajstehle2001/cftc-cot-mcp)** — CFTC COT positioning as MCP tools.
- **[sec-graphrag](https://github.com/ajstehle2001/sec-graphrag)** — GraphRAG over SEC filings, exposed as an MCP server.
- **[langgraph-research-agent](https://github.com/ajstehle2001/langgraph-research-agent)** (this repo) — a LangGraph agent orchestrating both over MCP.
