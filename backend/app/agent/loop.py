import json
import asyncio
from typing import AsyncIterator

from qdrant_client import AsyncQdrantClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import Settings as SettingsModel
from app.llm.client import chat_completion, stream_chat_completion
from app.agent.system_prompt import build_system_prompt
from app.agent.tools import TOOLS
from app.agent.tool_handlers import TOOL_HANDLERS
from app.memory.store import MemoryStore
from app.memory.extractor import extract_and_store_memories


async def run_agent(
    messages: list[dict],
    conversation_id: str,
    db: AsyncSession,
    qdrant: AsyncQdrantClient,
) -> AsyncIterator[str]:
    # Load settings
    result = await db.execute(select(SettingsModel).where(SettingsModel.id == 1))
    user_settings = result.scalar_one_or_none()
    knowledge_mode = user_settings.knowledge_mode if user_settings else "augmented"

    # Load personal memories
    memory_store = MemoryStore()
    last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    personal_memories = []
    if user_settings and user_settings.personal_memory_enabled and last_user_msg:
        personal_memories = await memory_store.search(last_user_msg)

    system_prompt = build_system_prompt(user_settings, personal_memories, knowledge_mode)

    llm_messages = [{"role": "system", "content": system_prompt}] + messages
    full_response = ""

    for _iteration in range(settings.max_agent_iterations):
        # Non-streaming call for tool-calling rounds
        try:
            response = await chat_completion(
                messages=llm_messages,
                tools=TOOLS,
                stream=False,
            )
        except Exception as e:
            yield f"0:{json.dumps(f'Error: {str(e)}')}\n"
            yield f"d:{json.dumps({'finishReason': 'error'})}\n"
            return

        choice = response.choices[0]
        message = choice.message

        if message.tool_calls:
            # Append assistant message with tool calls
            llm_messages.append({
                "role": "assistant",
                "content": message.content,
                "tool_calls": [tc.model_dump() for tc in message.tool_calls],
            })

            # Execute each tool
            for tc in message.tool_calls:
                tool_name = tc.function.name
                try:
                    tool_args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    tool_args = {}

                # Yield tool call event
                yield f"9:{json.dumps({'toolCallId': tc.id, 'toolName': tool_name, 'args': tool_args})}\n"

                handler = TOOL_HANDLERS.get(tool_name)
                if handler:
                    try:
                        tool_result = await handler(tool_args, db=db, qdrant=qdrant)
                    except Exception as e:
                        tool_result = {"error": str(e)}
                else:
                    tool_result = {"error": f"Unknown tool: {tool_name}"}

                # Yield tool result event
                yield f"a:{json.dumps({'toolCallId': tc.id, 'result': tool_result})}\n"

                llm_messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(tool_result),
                })
        else:
            # Final text response — stream tokens as they arrive
            try:
                async for token in stream_chat_completion(messages=llm_messages):
                    full_response += token
                    yield f"0:{json.dumps(token)}\n"
            except Exception as e:
                yield f"0:{json.dumps(f'Error: {str(e)}')}\n"
                yield f"d:{json.dumps({'finishReason': 'error'})}\n"
                return
            break

    # Finish event
    yield f"d:{json.dumps({'finishReason': 'stop'})}\n"

    # Background: extract memories
    if user_settings and user_settings.personal_memory_enabled and full_response:
        conversation_text = f"User: {last_user_msg}\nAssistant: {full_response}"
        asyncio.create_task(
            extract_and_store_memories(conversation_text, conversation_id)
        )
