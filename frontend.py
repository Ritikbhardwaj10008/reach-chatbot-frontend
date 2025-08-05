import streamlit as st
import requests
import uuid

API_BASE = "https://reachchatbot-production.up.railway.app"  # Change if running on a remote server

st.set_page_config(page_title="Reach Technologies Chatbot", layout="wide")
st.title("🤖 Reach Technologies Chatbot")

# ========== SIDEBAR ==========
with st.sidebar:
    st.header("🗂️ Chat Sessions")

    # Create new session
    if st.button("➕ Start New Chat"):
        new_id = str(uuid.uuid4())
        st.session_state.session_id = new_id
        st.session_state.chat_history = [{"role": "ai", "content": "How can I assist you?"}]
        st.session_state.session_title_set = False
        st.session_state.manual_session = True
        st.rerun()

    # Refresh session list
    if st.button("🔄 Refresh Sessions"):
        st.session_state.refresh_sessions = True

    # Load sessions from backend
    try:
        if st.session_state.get("refresh_sessions", True):
            response = requests.get(f"{API_BASE}/sessions")
            session_data = response.json() if response.status_code == 200 else []
            session_data.sort(key=lambda x: x["session_id"], reverse=True)
            st.session_state.all_sessions = session_data
            st.session_state.refresh_sessions = False
        else:
            session_data = st.session_state.get("all_sessions", [])
    except Exception as e:
        st.error(f"⚠️ Failed to load sessions: {e}")
        session_data = []

    # Show sessions
    if session_data:
        session_titles = [s["title"] for s in session_data]
        session_id_map = {s["title"]: s["session_id"] for s in session_data}

        selected_title = st.selectbox("Select Session", session_titles, key="selected_title")
        selected_id = session_id_map[selected_title]

        if st.button("📂 Load Selected Session"):
            st.session_state.session_id = selected_id
            try:
                res = requests.get(f"{API_BASE}/sessions/{selected_id}")
                if res.status_code == 200:
                    history = res.json()
                    st.session_state.chat_history = history
                    st.session_state.session_title_set = True
                    st.session_state.manual_session = True
                else:
                    st.warning("⚠️ Could not load chat history.")
            except Exception as e:
                st.error(f"⚠️ Error loading session: {e}")
            st.rerun()

# ========== MAIN CHAT AREA ==========

# Init session if not set
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.chat_history = [{"role": "ai", "content": "How can I assist you?"}]
    st.session_state.session_title_set = False
    st.session_state.manual_session = False  # Prevent auto-loading old sessions

# Display chat history
for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat input box
user_input = st.chat_input("Ask something...")

if user_input:
    with st.chat_message("user"):
        st.markdown(user_input)

    payload = {
        "query": user_input,
        "session_id": st.session_state.session_id
    }

    try:
        res = requests.post(f"{API_BASE}/chat", json=payload)
        if res.status_code == 200:
            ai_reply = res.json().get("response", "")

            st.session_state.chat_history.append({"role": "user", "content": user_input})
            st.session_state.chat_history.append({"role": "ai", "content": ai_reply})

            with st.chat_message("ai"):
                st.markdown(ai_reply)

            # Set session title on first user input
            if not st.session_state.session_title_set:
                try:
                    title_payload = {"title": user_input[:50]}
                    requests.post(f"{API_BASE}/sessions/{st.session_state.session_id}/title", json=title_payload)
                    st.session_state.session_title_set = True
                    st.session_state.refresh_sessions = True
                except Exception as e:
                    st.warning(f"⚠️ Failed to set session title: {e}")

        else:
            st.error("❌ Backend error. Try again.")
    except Exception as e:
        st.error(f"⚠️ Connection error: {e}")
