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
