import os
import base64
import httpx
from mcp.server.fastmcp import FastMCP
from secret_manager import get_secret
import wikipediaapi

# Initialize FastMCP server with name and network configuration
mcp = FastMCP("music-facts-server", host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))

# Retrieve Spotify API credentials from Secret Manager
SPOTIFY_CLIENT_ID = get_secret("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = get_secret("SPOTIFY_CLIENT_SECRET")

# Initialize Wikipedia API client with user agent and language
wiki = wikipediaapi.Wikipedia(
    user_agent='MusicFactsBot/1.0 (Educational Project)',
    language='en'
)

async def get_spotify_token() -> str:
    """
    Authenticates with the Spotify API using the client ID and secret to obtain
    an access token via the OAuth client credentials flow. This token is used
    for subsequent API requests.

    Returns:
        Spotify access token string

    Raises:
        httpx.HTTPError: If the token request fails
        KeyError: If the response doesn't contain an access token
    """
    # Encode credentials in Base64 for Basic authentication
    auth = base64.b64encode(
        f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}".encode()
    ).decode()

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://accounts.spotify.com/api/token",
            headers={"Authorization": f"Basic {auth}"},
            data={"grant_type": "client_credentials"}
        )
        return resp.json()["access_token"]

@mcp.tool()
async def wikipedia_summary(title: str) -> str:
    """
    Retrieves the title and summary text from a Wikipedia article. Returns an error
    message if the article doesn't exist.

    Args:
        title: The exact title of the Wikipedia article to retrieve

    Returns:
        Formatted string with article title and summary, or error message if not found
    """
    # Fetch the Wikipedia page
    page = wiki.page(title)

    if not page.exists():
        return f"Article '{title}' not found."

    return f"{page.title}\n\n{page.summary}"

@mcp.tool()
async def spotify_search_artist(artist_name: str) -> str:
    """
    Searches Spotify for an artist by name and returns their profile information
    including name, genres, follower count, popularity score, and a link to their
    Spotify profile.

    Args:
        artist_name: The name of the artist to search for

    Returns:
        Formatted string with artist details and Spotify link, or "Artist not found" message
    """
    # Get Spotify access token
    token = await get_spotify_token()

    async with httpx.AsyncClient() as client:
        # Search for the artist
        resp = await client.get(
            "https://api.spotify.com/v1/search",
            headers={"Authorization": f"Bearer {token}"},
            params={"q": artist_name, "type": "artist", "limit": 1}
        )
        artists = resp.json()["artists"]["items"]

        if artists:
            a = artists[0]
            return (
                f"Name: {a['name']}\n"
                f"Genres: {', '.join(a['genres']) or 'N/A'}\n"
                f"Followers: {a['followers']['total']:,}\n"
                f"Popularity: {a['popularity']}/100\n"
                f"Spotify Link: {a['external_urls']['spotify']}"
            )
        return "Artist not found."

@mcp.tool()
async def spotify_get_top_tracks(artist_name: str) -> str:
    """
    Searches for an artist and retrieves their top 5 most popular tracks in the US market.
    Returns track names, album names, and Spotify links for each track.

    Args:
        artist_name: The name of the artist whose top tracks to retrieve

    Returns:
        Formatted list of top tracks with album names and Spotify links, or error message
    """
    # Get Spotify access token
    token = await get_spotify_token()

    async with httpx.AsyncClient() as client:
        # Search for the artist first
        resp = await client.get(
            "https://api.spotify.com/v1/search",
            headers={"Authorization": f"Bearer {token}"},
            params={"q": artist_name, "type": "artist", "limit": 1}
        )
        artists = resp.json()["artists"]["items"]

        if not artists:
            return "Artist not found."

        artist_id = artists[0]["id"]

        # Get the artist's top tracks
        resp = await client.get(
            f"https://api.spotify.com/v1/artists/{artist_id}/top-tracks",
            headers={"Authorization": f"Bearer {token}"},
            params={"market": "US"}
        )
        tracks = resp.json()["tracks"][:5]

        # Format and return top 5 tracks with album info and links
        return "\n".join([
            f"- {t['name']} (Album: {t['album']['name']}) - {t['external_urls']['spotify']}"
            for t in tracks
        ])

@mcp.tool()
async def spotify_get_album(album_name: str, artist_name: str = "") -> str:
    """
    Searches Spotify for an album by name, optionally filtered by artist name for
    more accurate results. Returns album information including title, artist,
    release date, track count, and Spotify link.

    Args:
        album_name: The name of the album to search for
        artist_name: Optional artist name to narrow search results (default: "")

    Returns:
        Formatted string with album details and Spotify link, or "Album not found" message
    """
    # Get Spotify access token
    token = await get_spotify_token()

    # Build search query with optional artist filter
    query = f"album:{album_name}"
    if artist_name:
        query += f" artist:{artist_name}"

    async with httpx.AsyncClient() as client:
        # Search for the album
        resp = await client.get(
            "https://api.spotify.com/v1/search",
            headers={"Authorization": f"Bearer {token}"},
            params={"q": query, "type": "album", "limit": 1}
        )
        albums = resp.json()["albums"]["items"]

        if albums:
            a = albums[0]
            return (
                f"Album: {a['name']}\n"
                f"Artist: {a['artists'][0]['name']}\n"
                f"Released: {a['release_date']}\n"
                f"Tracks: {a['total_tracks']}\n"
                f"Spotify Link: {a['external_urls']['spotify']}"
            )
        return "Album not found."

if __name__ == "__main__":
    # Run the MCP server using streamable-http transport
    mcp.run(transport="streamable-http")