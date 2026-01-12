import re
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0
)

def extract_info_from_history(messages: list) -> dict:
    """
    Extract name, email, and platform from conversation history.
    Uses regex patterns for efficiency (no LLM call needed).
    Returns dict with keys: name, email, platform (None if not found)
    """
    if not messages:
        return {"name": None, "email": None, "platform": None}
    
    result = {"name": None, "email": None, "platform": None}
    conversation = " ".join(messages).lower()
    
    # Extract email (simple regex)
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_match = re.search(email_pattern, " ".join(messages))
    if email_match:
        result["email"] = email_match.group(0)
    
    # Extract platform (keyword matching)
    platforms = ["youtube", "instagram", "tiktok", "facebook", "twitter", "twitch", "linkedin"]
    for platform in platforms:
        if platform in conversation:
            result["platform"] = platform.capitalize()
            break
    
    # Extract name (look for patterns like "I'm [Name]", "My name is [Name]", "This is [Name]")
    name_patterns = [
        r"i'?m\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",  # "I'm John" or "I'm John Doe"
        r"my name is\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",  # "My name is John"
        r"this is\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",  # "This is John"
        r"call me\s+([A-Z][a-z]+)",  # "Call me John"
    ]
    
    for msg in messages:
        for pattern in name_patterns:
            match = re.search(pattern, msg)
            if match:
                result["name"] = match.group(1)
                break
        if result["name"]:
            break
    
    return result


def detect_intent(message: str) -> str:
    """Detect user intent using LLM classification."""
    # Rapid keyword check for greetings (save latency)
    msg_lower = message.lower()
    if msg_lower in ["hi", "hello", "hey"]:
        return "greeting"

    # LLM Classification for nuances
    prompt = ChatPromptTemplate.from_template(
        """
        You are an intent classifier for AutoStream (a video editing SaaS).
        Classify the user's message into EXACTLY one of these categories:
        
        1. greeting (Example: "Hi", "Hello")
        2. pricing (Example: "How much?", "What features?", "refund policy", "support")
        3. high_intent (Example: "I want to sign up", "Start trial", "Ready to buy", "I want the Pro plan")
        
        Output ONLY the category name (greeting, pricing, or high_intent).
        
        Message: {message}
        """
    )
    
    try:
        chain = prompt | llm
        response = chain.invoke({"message": message})
        intent = response.content.strip().lower()
        
        # Safety fallback
        valid_intents = ["greeting", "pricing", "high_intent"]
        if intent not in valid_intents:
            return "pricing" # default to RAG check
            
        return intent
    except Exception as e:
        print(f"Intent Error: {e}")
        return "pricing"
