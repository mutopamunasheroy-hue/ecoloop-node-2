
# ============================================================
# ECOLOOP NODE - ACCOUNT SYSTEM
# File: account_system.py
# Version: 2.0
#
# Supports:
# - Individual, Business and Organisation accounts
# - Existing Supabase authentication
# - Login and registration
# - Shared Streamlit session state
# - Existing profiles and member_profiles
# - Existing username preservation
# - Country and location preferences
# - Time zone preferences
# - Local date and time formatting
#
# Preserves:
# - Existing user IDs
# - Existing administrative roles
# - Existing usernames
# - Existing profile pictures
# - Existing bios and member information
#
# Does not:
# - Create another username system
# - Change administrative permissions
# - Delete accounts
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
        "member_profile": None,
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

    if not supabase or not user_id:
        return {}

    try:

        response = (
            supabase
            .table("profiles")
            .select("*")
            .eq("id", str(user_id))
            .maybe_single()
            .execute()
        )

        return response.data or {}

    except Exception:
        return {}


def get_member_profile(supabase, user_id):

    if not supabase or not user_id:
        return {}

    try:

        response = (
            supabase
            .table("member_profiles")
            .select("*")
            .eq("user_id", str(user_id))
            .maybe_single()
            .execute()
        )

        return response.data or {}

    except Exception:
        return {}


def load_account_profiles(supabase, user_id):

    profile = get_main_profile(supabase, user_id)

    member_profile = get_member_profile(
        supabase,
        user_id
    )

    st.session_state["profile"] = profile
    st.session_state["member_profile"] = member_profile

    st.session_state["account_type"] = (
        profile.get("account_type")
        or "individual"
    )

    return profile, member_profile


# ============================================================
# SESSION MANAGEMENT
# ============================================================

def establish_session(auth_response, supabase=None):

    user = getattr(auth_response, "user", None)
    session = getattr(auth_response, "session", None)

    if not user or not session:
        return False

    try:
        if supabase:
            supabase.auth.set_session(
                session.access_token,
                session.refresh_token
            )

        initialise_account_session()

        st.session_state["user"] = user
        st.session_state["user_id"] = str(user.id)
        st.session_state["access_token"] = session.access_token
        st.session_state["refresh_token"] = session.refresh_token
        st.session_state["logged_in"] = True

        if supabase:
            load_account_profiles(supabase, str(user.id))

        return True

    except Exception as error:
        st.session_state["account_error"] = str(error)
        return False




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
        session = getattr(response, "session", None)

        if not user:
            return False

        st.session_state["user"] = user
        st.session_state["user_id"] = str(user.id)
        st.session_state["logged_in"] = True

        if session:

            st.session_state["access_token"] = (
                session.access_token
            )

            st.session_state["refresh_token"] = (
                session.refresh_token
            )

        load_account_profiles(
            supabase,
            str(user.id)
        )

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
        "member_profile": None,
        "access_token": None,
        "refresh_token": None,
        "account_type": None,
        "current_page": "Home",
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
    if not supabase:
        return False, "Supabase connection is unavailable."

    if account_type not in ACCOUNT_TYPES:
        return False, "Please select a valid account type."

    display_name = (display_name or "").strip()
    username = (username or "").strip().lstrip("@")
    email = (email or "").strip().lower()
    country = (country or "").strip()
    location = (location or "").strip()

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

    if len(username) < 3:
        return False, "Username must contain at least 3 characters."

    if " " in username:
        return False, "Usernames cannot contain spaces."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if "@" not in email:
        return False, "Please enter a valid email address."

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
        "country": country,
        "location": location,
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
        session = getattr(response, "session", None)

        if isinstance(response, dict):
            user = response.get("user", user)
            session = response.get("session", session)

        if not user:
            return False, (
                "Supabase did not return a new account. "
                "Please check whether this email is already registered."
            )

        # Email confirmation may be enabled.
        # A missing session does NOT mean registration failed.

        if session:
            session_established = establish_session(
                response,
                supabase
            )

            if not session_established:
                # The account may still have been created successfully.
                # Do not report registration failure merely because
                # automatic login could not be established.
                st.session_state["account_message"] = (
                    "Account created. Please sign in."
                )

        return True, (
            "Your EcoLoop account has been created successfully. "
            "Please check your email if verification is required."
        )

    except Exception as error:
        error_message = str(error).strip()

        if not error_message:
            error_message = "No additional error details were provided."

        # Preserve the real error for troubleshooting.
        st.session_state["account_error"] = (
            f"{type(error).__name__}: {error_message}"
        )

        return False, (
            f"Registration failed: {type(error).__name__}: "
            f"{error_message}"
        )



# ============================================================
# LOGIN
# ============================================================

def login_account(supabase, email, password):

    email = (email or "").strip().lower()

    if not email or not password:

        return False, "Enter your email and password."

    try:

        response = supabase.auth.sign_in_with_password({

            "email": email,

            "password": password

        })

        if not establish_session(response, supabase):

            return False, "Authentication was unsuccessful."

        return True, "Welcome back to EcoLoop Node."

    except Exception:

        return False, (
            "Login failed. Check your email and password "
            "and try again."
        )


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

    country = (country or "").strip()
    location = (location or "").strip()

    if not country or not location:

        return False, "Please enter your country and location."

    try:

        ZoneInfo(timezone_name)

        user_id = str(user_id)

        existing_profile = get_member_profile(
            supabase,
            user_id
        )

        update_data = {
            "country": country,
            "location": location,
            "timezone": timezone_name,
            "updated_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        if existing_profile:

            # Update only these fields.
            # Preserve username, avatar, bio, interests,
            # social links and all other existing information.

            (
                supabase
                .table("member_profiles")
                .update(update_data)
                .eq("user_id", user_id)
                .execute()
            )

        else:

            # Create a member profile only when one does not exist.

            insert_data = {
                "user_id": user_id,
                **update_data
            }

            (
                supabase
                .table("member_profiles")
                .insert(insert_data)
                .execute()
            )

        load_account_profiles(
            supabase,
            user_id
        )

        return True, "Location and time zone preferences saved."

    except Exception:

        return False, (
            "Unable to save preferences. Please try again."
        )


def get_location_preferences(supabase, user_id):

    profile = get_member_profile(
        supabase,
        user_id
    )

    return {
        "country": profile.get("country") or "",
        "location": profile.get("location") or "",
        "timezone": (
            profile.get("timezone")
            or DEFAULT_TIMEZONE
        )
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
        ).astimezone(
            ZoneInfo(DEFAULT_TIMEZONE)
        )


def format_local_time(
    timezone_name,
    use_24_hour=True
):

    local_time = get_local_datetime(timezone_name)

    if use_24_hour:

        return local_time.strftime("%H:%M")

    return local_time.strftime(
        "%I:%M %p"
    ).lstrip("0")


def format_local_datetime(timezone_name):

    local_time = get_local_datetime(timezone_name)

    return local_time.strftime(
        "%d %B %Y, %H:%M"
    )


# ============================================================
# ACCOUNT TYPE
# ============================================================

def get_account_type(user=None, profile=None):

    if profile is None:
        profile = {}

    metadata = getattr(
        user,
        "user_metadata",
        None
    ) or {}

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
        "Current country",
        key="registration_country"
    )

    location = st.text_input(
        "City or current location",
        key="registration_location"
    )

    timezone_index = (
        TIMEZONES.index(DEFAULT_TIMEZONE)
        if DEFAULT_TIMEZONE in TIMEZONES
        else 0
    )

    timezone_name = st.selectbox(
        "Time zone",
        TIMEZONES,
        index=timezone_index,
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

            if st.session_state.get("logged_in"):

                st.rerun()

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
        "Current country",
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
        use_container_width=True,
        key="save_account_location_preferences"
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
# AUTHENTICATED ACCOUNT SETTINGS
# ============================================================

def render_account_settings(supabase, user_id=None):

    initialise_account_session()

    if not supabase:

        st.error("Supabase connection is unavailable.")
        return

    if user_id is None:

        user_id = st.session_state.get("user_id")

    if not user_id:

        st.warning("Please log in to access account settings.")
        return

    profile = get_main_profile(
        supabase,
        user_id
    )

    account_type = profile.get(
        "account_type",
        "individual"
    )

    st.subheader("Account information")

    st.write(
        "**Account type:** "
        + str(account_type).capitalize()
    )

    render_location_settings(
        supabase,
        user_id
    )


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
        render_account_settings(
            supabase,
            user_id
        )
        return

    account_page = st.radio(
        "Account",
        ["Sign in", "Create account"],
        horizontal=True,
        key="account_page_selection"
    )

    if account_page == "Sign in":
        render_login(
            supabase,
            on_login
        )
    else:
        render_registration(supabase)