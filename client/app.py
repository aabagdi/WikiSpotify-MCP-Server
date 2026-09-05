import chainlit as cl
from agent import create_music_agent
import client

@cl.on_chat_start
async def start():
    """
    Initialize the agent when a chat session starts.
    
    It establishes the MCP server connection, creates the music agent, and sets up
    the session state to store the agent instance and conversation history.

    Session state:
    - agent: The LangChain agent instance
    - message_history: List of (role, content) tuples for conversation context
    """

    # Attempt to connect to the MCP server
    if not await client.initialize():
        await cl.Message(content="Failed to connect to MCP server. Make sure it's running!").send()
        return

    # Create the agent and store it in the session
    agent = create_music_agent()
    cl.user_session.set("agent", agent)
    cl.user_session.set("message_history", [])

    # Send welcome message with usage instructions
    await cl.Message(
        content=f"""# Music Facts Agent

Ask me anything about music, artists, or albums. I can search Wikipedia for historical information and Spotify for current stats!

**Examples:**
- "Tell me about The Beatles"
- "What are Nirvana's top tracks?"
- "Find information about the album Dark Side of the Moon"
"""
    ).send()

@cl.on_message
async def main(message: cl.Message):
    """
    Handle incoming messages from the user.

    It retrieves the agent and conversation history from the session, invokes the agent
    with the user's message, and sends back the agent's response.

    Args:
        message: The Chainlit message object containing the user's input
    """

    # Retrieve agent and conversation history from session
    agent = cl.user_session.get("agent")
    message_history = cl.user_session.get("message_history", []) # Create array of strings for message history

    if not agent:
        await cl.Message(content="Agent not initialized. Please refresh the page.").send()
        return

    msg = cl.Message(content="")
    await msg.send()

    try:
        message_history.append(("user", message.content))

        result = await agent.ainvoke({"messages": message_history})

        final_msg = result["messages"][-1]

        # Handle different message formats (object, dict, or string)
        if hasattr(final_msg, 'content'):
            final_message = final_msg.content
        elif isinstance(final_msg, dict) and 'content' in final_msg:
            final_message = final_msg['content']
        else:
            final_message = str(final_msg)

        # If the message content is a list, extract text from each item
        if isinstance(final_message, list):
            text_parts = []
            for item in final_message:
                if isinstance(item, dict) and 'text' in item:
                    text_parts.append(item['text'])
                elif isinstance(item, str):
                    text_parts.append(item)
                else:
                    text_parts.append(str(item))
            final_message = '\n'.join(text_parts)

        # Handle edge cases: None, non-string, or empty responses
        if final_message is None:
            final_message = "No response from agent."
        elif not isinstance(final_message, str):
            final_message = str(final_message)

        if not final_message.strip():
            final_message = "The agent returned an empty response."

        # Add assistant response to history and save to session
        message_history.append(("assistant", final_message))
        cl.user_session.set("message_history", message_history)

        msg.content = final_message
        await msg.update()
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        msg.content = f"Error: {str(e)}\n\nDetails:\n```\n{error_details}\n```"
        await msg.update()