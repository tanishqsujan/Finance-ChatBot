# app.py
import streamlit as st
from openai import OpenAI
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set page config
st.set_page_config(
    page_title="FinWise Agent",
    page_icon="💼",
    layout="centered"
)

# === Initialize OpenAI Client ===
@st.cache_resource
def get_client():
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        st.error("❌ DASHSCOPE_API_KEY not set. Please set it in .env or environment.")
        st.stop()
    return OpenAI(
        api_key=api_key,
        base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    )

client = get_client()

# === Streamlit UI ===
st.title("💼 FinWise Agent")
st.subheader("Your AI Financial Advisor")

# Sidebar
with st.sidebar:
    st.header("🔐 Settings")
    st.info("Make sure `DASHSCOPE_API_KEY` is set in `.env` or environment.")
    st.markdown("---")
    st.caption("Alibaba AI Hackathon Project")

# === Initialize Session State ===
if "client_name" not in st.session_state:
    st.session_state.client_name = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "coach_mode" not in st.session_state:
    st.session_state.coach_mode = True  # Always on
if "user_goals" not in st.session_state:
    st.session_state.user_goals = []

# Get user name
if st.session_state.client_name is None:
    name_input = st.text_input("📝 Enter your name:")
    if st.button("Start"):
        if name_input.strip():
            st.session_state.client_name = name_input.strip()
            st.session_state.messages = [
                {
                    "role": "assistant",
                    "content": f"Hi {name_input}! I'm FinWise Agent, How can I help you today?"
                }
            ]
            st.rerun()
        else:
            st.warning("Please enter your name.")

# Main Chat (Coach Mode)
else:
    client_name = st.session_state.client_name

    st.success(f"Hello, **{client_name}**! Ask me anything about your finances")

    # Display chat messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # Chat input
    if prompt := st.chat_input("Ask me anything about your finances..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Display user message
        with st.chat_message("user"):
            st.write(prompt)

        # Build context for AI
        context = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.messages[-10:]])  # Last 10 messages

        # Check for goal-setting keywords
        low_effort_goals = ["save", "invest", "buy", "retire", "debt", "loan", "emergency", "house", "car"]
        if any(word in prompt.lower() for word in low_effort_goals) and len(prompt) > 15:
            st.session_state.user_goals.append(prompt)

        # Coach prompt with memory
        system_prompt = f"""
You are FinWise Agent, a world-class AI financial coach for {client_name}.
You are supportive, professional, and proactive.

Key facts:
- Previous goals: {' | '.join(st.session_state.user_goals) if st.session_state.user_goals else 'None yet'}
- Last session ended with: {st.session_state.messages[-1]['content'] if len(st.session_state.messages) > 1 else 'First session'}

Rules:
1. Always refer to past goals when relevant.
2. If user mentions a new goal, acknowledge and encourage.
3. Use a mix of empathy and logic.
4. Sign off with: — FinWise Agent
"""

        # Get AI response
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            try:
                stream = client.chat.completions.create(
                    model="qwen-max",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    stream=True
                )
                for chunk in stream:
                    content = chunk.choices[0].delta.content
                    if content:
                        full_response += content
                        message_placeholder.markdown(full_response + "▌")
                message_placeholder.markdown(full_response)
            except Exception as e:
                error_msg = f"❌ AI Error: {str(e)}"
                message_placeholder.markdown(error_msg)
                full_response = error_msg

        # Add assistant response
        st.session_state.messages.append({"role": "assistant", "content": full_response})

        # Celebrate progress (demo logic)
        if "saved" in prompt.lower() and "k" in prompt:
            st.balloons()
            st.info("🎉 Great progress! Keep building that wealth!")

    # Logout button
    if st.button("🔚 Start New Session"):
        st.session_state.clear()
        st.rerun()