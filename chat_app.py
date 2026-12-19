"""
A friendly chat page for the weather agent.

Run it with:

    streamlit run chat_app.py

Streamlit turns this Python file into a web page and opens it in your
browser. The page runs on YOUR computer (at http://localhost:8501), so only
you can reach it. The agent itself is unchanged: we call the same ask()
function from weather_agent.py and just show its work on the page.

How Streamlit works, in one sentence: every time you send a message, it runs
this whole file again from the top. Anything we want to keep between runs,
like the chat history, goes in st.session_state.
"""

import streamlit as st

from weather_agent import ask

st.set_page_config(page_title="Weather Agent", page_icon="🌤️")
st.title("🌤️ Weather Agent")
st.caption(
    "Ask about the forecast in Tulsa, Denver, Oklahoma City, Dallas, "
    "Kansas City, Chicago or Seattle. Forecasts come from the National Weather Service."
)

# --- Memory that survives each re-run -------------------------------------
# "chat" is what we draw on screen: a list of (role, text, tool_calls).
# "messages" is the full conversation the model sees, tool results included.
if "chat" not in st.session_state:
    st.session_state.chat = []
    st.session_state.messages = []

with st.sidebar:
    st.write("The agent remembers this conversation, so you can ask follow-ups.")
    if st.button("Start a new chat"):
        st.session_state.chat = []
        st.session_state.messages = []
        st.rerun()

# --- Draw the conversation so far ------------------------------------------
for role, text, tool_calls in st.session_state.chat:
    with st.chat_message(role):
        for call in tool_calls:
            st.caption(f"🔧 {call}")
        st.markdown(text)

# --- Handle a new question ---------------------------------------------------
question = st.chat_input("e.g. Where's better for a hike tomorrow, Tulsa or Denver?")
if question:
    # Show your question right away.
    st.session_state.chat.append(("user", question, []))
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        tool_calls = []
        # A status box that fills in as the agent works.
        status = st.status("Thinking...", expanded=True)

        def show_tool_call(turn, name, tool_input):
            """Called by the agent loop each time the model uses a tool."""
            label = f"Turn {turn}: {name}({tool_input.get('city', tool_input)})"
            tool_calls.append(label)
            status.write(f"🔧 {label}")

        # Remember where the conversation was, so a failure doesn't leave
        # a half-finished exchange in the agent's memory.
        saved_length = len(st.session_state.messages)
        try:
            answer = ask(question, st.session_state.messages, on_tool_call=show_tool_call)
            status.update(label=f"Done ({len(tool_calls)} tool calls)", state="complete", expanded=False)
        except Exception as error:
            del st.session_state.messages[saved_length:]
            answer = f"Sorry, something went wrong: {error}"
            status.update(label="Something went wrong", state="error")

        st.markdown(answer)

    st.session_state.chat.append(("assistant", answer, tool_calls))
