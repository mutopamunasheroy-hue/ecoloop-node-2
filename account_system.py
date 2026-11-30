
# ============================================================
# ECOLOOP NODE - ACCOUNT SYSTEM
# File: account_system.py
# Version: 1.0
#
# Handles:
# - Individual, Business and Organisation registration
# - Existing Supabase authentication
# - Login and logout
# - Session restoration during Streamlit sessions
# - Existing profiles and member_profiles integration
# - Username preservation
# - Country and location preferences
# - Time zone preferences
# - Local date and time formatting
#
# Does not:
# - Create a second username system
# - Change administrative roles
# - Replace existing profile-picture functionality
# - Delete user accounts
# ============================================================

import streamlit as st
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, available_timezones


# ============================================================
# CONFIGURATION
# ============================================================

ACCOUNT_TYPES = [
    "Individual",
    "Business",
    "Organisation"
]

DEFAULT_TIMEZONE = "Africa/Harare"

TIMEZONES = sorted(available_timezones())


# ============================================================
# SESSION INITIALISATION
# ============================================================

def initialise_account_session():

    defaults = {
        "logged_in": False,
        "user": None,
        "user_id": None,
        "profile": None,
        "access_token": None,
        "refresh_token": None,
        "account_type": None,
        "account_error": None,
        "account_message": None,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


# ============================================================
# PROFILE RETRIEVAL
# ============================================================

def get_main_profile(supabase, user_id):

    try:

        response = (
            supabase
            .table("profiles")
            .select("*")
            .eq("id", user_id)
            .maybe_single()
            .execute()
        )

        return response.data or {}

    except Exception:
        return {}


def get_member_profile(supabase, user_id):

    try:

        response = (
            supabase
            .table("member_profiles")
            .select("*")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        return response.data or {}

    except Exception:
        return {}


# ============================================================
# SESSION MANAGEMENT
# ============================================================

def establish_session(auth_response):

    user = getattr(auth_response, "user", None)
    session = getattr(auth_response, "session", None)

    if not user:
        return False

    st.session_state["user"] = user
    st.session_state["user_id"] = str(user.id)
    st.session_state["logged_in"] = True

    if session:

        st.session_state["access_token"] = session.access_token
        st.session_state["refresh_token"] = session.refresh_token

    return True


def restore_account_session(supabase):

    initialise_account_session()

    access_token = st.session_state.get("access_token")
    refresh_token = st.session_state.get("refresh_token")

    if not access_token or not refresh_token:
        return False

    try:

        response = supabase.auth.set_session(
            access_token,
            refresh_token
        )

        user = getattr(response, "user", None)

        if not user:
            return False

        st.session_state["user"] = user
        st.session_state["user_id"] = str(user.id)
        st.session_state["logged_in"] = True

        return True

    except Exception:

        clear_account_session(supabase)
        return False


def clear_account_session(supabase=None):

    if supabase:

        try:
            supabase.auth.sign_out()

        except Exception:
            pass

    keys = {
        "logged_in": False,
        "user": None,
        "user_id": None,
        "profile": None,
        "access_token": None,
        "refresh_token": None,
        "account_type": None,
    }

    for key, value in keys.items():
        st.session_state[key] = value


# ============================================================
# ACCOUNT REGISTRATION
# ============================================================

def register_account(
    supabase,
    account_type,
    display_name,
    username,
    email,
    password,
    country,
    location,
    timezone_name
):

    if account_type not in ACCOUNT_TYPES:

        return False, "Please select a valid account type."

    if not all([
        display_name,
        username,
        email,
        password,
        country,
        location,
        timezone_name
    ]):

        return False, "Please complete all required fields."

    display_name = display_name.strip()
    username = username.strip().lstrip("@")
    email = email.strip().lower()

    if len(username) < 3:

        return False, "Username must contain at least 3 characters."

    if " " in username:

        return False, "Usernames cannot contain spaces."

    if len(password) < 8:

        return False, "Password must contain at least 8 characters."

    try:
        ZoneInfo(timezone_name)

    except Exception:
        return False, "Please select a valid time zone."

    metadata = {
        "full_name": display_name,
        "name": display_name,
        "display_name": display_name,
        "username": username,
        "account_type": account_type.lower(),
        "country": country.strip(),
        "location": location.strip(),
        "timezone": timezone_name
    }

    try:

        response = supabase.auth.sign_up({

            "email": email,

            "password": password,

            "options": {
                "data": metadata
            }

        })

        user = getattr(response, "user", None)

        if not user:

            return False, "Registration could not be completed."

        session = getattr(response, "session", None)

        if session:
            establish_session(response)

        return True, (
            "Your EcoLoop Node account has been created. "
            "Please check your email if email verification is required."
        )

    except Exception as error:

        return False, f"Registration failed: {str(error)}"


# ============================================================
# LOGIN
# ============================================================

def login_account(supabase, email, password):

    if not email or not password:

        return False, "Enter your email and password."

    try:

        response = supabase.auth.sign_in_with_password({

            "email": email.strip().lower(),

            "password": password

        })

        if not establish_session(response):

            return False, "Authentication was unsuccessful."

        user_id = st.session_state["user_id"]

        profile = get_main_profile(supabase, user_id)

        member_profile = get_member_profile(
            supabase,
            user_id
        )

        st.session_state["profile"] = profile

        metadata = getattr(
            response.user,
            "user_metadata",
            None
        ) or {}

        st.session_state["account_type"] = (
            profile.get("account_type")
            or metadata.get("account_type")
        )

        st.session_state["member_profile"] = member_profile

        return True, "Welcome back to EcoLoop Node."

    except Exception as error:

        return False, f"Login failed: {str(error)}"


# ============================================================
# LOCATION AND TIME ZONE PREFERENCES
# ============================================================

def save_location_preferences(
    supabase,
    user_id,
    country,
    location,
    timezone_name
):

    if not user_id:
        return False, "User account not found."

    if not country.strip() or not location.strip():

        return False, "Please enter your country and location."

    try:

        ZoneInfo(timezone_name)

        response = (
            supabase
            .table("member_profiles")
            .upsert(
                {
                    "user_id": user_id,
                    "country": country.strip(),
                    "location": location.strip(),
                    "timezone": timezone_name
                },
                on_conflict="user_id"
            )
            .execute()
        )

        return True, "Location and time zone preferences saved."

    except Exception as error:

        return False, f"Unable to save preferences: {str(error)}"


def get_location_preferences(supabase, user_id):

    profile = get_member_profile(supabase, user_id)

    return {
        "country": profile.get("country") or "",
        "location": profile.get("location") or "",
        "timezone": profile.get("timezone") or DEFAULT_TIMEZONE
    }


# ============================================================
# LOCAL TIME FUNCTIONS
# ============================================================

def get_local_datetime(timezone_name):

    try:

        selected_timezone = ZoneInfo(timezone_name)

        return datetime.now(
            timezone.utc
        ).astimezone(selected_timezone)

    except Exception:

        return datetime.now(
            timezone.utc
        ).astimezone(ZoneInfo(DEFAULT_TIMEZONE))


def format_local_time(timezone_name, use_24_hour=True):

    local_time = get_local_datetime(timezone_name)

    if use_24_hour:

        return local_time.strftime("%H:%M")

    return local_time.strftime("%I:%M %p").lstrip("0")


def format_local_datetime(timezone_name):

    local_time = get_local_datetime(timezone_name)

    return local_time.strftime("%d %B %Y, %H:%M")


# ============================================================
# ACCOUNT TYPE DISPLAY
# ============================================================

def get_account_type(user, profile=None):

    metadata = getattr(
        user,
        "user_metadata",
        None
    ) or {}

    if profile is None:
        profile = {}

    return (
        profile.get("account_type")
        or metadata.get("account_type")
        or "individual"
    )


# ============================================================
# REGISTRATION INTERFACE
# ============================================================

def render_registration(supabase):

    st.subheader("Create an EcoLoop Node account")

    account_type = st.selectbox(
        "Choose account type",
        ACCOUNT_TYPES,
        key="new_account_type"
    )

    if account_type == "Individual":

        first_name = st.text_input(
            "First name",
            key="individual_first_name"
        )

        surname = st.text_input(
            "Surname",
            key="individual_surname"
        )

        display_name = (
            f"{first_name.strip()} {surname.strip()}"
        ).strip()

    elif account_type == "Business":

        display_name = st.text_input(
            "Business name",
            key="business_name"
        )

    else:

        display_name = st.text_input(
            "Organisation name",
            key="organisation_name"
        )

    username = st.text_input(
        "Username",
        key="registration_username",
        help="Your username identifies you in EcoLoop Connect."
    )

    email = st.text_input(
        "Email address",
        key="registration_email"
    )

    password = st.text_input(
        "Create password",
        type="password",
        key="registration_password"
    )

    confirm_password = st.text_input(
        "Confirm password",
        type="password",
        key="registration_confirm_password"
    )

    st.divider()

    st.markdown("#### Location preferences")

    country = st.text_input(
        "Country",
        key="registration_country"
    )

    location = st.text_input(
        "City or current location",
        key="registration_location"
    )

    timezone_name = st.selectbox(
        "Time zone",
        TIMEZONES,
        index=(
            TIMEZONES.index(DEFAULT_TIMEZONE)
            if DEFAULT_TIMEZONE in TIMEZONES
            else 0
        ),
        key="registration_timezone"
    )

    if st.button(
        "Create account",
        use_container_width=True
    ):

        if password != confirm_password:

            st.error("Your passwords do not match.")
            return

        success, message = register_account(
            supabase,
            account_type,
            display_name,
            username,
            email,
            password,
            country,
            location,
            timezone_name
        )

        if success:

            st.success(message)

        else:

            st.error(message)


# ============================================================
# LOGIN INTERFACE
# ============================================================

def render_login(supabase, on_login=None):

    st.subheader("Sign in to EcoLoop Node")

    email = st.text_input(
        "Email address",
        key="account_login_email"
    )

    password = st.text_input(
        "Password",
        type="password",
        key="account_login_password"
    )

    if st.button(
        "Sign in",
        use_container_width=True
    ):

        success, message = login_account(
            supabase,
            email,
            password
        )

        if success:

            st.success(message)

            if on_login:
                on_login()

            st.rerun()

        else:

            st.error(message)


# ============================================================
# LOCATION SETTINGS INTERFACE
# ============================================================

def render_location_settings(supabase, user_id):

    st.subheader("Location and time zone")

    preferences = get_location_preferences(
        supabase,
        user_id
    )

    country = st.text_input(
        "Country",
        value=preferences["country"],
        key="account_settings_country"
    )

    location = st.text_input(
        "Current location",
        value=preferences["location"],
        key="account_settings_location"
    )

    current_timezone = preferences["timezone"]

    if current_timezone not in TIMEZONES:
        current_timezone = DEFAULT_TIMEZONE

    timezone_name = st.selectbox(
        "Your time zone",
        TIMEZONES,
        index=TIMEZONES.index(current_timezone),
        key="account_settings_timezone"
    )

    st.caption(
        "Your local time: "
        + format_local_time(timezone_name)
    )

    if st.button(
        "Save preferences",
        use_container_width=True
    ):

        success, message = save_location_preferences(
            supabase,
            user_id,
            country,
            location,
            timezone_name
        )

        if success:
            st.success(message)
        else:
            st.error(message)


# ============================================================
# MAIN ACCOUNT SYSTEM ENTRY POINT
# ============================================================

def render_account_system(
    supabase,
    user_id=None,
    on_login=None
):

    initialise_account_session()

    if not supabase:

        st.error("Supabase connection is unavailable.")
        return

    if user_id is None:
        user_id = st.session_state.get("user_id")

    if user_id:

        st.markdown("### Account settings")

        render_location_settings(
            supabase,
            user_id
        )

    else:

        login_tab, register_tab = st.tabs([
            "Sign in",
            "Create account"
        ])

        with login_tab:

            render_login(
                supabase,
                on_login
            )

        with register_tab:

            render_registration(supabase)
