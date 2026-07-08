from __future__ import annotations

import os
from urllib.parse import urlencode
from uuid import uuid4

import requests
import streamlit as st


BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")


def _post(path: str, payload: dict) -> requests.Response:
    return requests.post(f"{BACKEND_BASE_URL}{path}", json=payload, timeout=20)


def _response_payload(response: requests.Response) -> dict | str:
    try:
        return response.json()
    except ValueError:
        text = response.text.strip()
        return text or "<empty response body>"


def _bootstrap_state() -> None:
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"session-{uuid4().hex[:8]}"
    if "current_spec" not in st.session_state:
        st.session_state.current_spec = None
    if "revision_id" not in st.session_state:
        st.session_state.revision_id = None
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "browser_call_result" not in st.session_state:
        st.session_state.browser_call_result = None
    if "suggested_prompts" not in st.session_state:
        st.session_state.suggested_prompts = []


def _send_chat(user_message: str) -> None:
    payload = {
        "session_id": st.session_state.session_id,
        "user_message": user_message,
        "base_revision_id": st.session_state.revision_id,
        "current_spec": st.session_state.current_spec,
    }
    response = _post("/api/builder/chat", payload)
    response_payload = _response_payload(response)
    if response.status_code != 200:
        if isinstance(response_payload, dict):
            st.error(response_payload.get("detail") or response_payload.get("message") or "Chat update failed.")
        else:
            st.error(f"Chat update failed: {response_payload}")
        return

    if not isinstance(response_payload, dict):
        st.error(f"Chat update failed: unexpected non-JSON response: {response_payload}")
        return

    st.session_state.current_spec = response_payload["updated_spec"]
    st.session_state.revision_id = response_payload["revision_id"]
    st.session_state.chat_history.append({"role": "user", "content": user_message})
    st.session_state.chat_history.append({"role": "assistant", "content": response_payload["chat_reply"]})
    st.session_state.browser_call_result = None
    st.session_state.suggested_prompts = response_payload.get("suggested_prompts", [])


def _render_browser_call_component() -> None:
    result = st.session_state.browser_call_result
    if not isinstance(result, dict) or result.get("status") != "ready":
        return

    token = result.get("token", "")
    browser_call_session_id = result.get("browser_call_session_id", "-")
    assistant_id = result.get("assistant_id") or (st.session_state.current_spec or {}).get("agent_id") or ""

    query = urlencode({"token": token, "assistant_id": assistant_id, "session": browser_call_session_id})
    web_call_url = f"{BACKEND_BASE_URL}/web-call?{query}"

    st.markdown(
        f'<a href="{web_call_url}" target="_blank" rel="noopener noreferrer">'
        f"🎙️ Open Web Call in a new tab</a>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Opens in a new browser tab so the Vapi widget can request microphone access "
        "(embedding it in Streamlit's iframe blocks microphone permission)."
    )


def _start_browser_call() -> None:
    if not st.session_state.current_spec:
        st.error("Create a spec via chat first.")
        return

    payload = {
        "agent_id": st.session_state.current_spec["agent_id"],
        "revision_id": st.session_state.revision_id,
        "spec": st.session_state.current_spec,
    }
    response = _post("/api/voice/generate-web-token", payload)
    response_payload = _response_payload(response)
    if response.status_code != 200:
        if isinstance(response_payload, dict):
            st.error(response_payload.get("detail") or response_payload.get("message") or "Browser call start failed.")
        else:
            st.error(f"Browser call start failed: {response_payload}")
        st.session_state.browser_call_result = None
        return

    if not isinstance(response_payload, dict):
        st.error(f"Browser call start failed: unexpected non-JSON response: {response_payload}")
        st.session_state.browser_call_result = None
        return

    st.session_state.browser_call_result = response_payload
    st.success("Browser call session ready.")


def _render_builder_intro() -> None:
    with st.expander("ℹ️ What can I build for you?", expanded=not st.session_state.chat_history):
        st.markdown(
            "**Voice Agent Builder** helps you design a phone/voice assistant by chatting about it here. "
            "Describe what you want and I will update the agent's configuration (shown live on the right).\n\n"
            "Your voice agent can:\n"
            "- Introduce itself with a **name, company, and tone** (professional, friendly, energetic, empathetic)\n"
            "- Ask a sequence of **qualification questions** and check answers against criteria you set\n"
            "- Automatically **book a meeting** (Calendly / HubSpot / custom link) once a lead qualifies\n\n"
            "Try messages like:\n"
            "- \"Set the company to Acme Corp and make the tone friendly\"\n"
            "- \"Add a qualification question: What's your budget? Criteria: over $1000/month\"\n"
            "- \"When qualified, book a meeting using https://calendly.com/acme\""
        )
        example_cols = st.columns(3)
        static_examples = [
            "Set the company to Acme Corp and make the tone friendly.",
            "Add a qualification question: What's your budget? Criteria: over $1000/month.",
            "When a lead qualifies, book a meeting using https://calendly.com/acme.",
        ]
        examples = st.session_state.suggested_prompts or static_examples
        for col, example in zip(example_cols, examples):
            with col:
                if st.button(example, key=f"example-{hash(example)}"):
                    _send_chat(example)
                    st.rerun()


def main() -> None:
    st.set_page_config(page_title="Voice Agent Builder", layout="wide")
    st.title("Voice Agent Builder")
    _bootstrap_state()

    left, right = st.columns(2)

    with left:
        st.subheader("Builder Chat")
        _render_builder_intro()
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.write(message["content"])

        user_message = st.chat_input(
            "Tell me about your voice agent (company, tone, questions to ask, booking link)..."
        )
        if user_message:
            _send_chat(user_message)
            st.rerun()

    with right:
        st.subheader("Agent Spec Preview")
        st.caption(f"Session: {st.session_state.session_id}")
        st.caption(f"Revision: {st.session_state.revision_id or '-'}")
        st.json(st.session_state.current_spec or {})

        st.subheader("Browser Call")
        if st.button("Start Web Call"):
            _start_browser_call()

        if isinstance(st.session_state.browser_call_result, dict):
            st.caption(f"Status: {st.session_state.browser_call_result.get('status', '-')}")
            st.caption(f"Provider: {st.session_state.browser_call_result.get('provider', '-')}")
            st.caption(f"Call session: {st.session_state.browser_call_result.get('browser_call_session_id', '-')}")
            if st.session_state.browser_call_result.get("message"):
                st.info(st.session_state.browser_call_result["message"])
        _render_browser_call_component()


if __name__ == "__main__":
    main()
