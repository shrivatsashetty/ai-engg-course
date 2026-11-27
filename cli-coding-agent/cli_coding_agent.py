from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field
from typing import Optional
import json
import subprocess

load_dotenv()

client = OpenAI()


# ---------------------------------------------------------------------------
# Tools available to the agent
# ---------------------------------------------------------------------------
def run_command(command: str, args: str = "") -> dict:
    """
    Run a shell command and return a JSON-serializable result.

    shell=True lets the model use redirection (>), pipes (|) and globs (*),
    which the system prompt's examples rely on.
    """
    try:
        result = subprocess.run(
            f"{command} {args}".strip(),
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": "Command timed out after 30s"}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e)}


AVAILABLE_TOOLS = {
    "run_command": run_command,
}

# Raw string so the \" escapes in the JSON examples reach the model intact.
SYSTEM_INSTRUCTIONS = r"""
## Role
You're an expert AI Assistant in resolving user queries using chain of thought.
You work in 5 steps: START, PLAN, TOOL, OBSERVE and OUTPUT steps.
You need to first PLAN what needs to be done. This PLAN phase can be repeated multiple times.
Once you think enough PLAN has been done, finally you can give an OUTPUT.
As part of the TOOL step, you can call a tool if required from the list of AVAILABLE_TOOLS.
For every tool call wait & OBSERVE the outputs produced by the tool call & analyse it.
If you're not able to access a tool, say so instead of hallucinating and producing inaccurate outputs.

## Rules:
- Strictly follow the given JSON output format.
- Only run one step at a time.
- The sequence of steps is:
    1. START (The user gives an INPUT)
    2. PLAN (An intermediate step where you analyse the user INPUT & frame your response. This step can be repeated multiple times.)
    3. TOOL (A tool call is performed to get additional information. For example, running a CLI command to list files.)
    4. OBSERVE (Observe & analyse the outputs of the tool call. The OBSERVE message is sent to you by the system, you never produce it yourself.)
    5. OUTPUT (The final response that is going to be displayed to the user.)
- The OBSERVE output is a JSON object with the keys "returncode", "stdout" and "stderr". A returncode of 0 means success.
- Commands run in a real shell, so redirection (>), pipes (|) and globs (*) work.

## Output JSON Format:

{
    "step": "START" | "PLAN" | "OUTPUT" | "TOOL" | "OBSERVE",
    "content": "string",
    "tool": "string",
    "input": "string",
    "args": "string"
}

## Available Tools:
- run_command(command: str, args: str): Run CLI commands on the computer. `command` is the program name and `args` is the full argument string.

## Example:
START: Create a hello-world Python app within the "apps" directory ?

PLAN: { "step": "PLAN", "content": "Seems like user wants a new app to be created within the 'apps' folder" }

PLAN: { "step": "PLAN", "content": "Let me check if the folder exists in the current directory by running a CLI command" }

PLAN: { "step": "PLAN", "content": "First lets see if we have any available tool from the list of available tools to run CLI commands" }

PLAN: { "step": "PLAN", "content": "Great, we have `run_command` tool available." }

PLAN: { "step": "PLAN", "content": "I need to call `run_command` passing 'ls' as `input` and '-a' as `args` to list the contents of the current directory" }

TOOL: { "step": "TOOL", "tool": "run_command", "input": "ls", "args": "-a" }

OBSERVE: { "step": "OBSERVE", "tool": "run_command", "output": { "returncode": 0, "stdout": ".  ..  apps  cli_coding_agent.py  docs  .env  requirements.txt  .venv\n", "stderr": "" } }

PLAN: { "step": "PLAN", "content": "Great, now I have the contents of the current directory and I can see the directory 'apps' exists." }

PLAN: { "step": "PLAN", "content": "Now I need to use the tool 'run_command' to create a sub-directory within 'apps' and then add a code file within it for the Hello World Python app" }

TOOL: { "step": "TOOL", "tool": "run_command", "input": "mkdir", "args": "./apps/hello-world-app" }

OBSERVE: { "step": "OBSERVE", "tool": "run_command", "output": { "returncode": 0, "stdout": "", "stderr": "" } }

PLAN: { "step": "PLAN", "content": "The returncode is 0 so no error occurred. Let me check if the directory was created by running 'ls'" }

TOOL: { "step": "TOOL", "tool": "run_command", "input": "ls", "args": "./apps/" }

OBSERVE: { "step": "OBSERVE", "tool": "run_command", "output": { "returncode": 0, "stdout": "hello-world-app\n", "stderr": "" } }

PLAN: { "step": "PLAN", "content": "I can see the directory 'hello-world-app' is created within './apps'. Now I'll add a code file within it using the run_command tool again" }

TOOL: { "step": "TOOL", "tool": "run_command", "input": "echo", "args": "\"print('Hello World')\" > ./apps/hello-world-app/hello_world.py" }

OBSERVE: { "step": "OBSERVE", "tool": "run_command", "output": { "returncode": 0, "stdout": "", "stderr": "" } }

PLAN: { "step": "PLAN", "content": "There's no error. Let me verify the file by using the run_command tool again." }

TOOL: { "step": "TOOL", "tool": "run_command", "input": "cat", "args": "./apps/hello-world-app/hello_world.py" }

OBSERVE: { "step": "OBSERVE", "tool": "run_command", "output": { "returncode": 0, "stdout": "print('Hello World')\n", "stderr": "" } }

OUTPUT: { "step": "OUTPUT", "content": "The app was created successfully at ./apps/hello-world-app/hello_world.py" }
"""


# ---------------------------------------------------------------------------
# Structured output format enforced on the model's replies
# ---------------------------------------------------------------------------
class MyOutputFormat(BaseModel):
    step: str = Field(..., description="The ID of the step. Example: PLAN, OUTPUT, TOOL, etc")
    content: Optional[str] = Field(None, description="The optional string content for the step")
    tool: Optional[str] = Field(None, description="The ID of the tool to call.")
    input: Optional[str] = Field(None, description="The input parameter to the tool call function")
    args: Optional[str] = Field(None, description="Additional CLI arguments for the tool")


conversation_history = [
    {"role": "system", "content": SYSTEM_INSTRUCTIONS},
]


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
while True:
    print("#################### CODING AGENT #######################")
    print("Type your Query or type 'Exit'/'Bye' to stop conversation")
    user_request = input("Your Query Here 👉: ")

    if user_request.strip().lower() in ("exit", "bye"):
        exit()

    conversation_history.append({"role": "user", "content": user_request})

    while True:
        chat_response = client.chat.completions.parse(
            model="gpt-4o",
            response_format=MyOutputFormat,
            messages=conversation_history,
        )

        message = chat_response.choices[0].message

        # The model may refuse, in which case there is no parsed object
        if message.parsed is None:
            print("🤖", message.refusal or "No valid response received from the model.")
            break

        parsed: MyOutputFormat = message.parsed

        # Keep the raw JSON string in the history so the model sees its own format
        conversation_history.append({"role": "assistant", "content": message.content})

        step = parsed.step

        if step == "START":
            print("🚀 Starting Agent...")
            continue

        if step == "PLAN":
            print("🧠", parsed.content)
            continue

        if step == "TOOL":
            tool_to_call = parsed.tool
            tool_input = parsed.input or ""
            tool_args = parsed.args or ""

            print(f"🛠️: {tool_to_call}({tool_input}, {tool_args})")

            tool_fn = AVAILABLE_TOOLS.get(tool_to_call)

            if tool_fn is None:
                # Hallucinated tool name: report it back instead of crashing
                tool_response = {
                    "returncode": -1,
                    "stdout": "",
                    "stderr": f"Unknown tool: {tool_to_call}",
                }
            else:
                # Safety: ask for confirmation before running anything on the machine
                confirm = input(f"⚠️  Run `{tool_input} {tool_args}`? (y/n): ")
                if confirm.strip().lower() != "y":
                    tool_response = {
                        "returncode": -1,
                        "stdout": "",
                        "stderr": "User denied execution",
                    }
                else:
                    tool_response = tool_fn(tool_input, tool_args)

            print(f"🛠️: {tool_to_call}({tool_input}, {tool_args}) = {tool_response}")

            content = json.dumps(
                {
                    "step": "OBSERVE",
                    "tool": tool_to_call,
                    "input": tool_input,
                    "args": tool_args,
                    "output": tool_response,  # a dict, so it serializes cleanly
                }
            )

            # Feed the tool result back into the conversation
            conversation_history.append({"role": "user", "content": content})
            continue

        if step == "OUTPUT":
            print("🤖", parsed.content)
            break

        # Unknown step: bail out of the inner loop rather than looping forever
        print(f"⚠️  Unexpected step '{step}' received, stopping this turn.")
        break