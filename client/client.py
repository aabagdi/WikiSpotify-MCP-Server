import os
import httpx
from typing import Any
import uuid
import json

MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL")

_client: httpx.AsyncClient | None = None
_session_id: str | None = None

def parse_sse_response(text: str) -> dict[str, Any]:
    """
    Parse Server-Sent Events (SSE) response format.

    Extracts JSON data from SSE-formatted text by finding lines that start with 'data: '
    and parsing the JSON content that follows.

    Args:
        text: Raw SSE response text containing 'data: ' prefixed lines

    Returns:
        Parsed JSON data as a dictionary, or empty dict if no data found
    """
    lines = text.strip().split('\n')
    for line in lines:
        if line.startswith('data: '):
            return json.loads(line[6:])
    return {}

async def get_client() -> httpx.AsyncClient:
    """
    Get or create the HTTP client for MCP server communication.

    Uses a singleton pattern to maintain a single HTTP client instance across requests.
    The client is configured with a 30-second timeout and headers for JSON and SSE support.

    Returns:
        Configured httpx.AsyncClient instance for making HTTP requests
    """
    global _client

    if _client is None:
        _client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json"
            }
        )

    return _client

async def get_session_id() -> str:
    """
    Get or create a session ID for streamable-http transport.

    Generates a unique session identifier (UUID v4) for maintaining state across
    multiple MCP server requests. Uses a singleton pattern to reuse the same session ID.

    Returns:
        UUID string identifying the current session
    """
    global _session_id

    if _session_id is None:
        _session_id = str(uuid.uuid4())

    return _session_id

async def initialize() -> bool:
    """
    Initialize connection to MCP server and check if it's accessible.

    Sends an initialization request to the MCP server using JSON-RPC 2.0 protocol.
    Establishes the session by retrieving and storing the session ID from response headers.

    Returns:
        True if initialization successful (HTTP 200), False otherwise
    """
    global _session_id
    try:
        client = await get_client()

        resp = await client.post(
            f"{MCP_SERVER_URL}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 0,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "music-facts-client",
                        "version": "1.0.0"
                    }
                }
            }
        )

        if resp.status_code == 200:
            _session_id = resp.headers.get("mcp-session-id")
            return True
        return False
    except Exception as e:
        print(f"Initialize error: {e}")
        return False

async def list_tools() -> list[dict[str, Any]]:
    """
    List all available tools from the MCP server.

    Makes a JSON-RPC request to retrieve the catalog of tools available on the MCP server.
    Includes the session ID in headers to maintain session state.

    Returns:
        List of tool dictionaries describing available tools, or empty list if request fails
    """
    client = await get_client()
    session_id = await get_session_id()

    resp = await client.post(
        f"{MCP_SERVER_URL}/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {}
        },
        headers={"mcp-session-id": session_id}
    )

    result = parse_sse_response(resp.text)
    if "result" in result:
        return result["result"].get("tools", [])
    return []

async def call_tool(name: str, arguments: dict[str, Any]) -> str:
    """
    Call a tool on the MCP server and return the result.

    Executes a specific tool by name with the provided arguments via JSON-RPC.
    Handles error responses and extracts the text content from successful results.

    Args:
        name: The name of the tool to call
        arguments: Dictionary of arguments to pass to the tool

    Returns:
        Tool result as a string, error message if failed, or "No result returned" if empty
    """
    client = await get_client()
    session_id = await get_session_id()

    resp = await client.post(
        f"{MCP_SERVER_URL}/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments
            }
        },
        headers={"mcp-session-id": session_id}
    )

    result = parse_sse_response(resp.text)

    if "error" in result:
        return f"Error: {result['error'].get('message', 'Unknown error')}"

    if "result" in result:
        content = result["result"].get("content", [])
        if content and len(content) > 0:
            return content[0].get("text", str(content))
        return str(result["result"])

    return "No result returned"