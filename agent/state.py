from typing import TypedDict, List

class AgentState(TypedDict):
    messages: List[str]
    intent: str
    name: str | None
    email: str | None
    platform: str | None

    lead_step: str | None # 'ask_name', 'ask_email', 'ask_platform', 'done'
    latest_response: str | None # Latest response from the bot
