from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.intent import detect_intent, extract_info_from_history
from agent.rag import create_rag_chain
from agent.lead_tool import mock_lead_capture

rag_chain = create_rag_chain()

# ---- Nodes ----

def intent_node(state: AgentState):
    message = state["messages"][-1]
    state["intent"] = detect_intent(message)
    return state

def greeting_node(state: AgentState):
    resp = "Hi! How can I help you with AutoStream today?"
    print(f"🤖 {resp}")
    state["latest_response"] = resp
    return state

def rag_node(state: AgentState):
    question = state["messages"][-1]
    answer = rag_chain(question)
    print(f"🤖 {answer}")
    state["latest_response"] = answer
    return state

def lead_node(state: AgentState):
    """
    State machine for lead collection.
    Uses conversation memory to pre-fill known information.
    Returns to main loop (END) after each question to wait for user input.
    """
    step = state.get("lead_step")
    last_message = state["messages"][-1]

    # Helper to set response
    def set_response(text):
        print(f"🤖 {text}")
        state["latest_response"] = text

    # Initialize if starting fresh
    if not step:
        # Extract any info already mentioned in conversation
        extracted = extract_info_from_history(state["messages"][:-1])
        
        # Pre-fill state with extracted info
        if not state.get("name") and extracted["name"]:
            state["name"] = extracted["name"]
            # We don't necessarily print here, just note it. but let's acknowledge
            # Actually better to just proceed to question.
        
        if not state.get("email") and extracted["email"]:
            state["email"] = extracted["email"]
        
        if not state.get("platform") and extracted["platform"]:
            state["platform"] = extracted["platform"]
        
        # Determine first question to ask
        if not state.get("name"):
            state["lead_step"] = "ask_name"
            set_response("That sounds great! I can help you with the Pro plan. First, may I know your name?")
            return state
        elif not state.get("email"):
            state["lead_step"] = "ask_email"
            set_response(f"Great to hear from you, {state['name']}! What is your email address?")
            return state
        elif not state.get("platform"):
            state["lead_step"] = "ask_platform"
            set_response(f"Great to hear from you, {state['name']}! Which platform do you create content on?")
            return state
        else:
            state["lead_step"] = "done"
            mock_lead_capture(state["name"], state["email"], state["platform"])
            set_response("Perfect! I've sent your details to our team. An agent will contact you shortly!")
            return state

    # Process inputs based on current step
    if step == "ask_name":
        state["name"] = last_message
        
        if not state.get("email"):
            state["lead_step"] = "ask_email"
            set_response(f"Nice to meet you, {state['name']}! What is your email address?")
        elif not state.get("platform"):
            state["lead_step"] = "ask_platform"
            set_response(f"Nice to meet you, {state['name']}! Which platform do you create content on?")
        else:
            state["lead_step"] = "done"
            mock_lead_capture(state["name"], state["email"], state["platform"])
            set_response("Perfect! I've sent your details to our team. An agent will contact you shortly!")
        return state

    if step == "ask_email":
        state["email"] = last_message
        
        if not state.get("platform"):
            state["lead_step"] = "ask_platform"
            set_response("Got it. Finally, which platform do you create content on (e.g., YouTube, Instagram)?")
        else:
            state["lead_step"] = "done"
            mock_lead_capture(state["name"], state["email"], state["platform"])
            set_response("Perfect! I've sent your details to our team. An agent will contact you shortly!")
        return state

    if step == "ask_platform":
        state["platform"] = last_message
        state["lead_step"] = "done"
        
        mock_lead_capture(state["name"], state["email"], state["platform"])
        set_response("Perfect! I've sent your details to our team. An agent will contact you shortly!")
        return state

    return state

# ---- Router ----

def router(state: AgentState):
    step = state.get("lead_step")
    
    # 1. If we are in the middle of a lead collection flow, continue it
    if step and step != "done":
        # If we just finished a step (e.g. asked a question), we stop and wait for input.
        # But this router runs AFTER the node.
        # Wait, the node returns state.
        # We need to distinguish between "just asked a question" (go to END) and "processing input" (go to LEAD).
        # Actually, in this graph design, the lead_node does both processing AND asking next question.
        # So after lead_node runs, we always want to go to END to wait for user input.
        pass
    
    # The current graph logic:
    # Node runs -> updates state -> returns state.
    # Router decides NEXT node.
    # If lead_node just asked a question, we want to STOP.
    # So lead -> END.
    
    # But wait, look at the build_graph below.
    # graph.add_edge("lead", END)
    # This means lead node ALWAYS goes to END.
    # So the router is only used after INTENT node.
    
    intent = state.get("intent")

    # If mid-lead-flow (and not done), we must go to lead node.
    # But intent node runs first?
    # Yes, entry point is "intent".
    
    # Conflict: If I'm answering "YouTube", intent might be "rag" (unknown intent).
    # So if lead_step is set, we should IGNORE intent and go to lead.
    
    if step and step != "done":
        return "lead"

    if step == "done":
        # If we just finished, we might want to reset for next interaction, 
        # OR just treat it as a fresh start.
        # Let's check intent.
        pass

    if intent == "greeting":
        return "greeting"
    elif intent == "high_intent":
        return "lead"
    elif intent == "pricing":
        return "rag"
    else:
        return "rag"

# ---- Graph ----

def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("intent", intent_node)
    graph.add_node("greeting", greeting_node)
    graph.add_node("rag", rag_node)
    graph.add_node("lead", lead_node)

    graph.set_entry_point("intent")

    graph.add_conditional_edges("intent", router, {
        "greeting": "greeting",
        "rag": "rag",
        "lead": "lead",
        END: END
    })

    graph.add_edge("greeting", END)
    graph.add_edge("rag", END)
    graph.add_edge("lead", END)

    return graph.compile()
