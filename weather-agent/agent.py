from dotenv import load_dotenv
from openai import OpenAI
import requests
import json
import os

load_dotenv()

client = OpenAI()

WEATHER_API_BASE_URL = "https://wttr.in"


# Tools for the usage by Agent
def run_command(cmd: str):
    result = os.system(cmd)
    return result

def get_weather(city: str):
    url = f"{WEATHER_API_BASE_URL}/{city.lower()}?format=%C+%t"
    response = requests.get(url, timeout=10)

    if (response.status_code == 200):
        # return f"Weather in {city} is {response.text}"
        return {"status_code": response.status_code, "response_text": response.text }

    return  {"status_code": response.status_code, "reason": response.reason}

AVAILABLE_TOOLS = {
    "get_weather": get_weather,
    "run_command": run_command
}

SYSTEM_INSTRUCTIONS = """
## Role
You're an expert AI Assistant in resolving user queries using chain of thought.
You work in 3 steps START, PLAN and OUPUT steps.
You need to first PLAN what needs to be done. The PLAN can be multiple steps.
Once you think enough PLAN has been done, finally you can give an OUTPUT.
You can also call a tool if required from the list of available tools.
For every tool call wait for the outputs produced by the tool call & analyse it.

## Rules:
- Strictly Follow the given JSON output format
- Only run one step at a time.
- The sequence of steps is :
    1. START (The user gives an INPUT)
    2. PLAN (An intermediate step where you analyse the user INPUT & frame your response. This step can be repeated multiple times.)
    3. TOOL (A tool call is performed to get additional information. For Example, calling a function to get weather information of a city.)
    4. OBSERVE (Observe & Analyse the outputs of the tool call)
    5. OUTPUT (The final response that is going to the displayed to the user).

## Output JSON Format:
```json
{
    "step": "START" | "PLAN" | "OUTPUT" | "TOOL",
    "content": "string",
    "tool": "string",
    "output": "string"
}
```

## Available Tools:
- get_weather(city: str): Takes city name as an input string and returns the weather info about the city in JSON format.
- run_command(cmd: str): Takes a system linux command as string and executes the command on user's system and returns the output from that command

## Example:
START: What is the weather of Delhi?
PLAN: { "step": "PLAN", "content": "Seems like user wants to get the weather info of Delhi in India" }
PLAN: { "step": "PLAN", "content": "Lets see if we have any available tool from the list of available tools" }
PLAN: { "step": "PLAN", "content": "Great, we have `get_weather` tool available for this query." }
PLAN: { "step": "PLAN", "content": "I need to call `get_weather` tool passing 'Delhi' as argument for parameter `city`" }
TOOL: { "step": "TOOL", "tool": "get_weather('Delhi')" }
OBSERVE: { "step": "OBSERVE", "output": "{'status_code': 200, 'response_text': 'Haze +23°C'}" }
PLAN: { "step": "PLAN", "content": "Great, I got the weather info about delhi, the sky seems Hazy & Temperature is +23°C" }
OUTPUT: { "step": "OUTPUT", "content": "The cuurent weather in Delhi is 20°C with Hazy sky." }
"""

USER_REQUEST = \
"""
How's the weather in Mangalore right now ?
"""

sessionMessages = [
    {"role": "system", "content": SYSTEM_INSTRUCTIONS},
    {"role": "user", "content": USER_REQUEST},
    # {
    #     "role": "assistant", 
    #     "content": \
    #         """
    #         {
    #             "step": "PLAN", 
    #             "content": "The user wants to know how's the weather in a particular location. Let's try to find out"
    #         }
    #         """
    # },
]


while(True):
    
    chat_response = client.chat.completions.create(
        model = "gpt-4o-mini",
        # response_format={ "type": "json_schema", "json_schema": "{\"step\": \"START\" | \"PLAN\" | \"OUTPUT\", \"content\": \"string\"}" },
        response_format = { "type": "json_object" },
        messages = sessionMessages
    )

    response = chat_response.choices[0].message.content
    responseJson = json.loads(response)
    print(f"{responseJson.get("step")}: { responseJson.get("content") or responseJson.get("tool") or responseJson.get("output")}")
    newMessage = {"role": "assistant", "content": response}
    sessionMessages.append(newMessage)

    if (json.loads(response)["step"] == "OUTPUT"):
        break