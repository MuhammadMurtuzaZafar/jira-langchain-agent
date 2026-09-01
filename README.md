# jira-langchain-agent

A LangChain + OpenAI agent for Jira that connects via Atlassian's remote MCP server (OAuth) and uses
Rovo-powered semantic search alongside JQL queries.

## How it works

- **LLM**: OpenAI (`ChatOpenAI`) driving a LangChain/LangGraph ReAct-style agent (`langchain.agents.create_agent`).
- **Jira access**: [Atlassian's remote MCP server](https://mcp.atlassian.com/v1/mcp), reached through the
  [`mcp-remote`](https://www.npmjs.com/package/mcp-remote) stdio bridge (see [mcp_config.json](mcp_config.json)),
  since the server requires OAuth login rather than a static email/API token.
- **Semantic search**: the agent prefers the MCP server's `search` tool for open-ended, natural-language
  questions (Atlassian's Rovo semantic search) and falls back to JQL tools for precise/structured lookups.
  Tool selection logic lives in the system prompt in [agent.py](agent.py).

## Setup

Requires Python 3 and Node.js (`npx`) on `PATH`.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your OPENAI_API_KEY
python agent.py
```

On first run, a browser window opens for Atlassian OAuth login. The token is cached by `mcp-remote` under
`~/.mcp-auth`, so subsequent runs don't require logging in again.

## Usage

```
Loaded N tools:
  - search: ...
  - ...

You: find AO-742 ticket
  → calling search({'query': 'AO-742'})
  ← search: ...

Agent: ...
```

Type `exit` or `quit` to leave the CLI.
