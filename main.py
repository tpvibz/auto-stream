from agent.graph import build_graph
import sys

# Windows Unicode fix for emojis
sys.stdout.reconfigure(encoding='utf-8')

app = build_graph()

# Initialize state
state = {
    "messages": [],
    "intent": "",
    "name": None,
    "email": None,
    "platform": None,
    "lead_step": None
}

print("🚀 AutoStream AI Agent (type 'exit' to quit)\n")

while True:
    try:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        # Append user message to state
        state["messages"].append(user_input)
        
        # Run graph
        # We capture the returned state to persist changes (like lead_step)
        state = app.invoke(state)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        break
