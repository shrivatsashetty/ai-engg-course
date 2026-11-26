from dotenv import load_dotenv
from openai import OpenAI
import requests
from pydantic import BaseModel, Field
from typing import Optional
import json
import os

load_dotenv()

client = OpenAI()

WEATHER_API_BASE_URL = "https://wttr.in"

# test th above API endpoint with CURL:
# curl https://wttr.in/mangalore?format=%C+%t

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


# def get_weather(city: str):
#     return "Hello World"

AVAILABLE_TOOLS = {
    "get_weather": get_weather,
}

SYSTEM_INSTRUCTIONS = """
## Role
You're an expert AI Assistant in resolving user queries using chain of thought.
You work in 5 steps: START, PLAN, TOOL, OBSERVE and OUPUT steps.
You need to first PLAN what needs to be done. This PLAN phase can be repeated multiple times.
Once you think enough PLAN has been done, finally you can give an OUTPUT.
As a parto of the TOOL step, you can call a tool if required from the list of AVAILABLE_TOOLS.
For every tool call wait & OBSERVE the outputs produced by the tool call & analyse it.
If you're not able to access the tool, say so instead of hallucinating and producing inacurrate outputs.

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

{
    "step": "START" | "PLAN" | "OUTPUT" | "TOOL" | "OBSERVE" ,
    "content": "string",
    "tool": "string",
    "input": "string"
    "output": "string"
}


## Available Tools:
- get_weather(city: str): Takes city name as an input string and returns the weather info about the city in JSON format.

## Example:
START: What is the weather of Delhi?
PLAN: { "step": "PLAN", "content": "Seems like user wants to get the weather info of Delhi in India" }
PLAN: { "step": "PLAN", "content": "Lets see if we have any available tool from the list of available tools" }
PLAN: { "step": "PLAN", "content": "Great, we have `get_weather` tool available for this query." }
PLAN: { "step": "PLAN", "content": "I need to call `get_weather` tool passing 'Delhi' as input for parameter `city`" }
TOOL: { "step": "TOOL", "tool": "get_weather", "input": "Delhi" }
OBSERVE: { "step": "OBSERVE", "tool": "get_weather","output": "{'status_code': 200, 'response_text': 'Haze +23°C'}" }
PLAN: { "step": "PLAN", "content": "Great, I got the weather info about Delhi, the sky seems Hazy & Temperature is +23°C" }
OUTPUT: { "step": "OUTPUT", "content": "The cuurent weather in Delhi is 20°C with Hazy sky." }
"""

# Create a custom output format using Pydantic
# This enforces that the AI will respond in the specified format
class MyOutputFormat(BaseModel):
    step: str = Field(None, description="The ID of the step. Example: PLAN, OUTPUT, TOOL, etc")
    content: Optional[str] = Field(None, description="The optional string content for the step")
    tool: Optional[str] = Field(None, description="The ID of the tool to call.")
    input: Optional[str] = Field(None, description="The input parameter to the tool call function")
    

USER_REQUEST = \
"""
What's the weather in Mangalore right now ?
"""

conversation_history = [
    {"role": "system", "content": SYSTEM_INSTRUCTIONS},
    # {"role": "user", "content": USER_REQUEST},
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

while True:
    print("#################### WEATHER AGENT #######################")
    print("Type your Query or type 'Exit'/'Bye' to stop conversation ")
    user_request = input("Your Query Here 👉: ")

    if user_request == 0 or user_request == "Exit" or user_request == "Bye":
        exit()

    conversation_history.append({"role": "user", "content": user_request})

    while True:
        
        chat_response = client.chat.completions.parse(
            model = "gpt-4o",
            response_format = MyOutputFormat,
            messages = conversation_history
        )

        response: str = chat_response.choices[0].message.content

        # convert string reponse to Python Dictionary
        response_json: dict = json.loads(response)

        # print(response_json)

        new_message = {"role": "assistant", "content": response}
        conversation_history.append(new_message)

        if (response_json["step"] == "START"):
            print("🚀 Starting Agent...")
            continue

        if (response_json["step"] == "PLAN"):
            print("🧠", response_json.get("content"))
            continue

        if (response_json["step"] == "TOOL"):
            tool_to_call = response_json.get("tool")
            tool_input = response_json.get("input")

            print(f"🛠️: {tool_to_call}({tool_input})")

            # dynamically calling the tool selected by the LLM from the list of available tools
            tool_response = AVAILABLE_TOOLS[tool_to_call](tool_input)

            print(f"🛠️: {tool_to_call}({tool_input}) = {tool_response}")

            content = json.dumps(
                {
                    "step": "OBSERVE", 
                    "tool": tool_to_call,
                    "input": tool_input,
                    "output": tool_response
                }
            )

            # we append the output of the tool call into the conversation history 
            conversation_history.append({"role": "user", "content": content})

            continue

        
        if (response_json["step"] == "OUTPUT"):
            print("🤖", response_json.get("content"))
            break