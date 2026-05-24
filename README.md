# Bloom Aesthetics Clinic AI Agent

This project is a simple terminal-based customer support AI agent for a fictional business called **Bloom Aesthetics Clinic**. It uses **LangChain** with **Groq**(I was not able to use  OpenAI or Anthropic Claude API because they are paid , and i have already used up all the free credits) to simulate a clinic assistant that can:

- answer service and pricing questions
- collect booking preferences for lead qualification
- detect medical or risky queries
- escalate complaints, medical concerns, refund disputes, or human-support requests
- keep a structured conversation summary during the chat

The chatbot does not connect to a real calendar or booking system. It only collects customer intent and preferred scheduling details so a human team can follow up later.

## Project Files

- [`main.py`](./main.py): Main application entry point. Builds the agent, defines the tools, runs the terminal chat loop, and prints the final conversation summary.
- [`system_prompt.md`](./system_prompt.md): The operating rules and business SOP used as the system prompt for the agent.
- [`test_conversation.md`](./test_conversation.md): Example conversations showing expected behavior, including successful qualification and escalation cases.
- [`pyproject.toml`](./pyproject.toml): Python project metadata and dependency list.
- [`uv.lock`](./uv.lock): Lockfile used by `uv` for reproducible installs.
- `.env`: Local environment file for secrets such as `GROQ_API_KEY`. This file is not meant to be committed.

## Requirements

- Python `3.10` or newer
- A Groq API key

## Environment Setup

Create a `.env` file in the project root with:

```env
GROQ_API_KEY=your_groq_api_key_here
```

The app will fail to start if `GROQ_API_KEY` is missing.

## Install With uv

[`uv`](https://docs.astral.sh/uv/) is a fast Python package and environment manager. If you already have it installed, this is the easiest setup path.

### 1. Install dependencies

```powershell
uv sync
```

### 2. Run the chatbot

```powershell
uv run python main.py
```

## If You Do Not Have uv

You can install `uv` in one of these ways.

### Windows PowerShell

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### Using pip

```powershell
pip install uv
```

After installation, verify it:

```powershell
uv --version
```

Then return to the project steps:

```powershell
uv sync
uv run python main.py
```

## Install Without uv

If you prefer regular Python tooling, you can use `venv` and `pip`.

### 1. Create a virtual environment

```powershell
python -m venv .venv
```

### 2. Activate it

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install langchain langchain-groq python-dotenv
```

### 4. Run the chatbot

```powershell
python main.py
```

## How To Use

Run the program and chat with it in the terminal.

Example flow:

1. The assistant greets the customer.
2. The user asks about a treatment, pricing, or booking.
3. The agent updates an internal conversation state using tools.
4. If enough booking details are collected, the agent switches into FAQ mode.
5. If the user raises a medical concern, complaint, frustration, refund dispute, or asks for a human, the agent escalates immediately.
6. When the chat ends, the program prints a JSON conversation summary.

To exit manually, type:

```text
exit
```

You can also use:

```text
quit
bye
```

## Current Dependencies

From `pyproject.toml`, this project currently uses:

- `langchain`
- `langchain-groq`
- `python-dotenv`

## What The Agent Tracks

The conversation state includes:

- `customer_intent`
- `service_interest`
- `booking_interest`
- `preferred_schedule`
- `medical_concern_detected`
- `escalated`
- `escalation_reason`
- `next_action`

This is stored in memory during runtime and printed at the end of the conversation.

## Notes

- The clinic is closed on Sundays.
- The assistant should not confirm live appointment availability.
- The assistant should not give medical advice.
- The business rules come from [`system_prompt.md`](./system_prompt.md).
- Example expected behavior is documented in [`test_conversation.md`](./test_conversation.md).

## Trade-Offs And Known Limitations

- The project uses `langchain-groq` with the Groq-hosted `openai/gpt-oss-120b` model because paid OpenAI or Anthropic access was not available for this assignment.
- The assistant depends mainly on prompt instructions and tool use rather than hard external policy enforcement, so some edge-case behavior is still model-dependent.
- There is no live booking, calendar, CRM, or handoff integration. The bot only collects preferences and prints a local conversation summary at the end.
- The clinic knowledge is static and comes from [`system_prompt.md`](./system_prompt.md), so changing services, prices, or policies requires editing the prompt content.
- Conversation state is stored only in memory during runtime and is not persisted across sessions.
- The sample conversations are illustrative examples, not automated tests, so they do not guarantee correct behavior for every possible phrasing.
- The main escalation labels in the code and documentation have been corrected, though some sample conversation phrasing may still be refined over time.

## Quick Start

If you want the shortest path:

```powershell
uv sync
```

Add `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Run:

```powershell
uv run python main.py
```
