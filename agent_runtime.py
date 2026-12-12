from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Callable


@dataclass
class ToolResult:
    tool: str
    status: str
    output: dict


class AgentMemory:
    def __init__(self):
        self.short_term = []
        self.shared_state = {}

    def remember(self, key: str, value):
        self.shared_state[key] = value

    def turn(self, user_message: str, response: str):
        self.short_term.append({
            "role": "user",
            "content": user_message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self.short_term.append({
            "role": "assistant",
            "content": response,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self.short_term = self.short_term[-20:]


class RuntimeAgent:
    def __init__(self):
        self.memory = AgentMemory()
        self.tools: dict[str, Callable[[dict], dict]] = {
            "search_knowledge": self._search_knowledge,
            "create_ticket": self._create_ticket,
            "list_sales": self._list_sales,
        }

    def handle(self, message: str, channel: str = "Web") -> dict:
        text = message.strip().lower()
        tool_calls = []

        if "ticket" in text or "issue" in text:
            result = self._invoke("create_ticket", {
                "title": message[:80],
                "channel": channel,
            })
            tool_calls.append(result)
            answer = f"Created ticket {result.output['ticket_id']} for: {message}"
        elif "sales" in text or "revenue" in text:
            result = self._invoke("list_sales", {})
            tool_calls.append(result)
            answer = f"Retrieved sales summary: {result.output['summary']}."
        elif "knowledge" in text or "?" in message:
            result = self._invoke("search_knowledge", {"query": message})
            tool_calls.append(result)
            answer = f"Found {len(result.output['documents'])} relevant knowledge articles."
        else:
            answer = (
                "I understood the request. Try 'search knowledge', 'list sales', "
                "or 'create a ticket'."
            )

        self.memory.turn(message, answer)
        return {
            "answer": answer,
            "channel": channel,
            "toolCalls": [asdict(result) for result in tool_calls],
            "memory": {
                "shortTermTurns": len(self.memory.short_term),
                "sharedState": self.memory.shared_state,
            },
        }

    def _invoke(self, name: str, arguments: dict) -> ToolResult:
        output = self.tools[name](arguments)
        return ToolResult(tool=name, status="succeeded", output=output)

    def _search_knowledge(self, arguments: dict) -> dict:
        documents = [
            {"id": "KB-101", "title": "Getting started", "score": 0.94},
            {"id": "KB-204", "title": "Troubleshooting agent integrations", "score": 0.88},
        ]
        return {"query": arguments["query"], "documents": documents}

    def _create_ticket(self, arguments: dict) -> dict:
        ticket_id = f"TKT-{len(self.memory.shared_state) + 1001}"
        ticket = {
            "ticket_id": ticket_id,
            "title": arguments["title"],
            "channel": arguments["channel"],
            "state": "open",
        }
        self.memory.remember(ticket_id, ticket)
        return ticket

    def _list_sales(self, _: dict) -> dict:
        summary = {"orders": 1284, "revenue": 482500, "currency": "USD"}
        return {"summary": summary}

