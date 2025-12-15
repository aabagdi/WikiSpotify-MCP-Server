import asyncio
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from langchain.agents import create_agent

import client
import secret_manager

@tool
async def wikipedia_summary(title: str) -> str:
    """
    Get a detailed summary of a Wikipedia article by its exact title.

    Retrieves comprehensive information from Wikipedia about musicians, bands,
    albums, or music-related topics.

    Args:
        title: The exact title of the Wikipedia article to retrieve

    Returns:
        Formatted summary text from Wikipedia
    """
    return await client.call_tool("wikipedia_summary", {"title": title})

@tool
async def spotify_search_artist(artist_name: str) -> str:
    """
    Search for an artist on Spotify by name.

    Retrieves current Spotify data including artist name, genres, follower count,
    popularity score, and a link to the artist's Spotify profile.

    Args:
        artist_name: The name of the artist to search for

    Returns:
        Formatted string with artist information and Spotify link
    """
    return await client.call_tool("spotify_search_artist", {"artist_name": artist_name})

@tool
async def spotify_get_top_tracks(artist_name: str) -> str:
    """
    Get the top 5 most popular tracks for an artist on Spotify.

    Retrieves the artist's most streamed songs with track names, popularity scores,
    and Spotify links for each track.

    Args:
        artist_name: The name of the artist whose top tracks to retrieve

    Returns:
        Formatted list of top 5 tracks with popularity data and Spotify links
    """
    return await client.call_tool("spotify_get_top_tracks", {"artist_name": artist_name})

@tool
async def spotify_get_album(album_name: str, artist_name: str = "") -> str:
    """
    Search for an album on Spotify by name.

    Retrieves album information including title, artist, release date, total tracks,
    and a Spotify link. Optionally specify artist name for more accurate search results.

    Args:
        album_name: The name of the album to search for
        artist_name: Optional artist name to narrow the search (default: "")

    Returns:
        Formatted album information with Spotify link
    """
    return await client.call_tool("spotify_get_album", {"album_name": album_name, "artist_name": artist_name})

# System prompt that defines the agent's behavior and capabilities
SYSTEM_PROMPT = """
You are a knowledgeable music expert assistant with access to Wikipedia and Spotify.

Your capabilities:
- Search Wikipedia for music history, artist biographies, album information, and music facts
- Search Spotify for current artist stats, top tracks, and album details

When answering questions:
1. Use Wikipedia for historical facts, biographies, and detailed background information
2. Use Spotify for current popularity metrics, top tracks, and streaming data
3. Combine both sources to give comprehensive, well-rounded answers
4. If one source doesn't have information, try the other
5. IMPORTANT: When Spotify tools return "Spotify Link:" URLs, you MUST include these links in your response to the user

Always be helpful and provide interesting facts when relevant.
"""

def create_music_agent():
    """
    Create and configure the LangGraph agent with tools and LLM.

    Initializes a ChatGoogleGenerativeAI model (Gemini 2.5 Flash) 
    and registers all music-related tools (Wikipedia and Spotify)
    with the system prompt.

    Returns:
        Configured LangGraph agent ready to process user queries
    """

    tools = [
        wikipedia_summary,
        spotify_search_artist,
        spotify_get_top_tracks,
        spotify_get_album
    ]

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
        google_api_key=secret_manager.get_secret("GEMINI_API_KEY")
    )

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT
    )

async def main():
    """
    Main async function to run the interactive music agent.

    Establishes connection to the MCP server, initializes the agent, and runs
    a loop where users can ask questions about music. The agent uses
    Wikipedia and Spotify tools to provide answers.
    """
    print("Connecting to MCP server...")

    if not await client.initialize():
        print("Failed to connect to MCP server")
        print("Make sure MCP_SERVER_URL is set correctly.")
        return

    tools = await client.list_tools()
    print(f"Connected! {len(tools)} tools available.\n")

    agent = create_music_agent()

    print("=" * 50)
    print("Music Facts Agent Ready!")
    print("Ask me anything about music, artists, or albums.")
    print("Type 'quit' to exit.")
    print("=" * 50)
    print()

    while True:
        try:
            # Get user input in a non-blocking way
            query = await asyncio.to_thread(input, "You: ")
            query = query.strip()

            if not query:
                continue

            if query.lower() in ('quit', 'exit', 'q'):
                print("Goodbye!")
                break

            result = await agent.ainvoke({"messages": [("user", query)]})

            final_message = result["messages"][-1].content
            print(f"\nAgent: {final_message}\n")

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}\n")

if __name__ == "__main__":
    asyncio.run(main())