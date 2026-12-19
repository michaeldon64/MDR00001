"""
A multi-city weather agent, written to show how an agent loop works.

Ask it something like:

    python weather_agent.py "Where's better for a hike tomorrow, Tulsa or Denver?"

The model (Claude) gets ONE tool, get_weather(city). It decides for itself
which cities to look up and how many times to call the tool. Our code just
runs each tool call it asks for, hands back the result, and repeats until
Claude writes a final answer.
"""

import json
import sys

import anthropic
import requests

MODEL = "claude-opus-5-5"

# The National Weather Service asks every program to identify itself.
NWS_HEADERS = {"User-Agent": "multi-city-weather-agent (learning project)"}

# Latitude and longitude for each city the agent knows about.
# The NWS only covers the United States, and it looks forecasts up by
# coordinates, so we keep a small list here. Add a city by adding a line.
CITIES = {
    "tulsa": (36.154, -95.9928),
    "denver": (39.7392, -104.9903),
    "oklahoma city": (35.4676, -97.5164),
    "dallas": (32.7767, -96.797),
    "kansas city": (39.0997, -94.5786),
    "chicago": (41.8781, -87.6298),
    "seattle": (47.6062, -122.3321),
}


# ---------------------------------------------------------------------------
# 1. The tool: a plain Python function
# ---------------------------------------------------------------------------

def get_weather(city: str) -> str:
    """Fetch the NWS forecast for one city and return it as JSON text."""
    coords = CITIES.get(city.strip().lower())
    if coords is None:
        known = ", ".join(name.title() for name in CITIES)
        raise ValueError(f"I don't know where {city!r} is. Known cities: {known}.")
    lat, lon = coords

    # Step 1: ask the NWS which forecast covers these coordinates.
    # We never type a "gridpoints" address ourselves: the NWS tells us the
    # right forecast link, so we can't accidentally fetch the wrong place.
    point = requests.get(
        f"https://api.weather.gov/points/{lat},{lon}", headers=NWS_HEADERS, timeout=15
    )
    point.raise_for_status()
    forecast_url = point.json()["properties"]["forecast"]

    # Step 2: fetch that forecast.
    forecast = requests.get(forecast_url, headers=NWS_HEADERS, timeout=15)
    forecast.raise_for_status()
    periods = forecast.json()["properties"]["periods"]

    # Keep the next 6 periods (about 3 days) and only the useful fields,
    # so the model gets a short, clear result.
    summary = [
        {
            "name": p["name"],  # e.g. "Tonight", "Saturday"
            "start": p["startTime"],
            "temperature_f": p["temperature"],
            "chance_of_rain_pct": (p.get("probabilityOfPrecipitation") or {}).get("value"),
            "wind": f'{p["windSpeed"]} {p["windDirection"]}',
            "forecast": p["detailedForecast"],
        }
        for p in periods[:6]
    ]
    return json.dumps({"city": city.title(), "periods": summary})


# ---------------------------------------------------------------------------
# 2. The tool's description: what the model reads to decide when to use it
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "get_weather",
        "description": (
            "Get the official National Weather Service forecast for one US city "
            "for the next few days. Call it once per city you need."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name, e.g. Tulsa"},
            },
            "required": ["city"],
            "additionalProperties": False,
        },
        "strict": True,  # Claude's tool inputs will always match the schema above.
    }
]

SYSTEM_PROMPT = (
    "You are a friendly weather assistant. Use the get_weather tool to look up "
    "every city the question needs; never guess a forecast. When comparing "
    "cities, say which one wins and why in a sentence or two, then give the key "
    "numbers for each. If a tool call fails, say plainly that you couldn't get "
    "that city's forecast from the National Weather Service."
)


def run_tool(name: str, tool_input: dict) -> str:
    """Run the tool the model asked for. Our only tool is get_weather."""
    if name == "get_weather":
        return get_weather(tool_input["city"])
    raise ValueError(f"Unknown tool: {name}")


# ---------------------------------------------------------------------------
# 3. The agent loop
# ---------------------------------------------------------------------------

def print_tool_call(turn: int, name: str, tool_input: dict) -> None:
    """The default way to show a tool call: print it in the terminal."""
    print(f"  [turn {turn}] model called {name}({tool_input})")


def ask(question: str, messages: list | None = None, on_tool_call=print_tool_call) -> str:
    """Answer one question.

    messages: the conversation so far. Pass the same list every time to let
        the agent remember earlier questions (the chat page does this). Leave
        it out for a fresh, one-off question.
    on_tool_call: a function called each time the model uses a tool, so the
        caller decides how to show it (print it, or draw it on a web page).
    """
    client = anthropic.Anthropic()  # Reads your credentials (see README).

    # The conversation so far. Each trip around the loop adds to it, so the
    # model always sees everything it has asked for and learned.
    if messages is None:
        messages = []
    messages.append({"role": "user", "content": question})

    turn = 0
    while True:
        turn += 1

        # Send the whole conversation to the model.
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
            output_config={"effort": "medium"},
            # If a safety check ever declines a request, retry on a fallback model.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )

        # Save the model's reply in the conversation, tool calls included.
        messages.append({"role": "assistant", "content": response.content})

        # The model tells us WHY it stopped. "tool_use" means "I want a tool
        # run before I can continue." Anything else means it's finished.
        if response.stop_reason != "tool_use":
            break

        # The model may ask for several tools in one reply (for example
        # Tulsa AND Denver at once). Run each and collect the results.
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            on_tool_call(turn, block.name, block.input)
            try:
                result = run_tool(block.name, block.input)
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result}
                )
            except Exception as error:
                # Tell the model the tool failed, so it can explain or try again.
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": f"Error: {error}",
                        "is_error": True,
                    }
                )

        # Send all the results back together, as the next "user" message.
        # Then go round the loop again: the model reads them and decides
        # whether it needs more data or is ready to answer.
        messages.append({"role": "user", "content": tool_results})

    # Out of the loop: the model gave its final answer.
    if response.stop_reason == "refusal":
        return "Sorry, the model declined to answer that."
    return "".join(block.text for block in response.content if block.type == "text")


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Where's better for a hike tomorrow, Tulsa or Denver?"
    print(f"Question: {question}\n")
    print(ask(question))
