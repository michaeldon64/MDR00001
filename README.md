# Tulsa Weather Agent

My first AI agent. It checks the National Weather Service forecast for Tulsa,
Oklahoma and explains it in plain English. It's built from configuration and
instructions only: there is no program code in this repository.

## What's an agent?

An agent is made of a few parts working together:

| Part | What it is here |
| --- | --- |
| **Model** (the brain) | Claude, which reads, reasons and writes. |
| **Instructions** | The text in [`.claude/agents/tulsa-weather.md`](.claude/agents/tulsa-weather.md): who the agent is and how to do its job. |
| **Tools** | `WebFetch`, which lets Claude read a web address. It's the only tool this agent may use. |
| **Loop** (the harness) | Claude Code. It hands Claude the instructions, runs each tool Claude asks for, gives back the result, and repeats until Claude has an answer. |
| **Trigger** | You, asking a question. (A schedule could trigger it later.) |

## How a request flows

1. You ask Claude Code something like "What's the weather in Tulsa?"
2. Claude Code sees that the question matches the agent's description and
   hands it to the `tulsa-weather` agent.
3. The agent fetches `https://api.weather.gov/points/36.154,-95.9928`,
   which returns a link to the forecast for that spot.
4. The agent fetches that forecast link.
5. The agent reads the forecast and writes a short, friendly summary.

## Files

- `.claude/agents/tulsa-weather.md`: the agent. A header (name, description,
  allowed tools) followed by plain-English instructions.
- `CLAUDE.md`: standing instructions for the main Claude in this repository.
  Claude Code reads it at the start of every session. It tells the main Claude
  to hand Tulsa weather questions to the agent instead of answering itself.
- `README.md`: this explanation.

## Try it

1. Install [Claude Code](https://code.claude.com/docs).
2. Open this repository's folder with Claude Code.
3. Ask: "Use the tulsa-weather agent to tell me today's forecast."

## Data source

Forecasts come from the free National Weather Service API at
[api.weather.gov](https://www.weather.gov/documentation/services-web-api).
No account or key is needed.

---

# Multi-city weather agent (`weather_agent.py`)

The Tulsa agent above runs inside Claude Code, which supplies the loop for
you. `weather_agent.py` is the same idea written as a small Python program, so
you can see the loop yourself. It answers questions that need more than one
city, such as "Where's better for a hike tomorrow, Tulsa or Denver?"

## How the loop works

Instead of one tool per city, the model gets one general tool:
`get_weather(city)`. Then the program repeats these steps:

1. Send the conversation (your question, plus everything so far) to Claude.
2. Claude replies. If it wants data, it stops with `stop_reason == "tool_use"`
   and says which tool to call, for example `get_weather("Tulsa")`.
3. The program runs that tool and adds the result to the conversation.
4. Back to step 1. Claude reads the result and decides: call the tool again
   (say, for Denver), or answer.
5. When Claude stops for any other reason, it has written its final answer and
   the loop ends.

The program never decides how many cities to look up. The model does. That
decision-making is what makes it an agent rather than a fixed script. Claude
may also ask for both cities in one reply; the loop handles that by running
every tool call in the reply before going round again.

Each tool call is printed as it happens, so you can watch the loop:

```
Question: Where's better for a hike tomorrow, Tulsa or Denver?

  [turn 1] model called get_weather({'city': 'Tulsa'})
  [turn 1] model called get_weather({'city': 'Denver'})
...the final answer...
```

## Run it

```
pip install -r requirements.txt
ant auth login        # or set ANTHROPIC_API_KEY
python weather_agent.py "Where's better for a hike tomorrow, Tulsa or Denver?"
```

`ant auth login` signs you in with a Claude Console account (separate from
claude.ai), and the program picks that up on its own. Calls to Claude are
billed to that account. If Claude Code ever warns that its own `/login` is
expiring, run `/login` first, so Claude Code doesn't switch over to this
Console sign-in.

The program knows a short list of cities (the `CITIES` table near the top).
To add one, add its name and latitude/longitude. The National Weather Service
covers the US only.

## A friendly chat page (`chat_app.py`)

`chat_app.py` puts the same agent behind a chat page in your web browser,
using [Streamlit](https://streamlit.io). You type a question, watch each
`get_weather` call appear as the agent makes it, and read the answer. The
agent remembers the conversation, so you can ask follow-ups like "And the day
after?". "Start a new chat" in the sidebar clears it.

```
pip install -r requirements.txt
streamlit run chat_app.py
```

Your browser opens at `http://localhost:8501`. Stop the page with Ctrl+C in
the terminal.

The page runs only on your own computer: "localhost" means "this machine", so
nobody else can reach it, and it stops when you close the terminal. Making it
reachable from anywhere means running the same code on a server in the cloud
(for example Streamlit Community Cloud), with your API key stored as a secret
on that server and some kind of sign-in so strangers can't spend your credits.
