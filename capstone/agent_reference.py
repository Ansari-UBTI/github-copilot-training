import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from llm import MODEL, chat_completion

BASE_DIR = Path(__file__).parent
PROMPT_PATH = BASE_DIR / "prompts" / "v1.txt"
SERVER_PATH = BASE_DIR / "mcp_server.py"
MAX_STEPS = 10


def _to_openai_tool(tool) -> dict:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": tool.inputSchema,
        },
    }


def _result_text(result) -> str:
    return "\n".join(
        block.text for block in result.content if getattr(block, "type", "") == "text"
    )


async def run_agent(user_message: str, prompt_path: Path = PROMPT_PATH):
    """Run the tool-call loop; return (final_answer, list of tool calls made)."""
    system_prompt = prompt_path.read_text(encoding="utf-8").strip()
    server = StdioServerParameters(command=sys.executable, args=[str(SERVER_PATH)])
    tools_called: list[dict] = []

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = [_to_openai_tool(t) for t in (await session.list_tools()).tools]

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ]

            for _ in range(MAX_STEPS):
                response = chat_completion(
                    model=MODEL, temperature=0, messages=messages, tools=tools
                )
                message = response.choices[0].message
                if not message.tool_calls:
                    return message.content or "", tools_called

                messages.append(message.model_dump(exclude_none=True))
                for call in message.tool_calls:
                    try:
                        args = json.loads(call.function.arguments or "{}")
                        result = await session.call_tool(call.function.name, args)
                        output = _result_text(result)
                        if result.isError:
                            output = f"Error: {output}"
                    except Exception as exc:
                        args = {}
                        output = f"Error: {exc}"
                    tools_called.append({"name": call.function.name, "arguments": args})
                    messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": output}
                    )

    raise RuntimeError(f"No final answer after {MAX_STEPS} tool-call rounds.")


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What is the status of booking AT1001?"
    answer, called = asyncio.run(run_agent(question))
    print("Answer:", answer)
    print("Tools called:", called)
