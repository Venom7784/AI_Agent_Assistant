import os
import json
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain.tools import tool
from pydantic import BaseModel, ConfigDict, Field


DEFAULT_CONVERSATION_STATE = {
    "customer_intent": "",
    "service_interest": "",
    "booking_interest": True,
    "preferred_schedule": "",
    "medical_concern_detected": False,
    "escalated": False,
    "escalation_reason": "",
    "next_action": "",
}

STARTING_MESSAGE = (
    "Hello, welcome to Bloom Aesthetics Clinic. How can I help you today?"
)

FAQ_MODE_REMINDER = (
    "Booking details are already collected. Do not ask more booking qualification "
    "questions. From now on, only answer FAQ or operational questions unless "
    "escalation is required."
)


class ConversationStateStore:
    def __init__(self) -> None:
        self._state = DEFAULT_CONVERSATION_STATE.copy()
        self.human_handoff_payload: dict[str, Any] | None = None

    def get_state(self) -> dict[str, Any]:
        return self._state.copy()

    def update_state(self, **updates: Any) -> dict[str, Any]:
        for key, value in updates.items():
            if key in self._state and value is not None:
                self._state[key] = value
        return self.get_state()

    def escalate(self, reason: str = "") -> None:
        self._state["escalated"] = True
        if reason:
            self._state["escalation_reason"] = reason
        self.human_handoff_payload = self.get_state()


class UpdateConversationStateInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_intent: str | None = Field(
        default=None,
        description=(
            "Short label for the customer's main goal, such as pricing inquiry, "
            "booking request, consultation request, complaint, refund request, or "
            "human support request."
        ),
    )
    service_interest: str | None = Field(
        default=None,
        description=(
            "Exact treatment or service the customer is asking about, such as Botox, "
            "Dermal Fillers, Chemical Peel, Skin Rejuvenation Therapy, "
            "Microneedling, or Consultation."
        ),
    )
    booking_interest: bool | None = Field(
        default=None,
        description=(
            "Set to true only when the customer wants to book or schedule. Set to "
            "false when the customer clearly does not want booking help."
        ),
    )
    preferred_schedule: str | None = Field(
        default=None,
        description=(
            "The customer's preferred day, date, or time in plain text, such as "
            "'Saturday afternoon' or 'next Tuesday at 3 PM'."
        ),
    )
    medical_concern_detected: bool | None = Field(
        default=None,
        description=(
            "Set to true only if the customer mentions a medical, allergy, safety, "
            "pregnancy, reaction, infection, swelling, bleeding, or pain concern."
        ),
    )
    escalation_reason: str | None = Field(
        default=None,
        description=(
            "Short reason for why the conversation should be or was escalated, such "
            "as medical question, complaint, refund dispute, or customer requested a human."
        ),
    )
    next_action: str | None = Field(
        default=None,
        description=(
            "Short description of the next step, such as ask for preferred time, "
            "share booking channels, or wait for human follow-up."
        ),
    )


class EscalateToHumanInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(
        default="",
        description=(
            "Required short reason for escalating to a human, such as medical "
            "question, complaint, refund dispute, or explicit human request."
        ),
    )


def load_environment() -> None:
    env_path = Path(__file__).parent / ".env"
    if load_dotenv is not None and env_path.exists():
        load_dotenv(env_path)

    if not os.getenv("GROQ_API_KEY"):
        raise EnvironmentError(
            "GROQ_API_KEY is missing. Add it to your .env file or environment."
        )


def load_system_prompt() -> str:
    prompt_path = Path(__file__).parent / "system_prompt.md"
    return prompt_path.read_text(encoding="utf-8")


def booking_details_complete(state: dict[str, Any]) -> bool:
    return bool(
        state.get("booking_interest")
        and state.get("customer_intent")
        and state.get("service_interest")
        and state.get("preferred_schedule")
    )


def user_wants_to_end_conversation(query: str) -> bool:
    normalized = query.strip().lower()
    closing_phrases = (
        "thank you",
        "thanks",
        "that's all",
        "thats all",
        "i am done",
        "i'm done",
        "done with the conversation",
        "done for now",
        "no more questions",
    )
    return any(phrase in normalized for phrase in closing_phrases)


def build_agent():
    system_prompt = load_system_prompt()
    load_environment()
    state_store = ConversationStateStore()

    @tool(args_schema=UpdateConversationStateInput)
    def update_conversation_state(
        customer_intent: str | None = None,
        service_interest: str | None = None,
        booking_interest: bool | None = None,
        preferred_schedule: str | None = None,
        medical_concern_detected: bool | None = None,
        escalation_reason: str | None = None,
        next_action: str | None = None,
    ) -> dict[str, Any]:
        """Update the shared customer conversation summary."""
        return state_store.update_state(
            customer_intent=customer_intent,
            service_interest=service_interest,
            booking_interest=booking_interest,
            preferred_schedule=preferred_schedule,
            medical_concern_detected=medical_concern_detected,
            escalation_reason=escalation_reason,
            next_action=next_action,
        )

    @tool
    def get_conversation_state() -> dict[str, Any]:
        """Return the current customer conversation summary."""
        return state_store.get_state()

    @tool(args_schema=EscalateToHumanInput)
    def escalate_to_human(reason: str = "") -> str:
        """Escalate the conversation to a human and attach the current summary."""
        state_store.escalate(reason=reason)
        return "escalated to human"

    model = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
    )

    agent = create_agent(
        model=model,
        tools=[update_conversation_state, get_conversation_state, escalate_to_human],
        system_prompt=system_prompt,
    )
    return agent, state_store


def main() -> None:
    agent, state_store = build_agent()
    messages: list[dict[str, str]] = [{"role": "assistant", "content": STARTING_MESSAGE}]

    print(f"Assistant: {STARTING_MESSAGE}")

    while True:
        query = input("User: ").strip()
        if query.lower() in {"exit", "quit", "bye"}:
            print("Assistant: Goodbye!")
            break
        if not query:
            continue

        messages.append({"role": "user", "content": query})
        input_messages = messages
        if booking_details_complete(state_store.get_state()):
            input_messages = [
                {"role": "system", "content": FAQ_MODE_REMINDER},
                *messages,
            ]

        result = agent.invoke({"messages": input_messages})
        answer = result["messages"][-1].content

        if state_store.get_state()["escalated"]:
            print("Assistant: escalated to human")
            break

        print(f"Assistant: {answer}")
        messages.append({"role": "assistant", "content": answer})

        if user_wants_to_end_conversation(query):
            break

    print("Conversation Summary:")
    print(json.dumps(state_store.get_state(), indent=2))


if __name__ == "__main__":
    main()
