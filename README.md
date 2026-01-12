# AutoStream AI Agent - Social-to-Lead Agentic Workflow

## Overview
This is a conversational AI agent for **AutoStream**, a fictional SaaS product providing automated video editing tools for content creators. The agent uses **LangGraph** to orchestrate a multi-step workflow that:

1. **Detects user intent** (greeting, pricing inquiry, or high-intent lead)
2. **Answers questions** using RAG (Retrieval-Augmented Generation)
3. **Captures leads** through a multi-turn conversation flow
4. **Executes tools** (mock lead capture API)

---

## Features

### ✅ Intent Identification
- **LLM-based classification** using Gemini 2.5 Flash
- Classifies into: `greeting`, `pricing`, or `high_intent`
- Handles nuanced inputs like "I'm curious about the pro costs"

### ✅ RAG-Powered Knowledge Retrieval
- **Vector embeddings** using Google's `text-embedding-004`
- **ChromaDB** for local vector storage
- Retrieves accurate information from knowledge base:
  - **Basic Plan**: $29/month, 10 videos/month, 720p
  - **Pro Plan**: $79/month, Unlimited videos, 4K, AI captions
  - **Policies**: No refunds after 7 days, 24/7 support on Pro only

### ✅ Non-Blocking Lead Collection
- **State machine pattern** for multi-turn conversations
- Collects: Name → Email → Platform
- No blocking `input()` calls (ready for web deployment)

### ✅ Tool Execution
- Calls `mock_lead_capture()` only after collecting all 3 fields
- Prevents premature tool triggering

---

## Architecture

### Why LangGraph?
I chose **LangGraph** over AutoGen because:

1. **State Management**: LangGraph provides built-in `StateGraph` with persistent state across conversation turns. This is critical for multi-step workflows like lead collection.
2. **Conditional Routing**: The `router` function allows dynamic flow control based on user intent and conversation state.
3. **Non-Blocking Design**: Unlike traditional chatbots, LangGraph nodes can return control to the main loop, making it perfect for async environments (webhooks, web apps).
4. **Production-Ready**: LangGraph is designed for real-world deployments with checkpointing, error handling, and observability.

### State Management
The `AgentState` TypedDict tracks:
```python
{
    "messages": List[str],      # Conversation history
    "intent": str,              # Current intent
    "name": str | None,         # Lead name
    "email": str | None,        # Lead email
    "platform": str | None,     # Creator platform
    "lead_step": str | None     # Current step in lead flow
}
```

The `lead_step` field acts as a state machine:
- `None` → `ask_name` → `ask_email` → `ask_platform` → `done`

Each turn, the graph:
1. Detects intent
2. Routes to appropriate node
3. Updates state
4. Returns to main loop (waits for next user input)

---

## How to Run Locally

### 1. Prerequisites
- Python 3.9+
- Google Cloud API Key (for Gemini)

### 2. Setup
```bash
# Clone/navigate to project
cd assignment

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure API Key
Create a `.env` file in the project root:
```
GOOGLE_API_KEY=your_api_key_here
```

### 4. Run the Agent
```bash
python main.py
```

### 5. Test the Flow
```
You: Hi
🤖 Hi! How can I help you with AutoStream today?

You: What's the price of the Pro plan?
🤖 The Pro plan costs $79/month.

You: I want to sign up for the Pro plan
🤖 That sounds great! I can help you get started with the Pro plan.
🤖 First, may I know your name?

You: Thanya
🤖 Nice to meet you, Thanya! What is your email address?

You: thanya@example.com
🤖 Got it. Finally, which platform do you create content on?

You: YouTube
✅ LEAD CAPTURED: Name=Thanya, Email=thanya@example.com, Platform=YouTube
🤖 Perfect! I've sent your details to our team. An agent will contact you shortly!
```

---

## WhatsApp Deployment (Webhook Integration)

### Architecture
```
User (WhatsApp) 
    ↓
Meta WhatsApp Cloud API / Twilio
    ↓
Webhook Server (Flask/FastAPI)
    ↓
LangGraph Agent
    ↓
Response back to WhatsApp
```

### Implementation Steps

#### 1. Setup Webhook Server
```python
from flask import Flask, request, jsonify
from agent.graph import build_graph

app = Flask(__name__)
agent = build_graph()

# In-memory state storage (use Redis/DB in production)
user_states = {}

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    
    # Extract message and sender
    phone_number = data['from']  # Unique user ID
    message = data['message']['text']
    
    # Retrieve or initialize user state
    if phone_number not in user_states:
        user_states[phone_number] = {
            "messages": [],
            "intent": "",
            "name": None,
            "email": None,
            "platform": None,
            "lead_step": None
        }
    
    state = user_states[phone_number]
    state["messages"].append(message)
    
    # Run agent
    updated_state = agent.invoke(state)
    user_states[phone_number] = updated_state
    
    # Extract response (you'd capture print statements or modify nodes to return responses)
    response_text = "Response from agent"  # Modify nodes to return text
    
    # Send response back to WhatsApp API
    send_whatsapp_message(phone_number, response_text)
    
    return jsonify({"status": "success"})

def send_whatsapp_message(phone_number, text):
    # Call WhatsApp Cloud API or Twilio API
    pass
```

#### 2. Register Webhook
- **Meta WhatsApp Cloud API**: Register your server URL in Meta Business Suite
- **Twilio**: Configure webhook URL in Twilio console

#### 3. Handle Verification (Meta)
```python
@app.route('/webhook', methods=['GET'])
def verify():
    # Meta sends a verification challenge
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')
    
    if mode == 'subscribe' and token == 'YOUR_VERIFY_TOKEN':
        return challenge
    return 'Forbidden', 403
```

#### 4. Production Considerations
- **State Persistence**: Use Redis or PostgreSQL instead of in-memory dict
- **Thread Safety**: Use proper locks or async patterns
- **Rate Limiting**: Implement rate limits to prevent abuse
- **Error Handling**: Graceful fallbacks for API failures
- **Logging**: Track all conversations for debugging

---

## Project Structure
```
assignment/
├── agent/
│   ├── graph.py         # LangGraph workflow
│   ├── state.py         # State definition
│   ├── intent.py        # Intent detection (LLM)
│   ├── rag.py           # RAG pipeline (embeddings + ChromaDB)
│   └── lead_tool.py     # Mock lead capture function
├── data/
│   └── knowledge_base.md  # AutoStream pricing & policies
├── main.py              # CLI interface
├── requirements.txt     # Dependencies
├── .env                 # API keys (not committed)
└── README.md            # This file
```

---

## Evaluation Criteria Met

| Criteria | Status | Implementation |
|----------|--------|----------------|
| Intent Detection | ✅ | LLM-based classification (Gemini 2.5 Flash) |
| RAG Knowledge Retrieval | ✅ | Vector embeddings + ChromaDB |
| Tool Execution | ✅ | `mock_lead_capture()` called after collecting all fields |
| State Management | ✅ | LangGraph state persists across 5-6 turns |
| Clean Code | ✅ | Modular structure, type hints, comments |
| Deployability | ✅ | Non-blocking design ready for webhooks |

---

## Dependencies
```
langchain
langchain-community
langchain-google-genai
langgraph
chromadb
langchain-chroma
python-dotenv
```

---

## Future Enhancements
- Add conversation memory (summarization for long chats)
- Implement actual CRM integration (Salesforce, HubSpot)
- Add support for multiple languages
- Deploy to cloud (AWS Lambda, Google Cloud Run)
- Add analytics dashboard

---

## License
MIT

---
