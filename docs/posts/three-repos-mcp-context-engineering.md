# Three AI repos that snap together over MCP — and why context engineering is the real skill

Over a weekend I built three small repos that compose into one system, wired so none of them imports another:

- [cftc-cot-mcp](https://github.com/ajstehle2001/cftc-cot-mcp) — an MCP server exposing CFTC Commitments of Traders positioning as agent-callable tools.
- [sec-graphrag](https://github.com/ajstehle2001/sec-graphrag) — a GraphRAG pipeline over SEC 10-K filings, also exposed as an MCP server.
- [langgraph-research-agent](https://github.com/ajstehle2001/langgraph-research-agent) — a LangGraph agent that consumes both over MCP and answers questions needing both.

## The capstone, concretely

The agent loads tools from both servers through one client, hands them to a LangGraph react agent, and lets the model decide what to call. Both servers happen to cover cocoa — the SEC graph holds Hershey's supply-chain exposure, the COT server holds live futures positioning — so one question pulls from both:

> **Q:** Summarize Hershey's cocoa exposure from its filing, then report the latest CFTC managed-money positioning in cocoa futures, and combine them.
>
> **A (abridged):** Hershey sources ~70% of its cocoa from West Africa. Managed money is net short ~20,268 ICE cocoa contracts — the bottom ~4% of its 3-year range, an extreme. Crowded shorts plus single-region sourcing means squeeze risk that would hit input costs faster than hedges absorb.

The SEC half came from one server, the COT numbers from another; the agent assembled the answer.

## The architecture choice that keeps it from tangling

The tempting shortcut is to have the agent import the GraphRAG code, or shell out to its CLI. That's how you build something you have to untangle in six months — the agent coupled to another repo's file paths, its venv, its output format.

Instead, every data source is an MCP server. The only thing crossing a boundary is a tool call over a protocol. Separate repos, venvs, processes. The agent knows two URLs and nothing else. I can rewrite the GraphRAG internals tomorrow and the agent won't notice, as long as the tool signature holds. It also keeps dependency trees apart — the llama-index stack and the langgraph stack never share a venv, so they can't fight.

## The real skill underneath: context engineering

Building this made something obvious. Once retrieval and tools are solved, the agent's actual job is context assembly: which source's data to pull, how much of it, in what order, before the model answers. That's context engineering, and it's the cross-cutting discipline under all of this — not the graph, not the protocol.

It generalizes. My CFO-as-a-Service platform is modular — Treasury, FP&A, Risk, Asset Intelligence — and the hard question there is identical: which module's data, how much, in what order, before the model responds. Worth treating as an explicit design surface you architect deliberately, rather than something that happens ad hoc inside a prompt.

The protocol boundary makes each source clean to call. Context engineering is deciding what to do with the calls. The first is plumbing; the second is the product.

## Takeaways

- Compose AI capabilities as services behind MCP, not as imported libraries — that's how you avoid the future untangle.
- Keep dependency trees isolated; let the protocol be the only coupling.
- Once the pieces compose, your leverage is in context assembly, not in any single component.
