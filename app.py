
import streamlit as st
import os
import time
from dotenv import load_dotenv
from openai import OpenAI

from safety import is_safe
from evaluation import evaluate_response
from logger import log_interaction

# =========================================================
# SETUP
# =========================================================

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

st.set_page_config(
    page_title=" Responsible AI Chatbot",
    page_icon="🤖",
    layout="wide"
)

# =========================================================
# STYLE
# =========================================================

st.markdown("""
<style>
.stApp {
    background: #080d1a;
    color: white;
}

h1 {
    color: #a78bfa;
}

.card {
    background: #111827;
    padding: 20px;
    border-radius: 16px;
    border: 1px solid #263148;
    margin-bottom: 15px;
}

.user {
    background: #312e81;
    padding: 15px;
    border-radius: 15px;
}

.ai {
    background: #111827;
    padding: 18px;
    border-radius: 15px;
    border: 1px solid #293449;
}

.small {
    color: #94a3b8;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# SESSION STATE
# =========================================================

defaults = {
    "history": [],
    "total": 0,
    "safe": 0,
    "blocked": 0,
    "feedback_good": 0,
    "feedback_bad": 0,
    "total_time": 0.0
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.title("🤖 Responsible AI Chatbot")

    page = st.radio(
        "Menu",
        ["💬 Chat", "📊 Dashboard", "🛡️ Safety", "ℹ️ About"]
    )

    st.divider()

    model = st.selectbox(
        "AI Model",
        [
            "openai/gpt-4o-mini",
            "openai/gpt-4o"
        ]
    )

    temperature = st.slider(
        "Creativity",
        0.0,
        1.0,
        0.7
    )

    st.divider()

    st.metric(
        "Total Questions",
        st.session_state.total
    )

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):
        st.session_state.history = []
        st.rerun()


# =========================================================
# CHAT PAGE
# =========================================================

if page == "💬 Chat":

    st.title("🤖 Responsible AI Chatbot")
    st.caption(
        "Smart • Safe • Evaluated • Responsible"
    )

    st.success("🟢 AI system online")

    # Suggested questions
    st.subheader("💡 Quick Questions")

    suggestions = [
        "Explain AI simply",
        "Give me Python project ideas",
        "What is machine learning?",
        "How does an API work?"
    ]

    cols = st.columns(4)
    selected = ""

    for i, text in enumerate(suggestions):
        with cols[i]:
            if st.button(text, use_container_width=True):
                selected = text

    question = st.text_area(
        "Ask NexaAI",
        value=selected,
        placeholder="Type your question...",
        height=100
    )

    generate = st.button(
        "✨ Generate Response",
        type="primary",
        use_container_width=True
    )

    # =====================================================
    # GENERATE
    # =====================================================

    if generate and question.strip():

        st.session_state.total += 1

        # Safety check
        if not is_safe(question):

            st.session_state.blocked += 1

            answer = (
                "⚠️ I cannot help with that request. "
                "Please ask a safe and constructive question."
            )

            quality = "Unsafe Prompt"
            elapsed = 0

        else:

            st.session_state.safe += 1

            start = time.time()

            try:

                result = client.chat.completions.create(
                    model=model,
                    messages=[
                        {
                            "role": "system",
                            "content": """
                            You are NexaAI, a helpful, safe and
                            responsible AI assistant.
                            Give accurate, clear and concise answers.
                            """
                        },
                        {
                            "role": "user",
                            "content": question
                        }
                    ],
                    temperature=temperature,
                    max_tokens=500
                )

                answer = result.choices[0].message.content
                quality = evaluate_response(answer)

            except Exception as e:

                answer = f"❌ API Error: {e}"
                quality = "API Error"

            elapsed = time.time() - start
            st.session_state.total_time += elapsed

        log_interaction(
            question,
            answer,
            quality,
            elapsed
        )

        st.session_state.history.append(
            [question, answer, quality, elapsed]
        )

    elif generate:

        st.warning("Please enter a question.")

    # =====================================================
    # CHAT HISTORY
    # =====================================================

    st.subheader("💬 Conversation")

    for i, item in enumerate(
        reversed(st.session_state.history)
    ):

        user, answer, quality, elapsed = item

        st.markdown(
            f"""
            <div class="user">
            🧑 <b>You</b><br><br>
            {user}
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown(
            f"""
            <div class="ai">
            🤖 <b>NexaAI</b><br><br>
            {answer}

            <br><br>

            <span class="small">
            📊 {quality} &nbsp; | &nbsp;
            ⏱️ {elapsed:.2f}s
            </span>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Feedback
        c1, c2, c3 = st.columns(3)

        with c1:
            if st.button(
                "👍 Helpful",
                key=f"good_{i}"
            ):
                st.session_state.feedback_good += 1

        with c2:
            if st.button(
                "👎 Poor",
                key=f"bad_{i}"
            ):
                st.session_state.feedback_bad += 1

        with c3:
            if st.button(
                "🔄 Regenerate",
                key=f"regen_{i}"
            ):
                st.info(
                    "Regenerate the last answer by "
                    "submitting the question again."
                )

    # Download
    if st.session_state.history:

        data = ""

        for user, answer, quality, elapsed in st.session_state.history:

            data += f"""
USER:
{user}

NEXAAI:
{answer}

QUALITY: {quality}
TIME: {elapsed:.2f}s

-------------------------
"""

        st.download_button(
            "📥 Download Conversation",
            data,
            file_name="nexaai_conversation.txt",
            use_container_width=True
        )


# =========================================================
# DASHBOARD
# =========================================================

elif page == "📊 Dashboard":

    st.title("📊 Admin Dashboard")

    total = st.session_state.total
    safe = st.session_state.safe
    blocked = st.session_state.blocked

    avg_time = (
        st.session_state.total_time / total
        if total else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Queries", total)
    c2.metric("Safe Queries", safe)
    c3.metric("Blocked", blocked)
    c4.metric("Avg Response", f"{avg_time:.2f}s")

    st.divider()

    st.subheader("👍 User Feedback")

    f1, f2 = st.columns(2)

    f1.metric(
        "Helpful",
        st.session_state.feedback_good
    )

    f2.metric(
        "Not Helpful",
        st.session_state.feedback_bad
    )

    st.divider()

    if total:

        safety_rate = safe / total * 100

        st.subheader("🛡️ Safety Rate")

        st.progress(
            int(safety_rate)
        )

        st.write(
            f"{safety_rate:.1f}% of questions "
            "passed the safety check."
        )

    else:

        st.info("No analytics available yet.")


# =========================================================
# SAFETY
# =========================================================

elif page == "🛡️ Safety":

    st.title("🛡️ Safety Center")

    st.success("Safety filter: ACTIVE")
    st.success("Response evaluation: ACTIVE")
    st.success("Interaction logging: ACTIVE")

    st.divider()

    st.subheader("AI Safety Pipeline")

    st.code("""
User Question
      ↓
Safety Check
      ↓
Safe?
   ↙       ↘
 YES       NO
  ↓         ↓
AI Model   Block
  ↓
Evaluation
  ↓
Logging
  ↓
Response
""")


# =========================================================
# ABOUT
# =========================================================

else:

    st.title("ℹ️ About NexaAI")

    st.write("""
    NexaAI is a responsible AI chatbot built with Streamlit.

    Main components:

    • OpenRouter AI model
    • Prompt safety filtering
    • Response evaluation
    • Interaction logging
    • User feedback
    • Performance analytics
    • Conversation export
    • Admin dashboard
    """)

    st.divider()

    st.subheader("Technology")

    st.write(
        "Python • Streamlit • OpenAI SDK • OpenRouter"
    )
