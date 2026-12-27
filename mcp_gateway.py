"""Synchronous agent entry points use this SDK client inside an async session."""
import json
from commerce import CommerceError


class ToolSession:
    def __init__(self, client):
        self.client = client
        self.names = set()

    async def discover(self):
        self.names = {tool.name for tool in (await self.client.list_tools()).tools}

    async def call(self, name, **arguments):
        if name not in self.names:
            raise CommerceError(f"MCP tool unavailable: {name}")
        result = await self.client.call_tool(name, arguments)
        if result.is_error:
            message = "; ".join(getattr(item, "text", str(item)) for item in result.content)
            raise CommerceError(message)
        data = result.structured_content
        if data is None:
            try:
                data = json.loads(next(item.text for item in result.content if item.type == "text"))
            except (StopIteration, ValueError) as exc:
                raise CommerceError(f"Invalid result from MCP tool: {name}") from exc
        if not isinstance(data, dict):
            raise CommerceError(f"Invalid result from MCP tool: {name}")
        return data
