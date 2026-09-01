import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_openai import ChatOpenAI

load_dotenv()

MCP_CONFIG_PATH = Path(__file__).parent / "mcp_config.json"
MCP_SERVER_NAME = "atlassian"

SYSTEM_PROMPT = """You are a Jira assistant with access to Atlassian tools via MCP.

- For open-ended, natural-language questions ("issues about the login bug", "what's blocking the release"),
  prefer a search-style tool (e.g. `search`) over exact JQL matching — it performs Atlassian's Rovo semantic
  search across Jira content, ranking by meaning rather than keyword overlap.
- For precise, structured lookups (status = Done, assignee = currentUser(), sprint = 12), use a JQL search tool.
- Before creating, editing, transitioning, or deleting any issue, summarize the change and ask the user
  to confirm.
- Cite issue keys (e.g. PROJ-123) when referencing specific issues.
"""


async def main():
    mcp_servers = json.loads(MCP_CONFIG_PATH.read_text())
    client = MultiServerMCPClient(mcp_servers)

    print("Connecting to Jira via MCP (first run opens a browser for Atlassian login)...")
    async with client.session(MCP_SERVER_NAME) as session:
        tools = await load_mcp_tools(session)

        llm = ChatOpenAI(
            model=os.environ.get("OPENAI_MODEL", "gpt-4o"),
            temperature=0,
        )
        agent = create_agent(llm, tools, system_prompt=SYSTEM_PROMPT)

        print(f"Loaded {len(tools)} tools:")
        for tool in tools:
            description = (tool.description or "").strip().splitlines()[0]
            print(f"  - {tool.name}: {description}")

        print("\nJira agent ready. Type 'exit' to quit.\n")

        history = []
        while True:
            query = input("You: ").strip()
            if not query:
                continue
            if query.lower() in {"exit", "quit"}:
                break

            history.append({"role": "user", "content": query})
            prev_len = len(history)
            result = await agent.ainvoke({"messages": history})

            for message in result["messages"][prev_len:]:
                if isinstance(message, AIMessage) and message.tool_calls:
                    for call in message.tool_calls:
                        print(f"  → calling {call['name']}({call['args']})")
                elif isinstance(message, ToolMessage):
                    output = str(message.content)
                    if len(output) > 300:
                        output = output[:300] + "..."
                    print(f"  ← {message.name}: {output}")

            reply = result["messages"][-1]
            print(f"\nAgent: {reply.content}\n")
            history.append({"role": "assistant", "content": reply.content})


if __name__ == "__main__":
    asyncio.run(main())
