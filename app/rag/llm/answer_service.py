
import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.rag.llm.llm_service import generate_response
from app.rag.llm.prompts import SYSTEM_PROMPT
from app.rag.retrieval.document_search import document_search


# Maximum number of actual document searches.
MAX_SEARCH_ROUNDS = 3

# Safety limit to prevent repeated invalid or unknown tool calls.
MAX_TOOL_CALL_ROUNDS = 6

# Maximum number of complete documents returned per search.
MAX_DOCUMENTS = 3


# --------------------------------------------------
# SEARCH DOCUMENTS TOOL DEFINITION
# --------------------------------------------------

SEARCH_DOCUMENTS_TOOL = {
    "type": "function",
    "function": {
        "name": "search_documents",
        "description": (
            "Search the company's internal documents for information "
            "relevant to the employee's question. Provide a standalone "
            "search query. Returns up to three complete authorized documents."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "A standalone question or search query about "
                        "company policies, procedures, benefits, or systems."
                    ),
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}

TOOLS = [SEARCH_DOCUMENTS_TOOL]


# --------------------------------------------------
# TOOL EXECUTION
# --------------------------------------------------

async def execute_search_tool(
    db: AsyncSession,
    arguments: str,
    user_id: int,
    is_super_admin: bool,
    limit: int = MAX_DOCUMENTS,
) -> tuple[str, list[str]]:
    """
    Execute a search_documents tool call.

    User identity and permissions always come from the
    authenticated backend, never from LLM-provided arguments.

    Returns:
        - Tool result as a string.
        - Filenames returned by document search.
    """

    # Parse the arguments supplied by the LLM.
    try:
        parsed_arguments = json.loads(arguments)
    except (json.JSONDecodeError, TypeError):
        return (
            "Error: Invalid tool arguments. "
            "Please provide valid JSON containing a query string.",
            [],
        )

    # Ensure the arguments are a JSON object.
    if not isinstance(parsed_arguments, dict):
        return (
            "Error: Tool arguments must be a JSON object.",
            [],
        )

    # Validate the search query.
    query = parsed_arguments.get("query")

    if not isinstance(query, str) or not query.strip():
        return (
            "Error: The query must be a non-empty string.",
            [],
        )

    if len(query) > 2000:
        return (
            "Error: The query must not exceed 2000 characters.",
            [],
        )

    # Search only documents this authenticated employee can access.
    search_results = await document_search(
        db=db,
        query=query.strip(),
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=min(limit, MAX_DOCUMENTS),
    )

    # Return a clear result when nothing is found.
    if not search_results:
        return "No documents found.", []

    # Collect unique filenames.
    filenames = list(
        dict.fromkeys(
            result["filename"]
            for result in search_results
        )
    )

    # Prepare complete documents for the LLM.
    tool_documents = [
        {
            "filename": result["filename"],
            "content": result["content"],
        }
        for result in search_results
    ]

    return (
        json.dumps(tool_documents, ensure_ascii=False),
        filenames,
    )


# --------------------------------------------------
# CONVERSATION MESSAGE PREPARATION
# --------------------------------------------------

def prepare_messages(
    question: str,
    conversation_history: list[Message] | None = None,
) -> list[dict[str, Any]]:
    """
    Prepare structured chat messages.

    System instructions, conversation history, and the
    employee's latest question remain separate messages.
    """

    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        }
    ]

    # Include previous conversation messages in chronological order.
    if conversation_history:
        for message in conversation_history[-20:]:
            if message.role not in ("user", "assistant"):
                continue

            messages.append(
                {
                    "role": message.role,
                    "content": message.content,
                }
            )

    # Append the employee's latest question.
    messages.append(
        {
            "role": "user",
            "content": question,
        }
    )

    return messages


# --------------------------------------------------
# ASSISTANT TOOL-CALL MESSAGE
# --------------------------------------------------

def prepare_tool_call_message(response: Any) -> dict[str, Any]:
    """
    Build a standard assistant tool-call message.

    Only send the fields needed for the tool-calling
    conversation instead of forwarding the entire SDK object.
    """

    return {
        "role": "assistant",
        "content": response.content,
        "tool_calls": [
            {
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments,
                },
            }
            for tool_call in response.tool_calls
        ],
    }


# --------------------------------------------------
# RAG ANSWER GENERATION
# --------------------------------------------------

async def generate_rag_answer(
    db: AsyncSession,
    question: str,
    user_id: int,
    is_super_admin: bool = False,
    conversation_history: list[Message] | None = None,
    limit: int = MAX_DOCUMENTS,
) -> dict:
    """
    Generate an answer using LLM-controlled document searches.

    Flow:
        1. Send system instructions, history, and question.
        2. Let the LLM decide whether it needs to search.
        3. Execute authorized document searches.
        4. Return complete documents to the LLM.
        5. Allow up to three document searches.
        6. Force a final answer after the search limit.

    Returns:
        {
            "answer": str,
            "sources": list[str],
        }
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    # Prepare the structured conversation.
    messages = prepare_messages(
        question=question.strip(),
        conversation_history=conversation_history,
    )

    # Track every filename returned across all search attempts.
    sources: list[str] = []

    # Count actual document searches.
    search_count = 0

    # Count model responses containing tool calls.
    tool_call_rounds = 0

    # Store the final answer.
    answer = ""

    # --------------------------------------------------
    # SEARCH LOOP
    # --------------------------------------------------

    while (
        search_count < MAX_SEARCH_ROUNDS
        and tool_call_rounds < MAX_TOOL_CALL_ROUNDS
    ):

        response = await generate_response(
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )

        tool_calls = response.tool_calls or []

        # If no tool call was requested, the model has answered.
        if not tool_calls:
            answer = response.content or ""
            break

        # Count this tool-call response.
        tool_call_rounds += 1

        # Add the assistant's tool-call message.
        messages.append(
            prepare_tool_call_message(response)
        )

        # Execute each requested tool call.
        for tool_call in tool_calls:

            # Do not execute more searches after reaching the limit.
            if search_count >= MAX_SEARCH_ROUNDS:
                tool_result = (
                    "Error: Maximum document search limit reached. "
                    "Please provide your best answer using the "
                    "documents already returned."
                )

            elif tool_call.function.name != "search_documents":
                # Unknown tools do not count as document searches.
                # The separate tool-call limit prevents infinite retries.
                tool_result = (
                    "Error: Unknown tool. "
                    "Only search_documents is available."
                )

            else:
                # Count every search_documents attempt, including
                # attempts with invalid arguments.
                search_count += 1

                # Execute the search using authenticated identity.
                tool_result, found_sources = await execute_search_tool(
                    db=db,
                    arguments=tool_call.function.arguments,
                    user_id=user_id,
                    is_super_admin=is_super_admin,
                    limit=limit,
                )

                # Keep unique filenames across all search rounds.
                for filename in found_sources:
                    if filename not in sources:
                        sources.append(filename)

            # Send the tool result back to the model.
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result,
                }
            )

    # --------------------------------------------------
    # FORCE FINAL ANSWER
    # --------------------------------------------------

    # If the model used all search rounds or tool-call rounds,
    # it must answer without requesting another tool.
    if not answer:
        response = await generate_response(
            messages=messages,
            tools=TOOLS,
            tool_choice="none",
        )

        answer = response.content or ""

    # Never save or return an empty assistant response.
    answer = answer.strip()

    if not answer:
        raise RuntimeError(
            "The LLM returned an empty final answer."
        )

    return {
        "answer": answer,
        "sources": sources,
    }
