# Instructions for Claude in this repository

This repository holds a weather agent for Tulsa, Oklahoma, defined in
`.claude/agents/tulsa-weather.md`.

- For any question about the weather in Tulsa, hand it to the
  `tulsa-weather` agent. Don't search the web or fetch the forecast yourself.
- Never guess a weather.gov grid point or `gridpoints` address. The agent
  looks up the right one from Tulsa's coordinates.
- If the agent can't reach the National Weather Service, say so plainly
  rather than answering from other sources.
