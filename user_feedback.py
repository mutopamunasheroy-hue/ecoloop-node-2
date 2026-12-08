
import streamlit as st


# =====================================================
# ECOLOOP — CENTRAL USER FEEDBACK SYSTEM
# =====================================================

SESSION_KEY = "ecoloop_user_feedback"


def set_feedback(message, feedback_type="success"):
    """
    Store feedback so it survives st.rerun().
    Types: success, error, warning, info.
    """
    st.session_state[SESSION_KEY] = {
        "message": str(message),
        "type": feedback_type
    }


def show_feedback():
    """
    Display pending feedback once, then clear it.
    Call this near the top of a page.
    """
    feedback = st.session_state.get(SESSION_KEY)

    if not feedback:
        return

    message = feedback.get("message", "")
    feedback_type = feedback.get("type", "info")

    if message:
        if feedback_type == "success":
            st.success(message)
        elif feedback_type == "error":
            st.error(message)
        elif feedback_type == "warning":
            st.warning(message)
        else:
            st.info(message)

    st.session_state.pop(SESSION_KEY, None)


def success(message):
    set_feedback(message, "success")


def error(message):
    set_feedback(message, "error")


def warning(message):
    set_feedback(message, "warning")


def info(message):
    set_feedback(message, "info")


def submission(message="Your submission was received successfully and is awaiting review."):
    success(message)


def approval(message="Your submission has been approved and published successfully."):
    success(message)


def rejection(message="Your submission was returned for changes."):
    warning(message)


def saved(message="Your changes have been saved successfully."):
    success(message)
