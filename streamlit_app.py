import streamlit as st
import pandas as pd
import qrcode
import io
import uuid
import html

from datetime import date, datetime
from supabase import create_client
from community_groups import render_community_groups_page
from challenges import render_challenges_page
from collection_stations import render_collection_stations
from points_system import award_points, get_user_points, get_points_transactions
from explore_learn import render_explore_learn
from eco_quizzes import render_eco_quizzes
from action_gallery import render_action_gallery
from account_profiles import render_account_profiles
from profile import render_profile_page, get_member_profile, render_member_profile, render_profile_card
from admin_studio import admin_studio_page as render_admin_studio_module
from account_system import render_account_system
from ecoloop_market import render_ecoloop_market
from ai_assistant import render_ai_assistant
from home_dashboard import render_home_dashboard
from notifications import (
    render_notifications,
    get_unread_notification_count,
    get_pending_action_count,
)


def is_primary_super_admin(user_id, profile):
    primary_admin_id = str(
        st.secrets.get("PRIMARY_SUPER_ADMIN_ID", "")
    ).strip()

    return bool(
        isinstance(profile, dict)
        and profile.get("role") == "super_admin"
        and user_id
        and str(user_id) == primary_admin_id
    )

from ad_center_ui import render_ad_center
from user_feedback import show_feedback
# =====================================================
# ECOLOOP — APP CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="EcoLoop",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

show_feedback()


# =====================================================
# BRAND IDENTITY
# =====================================================

APP_NAME = "EcoLoop"

APP_TAGLINE = (
    "Turning everyday environmental action "
    "into measurable community impact."
)

NGIH_NAME = "Next Gen Impact Hub"

NGIH_MISSION = (
    "To create a generation of youth who lead and "
    "influence across governance, economy, environment, "
    "and technology."
)

APP_VERSION = "2.0"


# =====================================================
# DATABASE CONNECTION
# =====================================================

def get_supabase_client():

    if "_supabase_client" not in st.session_state:

        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        st.session_state["_supabase_client"] = create_client(
            supabase_url,
            supabase_key
        )

    return st.session_state["_supabase_client"]


try:
    supabase = get_supabase_client()
    supabase_error = None

except Exception as error:
    supabase = None
    supabase_error = type(error).__name__


# =====================================================
# INITIAL SESSION STATE
# =====================================================

DEFAULT_SESSION = {
    "logged_in": False,
    "user": None,
    "profile": None,
    "access_token": None,
    "refresh_token": None,
    "current_page": "Home",
}

for key, value in DEFAULT_SESSION.items():

    if key not in st.session_state:
        st.session_state[key] = value

# =====================================================
# AUTHENTICATION AND SESSION MANAGEMENT
# =====================================================

def load_user_profile():

    if not supabase:
        return None

    user_id = st.session_state.get("user_id")

    if not user_id:
        return None

    try:
        response = (
            supabase
            .table("profiles")
            .select("*")
            .eq("id", user_id)
            .maybe_single()
            .execute()
        )

        profile = response.data

        st.session_state["profile"] = profile

        return profile

    except Exception:
        return None


def set_user_session(auth_response):

    session = getattr(auth_response, "session", None)
    user = getattr(auth_response, "user", None)

    if not user:
        return False

    if not session:
        st.session_state["user_id"] = str(user.id)
        st.session_state["user"] = user
        st.session_state["logged_in"] = True

        load_user_profile()
        return True

    st.session_state["user_id"] = str(user.id)
    st.session_state["user"] = user
    st.session_state["access_token"] = session.access_token
    st.session_state["refresh_token"] = session.refresh_token
    st.session_state["logged_in"] = True

    load_user_profile()

    return True


def restore_auth_session():

    if not supabase:
        return False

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

        load_user_profile()

        return True

    except Exception:
        clear_user_session()
        return False


def clear_user_session():

    if supabase:
        try:
            supabase.auth.sign_out()
        except Exception:
            pass

    st.session_state["logged_in"] = False
    st.session_state["user"] = None
    st.session_state["profile"] = None
    st.session_state["user_id"] = None
    st.session_state["access_token"] = None
    st.session_state["refresh_token"] = None
    st.session_state["current_page"] = "Home"


def is_logged_in():

    return (
        st.session_state.get("logged_in", False)
        and st.session_state.get("user_id") is not None
    )



def is_admin():

    profile = st.session_state.get("profile")

    if not profile:
        return False

    role = profile.get("role", "user")

    return role in ["admin", "super_admin"]


def is_super_admin():

    profile = st.session_state.get("profile")

    if not profile:
        return False

    return profile.get("role") == "super_admin"


def require_login():

    if not is_logged_in():
        st.warning("Please log in to access this page.")
        return False

    return True

# =====================================================
# RESTORE AN EXISTING LOGIN
# =====================================================

if (
    supabase
    and not st.session_state.get("logged_in", False)
    and st.session_state.get("access_token")
    and st.session_state.get("refresh_token")
):

    restore_auth_session()

# =====================================================
# ACCOUNT SYSTEM CONNECTION
# =====================================================

if not is_logged_in():

    render_account_system(
        supabase=supabase
    )

    st.stop() 



# -----------------------------------------------------
# NGIH BRAND COLOURS
# -----------------------------------------------------

NGIH_FOREST = "#176B45"
NGIH_LIME = "#A8D94F"
NGIH_TEAL = "#168C83"
NGIH_AMBER = "#E9A23B"
NGIH_PURPLE = "#7654A6"

LOGO_FILE = "IMG-20261028-WA0000.jpg"


# -----------------------------------------------------
# GLOBAL VISUAL STYLING — ECOLOOP
# TROPICAL ENERGY + OCEAN DEPTH
# LIGHT MODE + DARK MODE
# -----------------------------------------------------

st.markdown("""
<style>

@import url(
    'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap'
);

/* =====================================================
   1. BRAND COLOURS AND SHARED DESIGN VARIABLES
===================================================== */

:root {
    --eco-green: #176B45;
    --eco-lime: #A8D94F;
    --eco-teal: #168C83;
    --eco-amber: #E9A23B;
    --eco-purple: #7654A6;
    --eco-forest: #123D2B;
    --eco-ocean: #105E59;

    --eco-radius: 16px;
    --eco-radius-sm: 11px;

    --eco-shadow: 0 5px 20px rgba(18, 61, 43, 0.12);
    --eco-shadow-hover: 0 12px 30px rgba(18, 61, 43, 0.19);

    color-scheme: light;
}

/* =====================================================
   2. LIGHT MODE — TROPICAL BOTANICAL BACKGROUND
===================================================== */

html[data-theme="light"],
[data-theme="light"] {

    --eco-bg: #BFD5AD;
    --eco-bg-secondary: #A9C99B;

    --eco-surface: #FFFFFF;
    --eco-surface-alt: #E7F0E2;

    --eco-text: #172B20;
    --eco-muted: #526A5A;

    --eco-border: #C9DCC8;
    --eco-heading: #176B45;

    --eco-input-bg: #FFFFFF;
    --eco-sidebar-bg: #D8E8D0;

    --eco-button-bg: #E1EEDD;
    --eco-button-text: #176B45;

    --eco-card-shadow: 0 5px 18px rgba(18, 61, 43, 0.10);

    color-scheme: light;
}

/* =====================================================
   3. DARK MODE — DEEP FOREST + OCEAN
===================================================== */

html[data-theme="dark"],
[data-theme="dark"] {

    --eco-bg: #10271F;
    --eco-bg-secondary: #153A35;

    --eco-surface: #192F27;
    --eco-surface-alt: #234238;

    --eco-text: #EDF7EF;
    --eco-muted: #B8CCBE;

    --eco-border: #3C6653;
    --eco-heading: #B8E66B;

    --eco-input-bg: #192F27;
    --eco-sidebar-bg: #142F29;

    --eco-button-bg: #244B3D;
    --eco-button-text: #EAF7E9;

    --eco-card-shadow: 0 5px 22px rgba(0, 0, 0, 0.24);

    color-scheme: dark;
}

/* =====================================================
   4. GLOBAL APPLICATION BACKGROUND
===================================================== */

html,
body,
[class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

html,
body {
    min-height: 100%;
}

.stApp,
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(
            circle at 8% 8%,
            rgba(168, 217, 79, 0.19),
            transparent 30%
        ),
        radial-gradient(
            circle at 92% 18%,
            rgba(22, 140, 131, 0.19),
            transparent 34%
        ),
        linear-gradient(
            135deg,
            var(--eco-bg),
            var(--eco-bg-secondary)
        ) !important;

    background-attachment: fixed !important;
    color: var(--eco-text) !important;
}

[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background: transparent !important;
    color: var(--eco-text) !important;
}

.block-container {
    max-width: 1440px;
    padding: 2rem 2.5rem 3rem;
}

/* =====================================================
   5. TYPOGRAPHY
===================================================== */

h1, h2, h3, h4, h5 {
    font-family: 'DM Sans', sans-serif !important;
    color: var(--eco-heading) !important;
    font-weight: 800 !important;
    letter-spacing: -0.5px;
}

h1 {
    font-size: 2.2rem !important;
}

h2 {
    font-size: 1.65rem !important;
}

h3 {
    font-size: 1.25rem !important;
}

p, label, .stMarkdown {
    color: var(--eco-text);
    line-height: 1.65;
}

[data-testid="stCaptionContainer"] {
    color: var(--eco-muted) !important;
}

/* =====================================================
   6. SIDEBAR
===================================================== */

section[data-testid="stSidebar"] {
    background:
        linear-gradient(
            155deg,
            var(--eco-sidebar-bg),
            var(--eco-bg-secondary)
        ) !important;

    border-right: 1px solid var(--eco-border);
    min-width: 260px;
}

section[data-testid="stSidebar"] > div {
    background: transparent !important;
}

section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    color: var(--eco-text);
}

section[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    min-height: 46px;
    border-radius: 11px;
    border: 1px solid transparent;
    background: transparent;
    color: var(--eco-text);
    font-weight: 600;
    text-align: left;
    transition: all 0.2s ease;
}

section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(168, 217, 79, 0.18);
    border-color: var(--eco-lime);
    color: var(--eco-heading);
    transform: translateX(2px);
}

section[data-testid="stSidebar"] [data-testid="stExpander"] {
    border: 1px solid var(--eco-border);
    border-radius: 12px;
    background: var(--eco-surface);
    margin-bottom: 8px;
}

/* Sidebar controls */

button[data-testid="stSidebarCollapsedControl"],
button[data-testid="stSidebarCollapseButton"] {
    border-radius: 10px !important;
    border: 1px solid var(--eco-lime) !important;
    background: linear-gradient(
        135deg,
        var(--eco-green),
        var(--eco-teal)
    ) !important;

    color: white !important;
    min-width: 42px !important;
    min-height: 42px !important;
}

button[data-testid="stSidebarCollapsedControl"] svg,
button[data-testid="stSidebarCollapseButton"] svg {
    color: white !important;
    stroke: white !important;
}

/* =====================================================
   7. BUTTON SYSTEM
   INCLUDING BACK AND NAVIGATION BUTTONS
===================================================== */

/* Standard buttons */

.stButton > button {
    min-height: 44px;
    padding: 0.55rem 1.1rem;
    border-radius: 11px;
    font-weight: 700;

    border: 1px solid var(--eco-border);
    background: var(--eco-button-bg);
    color: var(--eco-button-text);

    transition:
        background 0.2s ease,
        border-color 0.2s ease,
        color 0.2s ease,
        box-shadow 0.2s ease,
        transform 0.2s ease;
}

/* Primary action buttons */

.stButton > button[kind="primary"] {
    background: linear-gradient(
        120deg,
        var(--eco-green),
        var(--eco-teal)
    ) !important;

    color: #FFFFFF !important;
    border: 1px solid var(--eco-green) !important;
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(
        120deg,
        var(--eco-forest),
        var(--eco-ocean)
    ) !important;

    border-color: var(--eco-lime) !important;
    color: #FFFFFF !important;
    box-shadow: var(--eco-shadow);
    transform: translateY(-2px);
}

/* Standard and back-navigation button hover */

.stButton > button:hover {
    background: linear-gradient(
        120deg,
        var(--eco-green),
        var(--eco-teal)
    ) !important;

    border-color: var(--eco-lime) !important;
    color: #FFFFFF !important;

    box-shadow: var(--eco-shadow);
    transform: translateY(-1px);
}

/* Keyboard accessibility */

.stButton > button:focus-visible {
    outline: 3px solid var(--eco-lime) !important;
    outline-offset: 3px !important;
}

/* =====================================================
   8. INPUTS AND FORMS
===================================================== */

.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
.stDateInput input {
    background: var(--eco-input-bg) !important;
    color: var(--eco-text) !important;
    border-radius: 11px;
    border-color: var(--eco-border) !important;
}

.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"] {
    background: var(--eco-input-bg);
    border-radius: 11px;
}

[data-testid="stForm"] {
    background: var(--eco-surface);
    border: 1px solid var(--eco-border);
    border-radius: var(--eco-radius);
    padding: 20px;
}

/* =====================================================
   9. EXISTING ECOLOOP CARDS
===================================================== */

.eco-card {
    padding: 22px;
    border-radius: var(--eco-radius);
    border: 1px solid var(--eco-border);
    border-left: 4px solid var(--eco-lime);
    background: var(--eco-surface);
    color: var(--eco-text);
    margin-bottom: 16px;
    box-shadow: var(--eco-card-shadow);
    transition: all 0.2s ease;
}

.eco-card:hover {
    box-shadow: var(--eco-shadow-hover);
    transform: translateY(-2px);
}

.eco-card-title {
    font-size: 18px;
    font-weight: 800;
    color: var(--eco-heading);
    margin-bottom: 8px;
}

.eco-card-description {
    font-size: 14px;
    color: var(--eco-muted);
    line-height: 1.7;
}

/* =====================================================
   10. DASHBOARD METRICS
===================================================== */

[data-testid="stMetric"] {
    background: var(--eco-surface);
    padding: 20px;
    border-radius: var(--eco-radius);
    border: 1px solid var(--eco-border);
    border-top: 3px solid var(--eco-green);
    box-shadow: var(--eco-card-shadow);
}

[data-testid="stMetricLabel"] {
    color: var(--eco-muted) !important;
    font-weight: 600;
}

[data-testid="stMetricValue"] {
    color: var(--eco-heading) !important;
    font-weight: 800;
}

/* =====================================================
   11. HOME DASHBOARD COMPONENTS
===================================================== */

.eco-home-hero {
    background: linear-gradient(
        125deg,
        #123D2B,
        #176B45 65%,
        #168C83
    );

    color: #FFFFFF;
    padding: 30px;
    border-radius: 22px;
    margin-bottom: 24px;
    box-shadow: 0 8px 26px rgba(18, 61, 43, 0.22);
}

.eco-home-hero h1,
.eco-home-hero h2,
.eco-home-hero p {
    color: #FFFFFF !important;
}

.eco-home-hero p {
    opacity: 0.92;
}

.eco-section-heading {
    color: var(--eco-heading);
    font-size: 21px;
    font-weight: 800;
    margin: 24px 0 14px;
}

.eco-impact-panel {
    background: var(--eco-surface);
    color: var(--eco-text);
    border: 1px solid var(--eco-border);
    border-radius: 20px;
    padding: 24px;
    box-shadow: var(--eco-card-shadow);
    margin-bottom: 22px;
}

.eco-preview-card {
    height: 100%;
    min-height: 150px;
    padding: 20px;
    border: 1px solid var(--eco-border);
    border-radius: 18px;
    background: var(--eco-surface);
    color: var(--eco-text);
    box-shadow: var(--eco-card-shadow);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.eco-preview-card:hover {
    transform: translateY(-3px);
    box-shadow: var(--eco-shadow-hover);
}

.eco-preview-card h3 {
    font-size: 17px !important;
    margin-bottom: 8px;
}

.eco-preview-card p {
    color: var(--eco-muted);
    font-size: 14px;
}

/* Preview card colour accents */

.eco-accent-green {
    border-top: 4px solid var(--eco-green);
}

.eco-accent-lime {
    border-top: 4px solid var(--eco-lime);
}

.eco-accent-teal {
    border-top: 4px solid var(--eco-teal);
}

.eco-accent-amber {
    border-top: 4px solid var(--eco-amber);
}

.eco-accent-purple {
    border-top: 4px solid var(--eco-purple);
}

/* =====================================================
   12. ADVERTISEMENT PLACEMENTS
===================================================== */

.eco-ad-slot {
    background: var(--eco-surface);
    color: var(--eco-text);
    border: 1px solid var(--eco-border);
    border-radius: 18px;
    padding: 18px;
    margin: 20px 0;
    box-shadow: var(--eco-card-shadow);
    overflow: hidden;
}

.eco-ad-label {
    color: var(--eco-muted);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-bottom: 10px;
}

.eco-ad-slot img,
.eco-ad-slot video {
    width: 100%;
    max-width: 100%;
    border-radius: 12px;
    object-fit: cover;
}

/* =====================================================
   13. ACTIVITY AND TABLES
===================================================== */

.eco-activity {
    background: var(--eco-surface);
    border: 1px solid var(--eco-border);
    border-radius: 16px;
    padding: 18px;
    color: var(--eco-text);
}

[data-testid="stDataFrame"] {
    border-radius: 13px;
    overflow: hidden;
    border: 1px solid var(--eco-border);
    background: var(--eco-surface);
}

/* =====================================================
   14. ALERTS, EXPANDERS AND TABS
===================================================== */

div[data-testid="stAlert"] {
    border-radius: 13px;
    border: 1px solid var(--eco-border);
}

[data-testid="stExpander"] {
    border: 1px solid var(--eco-border);
    border-radius: 13px;
    background: var(--eco-surface);
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 9px 9px 0 0;
    font-weight: 600;
    color: var(--eco-text);
}

/* =====================================================
   15. LINKS AND DIVIDERS
===================================================== */

a {
    color: var(--eco-teal);
    text-decoration: none;
}

a:hover {
    color: var(--eco-green);
    text-decoration: underline;
}

hr {
    border-color: var(--eco-border);
    opacity: 0.8;
}

/* =====================================================
   16. MOBILE AND TABLET RESPONSIVENESS
===================================================== */

@media (max-width: 768px) {

    .block-container {
        padding: 1.2rem 1rem 2rem;
    }

    h1 {
        font-size: 1.75rem !important;
    }

    h2 {
        font-size: 1.4rem !important;
    }

    h3 {
        font-size: 1.15rem !important;
    }

    .eco-card,
    .eco-preview-card {
        padding: 16px;
    }

    .eco-home-hero {
        padding: 21px;
        border-radius: 17px;
    }

    .eco-impact-panel {
        padding: 17px;
    }

    [data-testid="stMetric"] {
        padding: 14px;
    }

    .stButton > button {
        min-height: 46px;
    }

    section[data-testid="stSidebar"] {
        min-width: 0;
    }
}

/* =====================================================
   17. ACCESSIBILITY AND REDUCED MOTION
===================================================== */

@media (prefers-reduced-motion: reduce) {

    *,
    *::before,
    *::after {
        transition-duration: 0.01ms !important;
        animation-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}

</style>
""", unsafe_allow_html=True)


# -----------------------------------------------------
# ECOLOOP — BACKGROUND VISIBILITY REPAIR
# Keep theme variables consistent with the main design
# -----------------------------------------------------

st.markdown("""
<style>

/* Light mode */

:root,
html[data-theme="light"],
[data-theme="light"] {
    --eco-bg: #BFD5AD;
    --eco-bg-secondary: #A9C99B;

    --eco-surface: #FFFFFF;
    --eco-surface-alt: #E7F0E2;

    --eco-text: #172B20;
    --eco-muted: #526A5A;

    --eco-border: #C9DCC8;
    --eco-heading: #176B45;

    --eco-sidebar-bg: #D8E8D0;
    --eco-button-bg: #E1EEDD;
    --eco-button-text: #176B45;
}

/* Dark mode */

html[data-theme="dark"],
[data-theme="dark"] {
    --eco-bg: #10271F;
    --eco-bg-secondary: #153A35;

    --eco-surface: #192F27;
    --eco-surface-alt: #234238;

    --eco-text: #EDF7EF;
    --eco-muted: #B8CCBE;

    --eco-border: #3C6653;
    --eco-heading: #B8E66B;

    --eco-sidebar-bg: #142F29;
    --eco-button-bg: #244B3D;
    --eco-button-text: #EAF7E9;
}

/* Preserve the layered application background */

.stApp,
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(
            circle at 8% 8%,
            rgba(168, 217, 79, 0.19),
            transparent 30%
        ),
        radial-gradient(
            circle at 92% 18%,
            rgba(22, 140, 131, 0.19),
            transparent 34%
        ),
        linear-gradient(
            135deg,
            var(--eco-bg),
            var(--eco-bg-secondary)
        ) !important;

    background-attachment: fixed !important;
    color: var(--eco-text) !important;
}

[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background: transparent !important;
    color: var(--eco-text) !important;
}

/* Sidebar */

section[data-testid="stSidebar"] {
    background:
        linear-gradient(
            155deg,
            var(--eco-sidebar-bg),
            var(--eco-bg-secondary)
        ) !important;
}

section[data-testid="stSidebar"] > div {
    background: transparent !important;
}

/* Preserve the existing card surfaces */

.eco-card,
.eco-preview-card,
.eco-impact-panel,
.eco-ad-slot,
.eco-activity,
[data-testid="stMetric"],
[data-testid="stForm"],
[data-testid="stExpander"] {
    background-color: var(--eco-surface) !important;
    color: var(--eco-text) !important;
    border-color: var(--eco-border) !important;
}

/* Text readability */

p,
label,
[data-testid="stMarkdownContainer"],
[data-testid="stMetricLabel"] {
    color: var(--eco-text);
}

/* Headings */

h1, h2, h3, h4 {
    color: var(--eco-heading) !important;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# REUSABLE PAGE DESIGN COMPONENTS
# =====================================================

def section_heading(title, subtitle=None):

    st.markdown(f"## {title}")

    if subtitle:
        st.caption(subtitle)


def eco_card(title, description, icon="♻️"):

    st.markdown(
        f"""
        <div class="eco-card">
            <div class="eco-card-title">
                {icon} {title}
            </div>
            <div class="eco-card-description">
                {description}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def show_empty_state(message):

    st.info(message)


def get_table_count(table_name):

    if not supabase:
        return 0

    try:
        response = (
            supabase
            .table(table_name)
            .select("id", count="exact")
            .limit(0)
            .execute()
        )

        return response.count or 0

    except Exception:
        return 0


                    

# =====================================================
# ECOLOOP NODE — MOBILE BRAND HEADER
# =====================================================

import os
import base64
from textwrap import dedent

LOGO_FILE = "IMG-20261028-WA0000.jpg"


def show_app_header():

    logo_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        LOGO_FILE
    )

    if os.path.exists(logo_path):

        with open(logo_path, "rb") as logo_file:
            logo_data = base64.b64encode(
                logo_file.read()
            ).decode("utf-8")

        logo_html = (
            f'<img src="data:image/jpeg;base64,{logo_data}" '
            'width="125" '
            'style="height:auto; max-height:none; '
            'object-fit:contain; display:block;">'
        )

    else:
        logo_html = "NGIH"

    header_html = dedent(f"""
    <table width="100%" cellpadding="8" cellspacing="0"
           style="border-collapse:collapse; width:100%;">
        <tr>
            <td width="35%" valign="middle">
                {logo_html}
            </td>

            <td width="65%" valign="middle">

                <h2 style="margin:0; font-size:25px; line-height:1.2; white-space:nowrap;">
                    {APP_NAME}
                </h2>

                <p style="margin:6px 0; font-size:16px; white-space:nowrap;">
                    <strong>Powered by {NGIH_NAME} (NGIH)</strong>
                </p>

                <p style="margin:4px 0; font-size:12px; white-space:nowrap;">
                    {APP_TAGLINE}
                </p>

            </td>
        </tr>
    </table>
    """)

    st.html(header_html)

    st.divider()











# =====================================================
# ECOLOOP — NAVIGATION STRUCTURE
# =====================================================

NAVIGATION = {
    "Home": [
        "Home"
    ],

    "EcoLoop": [
        "EcoLoop Nodes",
        "Record Waste",
        "Collection Management",
        "Environmental Impact"
    ],

    "Community": [
        "Community Groups",
        "Challenges",
        "Action Gallery",
        "Leaderboard",
        "Notifications Centre"
    ],

    "Learn & Grow": [
        "Explore & Learn",
        "Eco Quizzes"
    ],

    "EcoLoop Market": [
        "Browse Market",
        "Create Listing",
        "My Listings",
        "Saved Listings",
        "Wanted Materials"
    ],

    "AI Assistant": [
        "EcoLoop Assistant"
    ],

    "Account": [
        "My Profile",
        "About NGIH"
    ]
}


# =====================================================
# ADMINISTRATION PAGES
# =====================================================

ADMIN_PAGES = [
    "Verify Contributions",
    "System Diagnostics",
    "Admin Studio",
    "Ad Center"
]


# =====================================================
# PAGE SELECTION
# =====================================================

def navigate_to(page):

    market_pages = [
        "Browse Market",
        "Create Listing",
        "My Listings",
        "Saved Listings",
        "Wanted Materials"
    ]

    if page in market_pages:

        st.session_state["current_page"] = "EcoLoop Market"
        st.session_state["market_section"] = page
        st.session_state["main_category"] = "EcoLoop Market"

        return

    st.session_state["current_page"] = page

    for category, pages in NAVIGATION.items():

        if page in pages:
            st.session_state["main_category"] = category
            break  



# =====================================================
# ECOPULSE — SECTION NAVIGATION
# =====================================================

def _open_ecoloop_section(category):

    if category == "Home":
        st.session_state.pop("navigation_parent", None)
        st.session_state.pop("main_category", None)
        st.session_state["current_page"] = "Home"
        st.rerun()
        return

    st.session_state["current_page"] = f"__section__:{category}"
    st.session_state["main_category"] = category
    st.rerun()


# =====================================================
# ECOPULSE — RESPONSIVE NAVIGATION
# =====================================================

def render_navigation():

    current_page = st.session_state.get(
        "current_page",
        "Home"
    )

    # Main navigation appears only on Home.
    if current_page != "Home":
        return

    # -----------------------------------------------
    # RESPONSIVE NAVIGATION STYLES
    # -----------------------------------------------

    st.markdown("""
    <style>

    .ecopulse-nav-heading {
        color: #24243B;
        font-size: 16px;
        font-weight: 900;
        margin: 12px 0 16px 0;
        letter-spacing: .4px;
    }

    /* Four columns on larger screens */

    div[data-testid="stHorizontalBlock"]:has(
        .st-key-ecopulse_nav_home
    ),
    div[data-testid="stHorizontalBlock"]:has(
        .st-key-ecopulse_nav_market
    ) {
        display: grid !important;
        grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
        gap: 12px !important;
    }

    div[data-testid="stHorizontalBlock"]:has(
        .st-key-ecopulse_nav_home
    ) > div,
    div[data-testid="stHorizontalBlock"]:has(
        .st-key-ecopulse_nav_market
    ) > div {
        width: auto !important;
        min-width: 0 !important;
        flex: unset !important;
    }

    /* Individual section colours */

    .st-key-ecopulse_nav_home button {
        background: #7544D8 !important;
    }

    .st-key-ecopulse_nav_ecoloop button {
        background: #16864B !important;
    }

    .st-key-ecopulse_nav_community button {
        background: #E34B91 !important;
    }

    .st-key-ecopulse_nav_learn button {
        background: #3188D8 !important;
    }

    .st-key-ecopulse_nav_market button {
        background: #E69A27 !important;
    }

    .st-key-ecopulse_nav_assistant button {
        background: #159E9A !important;
    }

    .st-key-ecopulse_nav_account button {
        background: #8B5CC7 !important;
    }

    .st-key-ecopulse_nav_admin button {
        background: #C58A24 !important;
    }

    /* Extra-bold, prominent navigation cards */

    [class*="st-key-ecopulse_nav_"] button {
        min-height: 112px !important;
        height: 112px !important;
        padding: 16px 10px !important;
        border: none !important;
        border-radius: 19px !important;
        color: #FFFFFF !important;
        font-size: 19px !important;
        font-weight: 900 !important;
        line-height: 1.3 !important;
        box-shadow: 0 6px 16px rgba(35, 35, 70, .15) !important;
        transition: transform .2s ease, box-shadow .2s ease !important;
    }

    [class*="st-key-ecopulse_nav_"] button p {
        color: #FFFFFF !important;
        font-size: 19px !important;
        font-weight: 900 !important;
        line-height: 1.3 !important;
    }

    [class*="st-key-ecopulse_nav_"] button:hover {
        filter: brightness(1.08);
        transform: translateY(-3px);
        box-shadow: 0 9px 20px rgba(35, 35, 70, .20) !important;
    }

    [class*="st-key-ecopulse_nav_"] button:focus {
        border: 2px solid #FFFFFF !important;
        outline: 2px solid #24243B !important;
    }

    /* Phone: two columns and four rows */

    @media (max-width: 700px) {

        div[data-testid="stHorizontalBlock"]:has(
            .st-key-ecopulse_nav_home
        ),
        div[data-testid="stHorizontalBlock"]:has(
            .st-key-ecopulse_nav_market
        ) {
            grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
            gap: 9px !important;
        }

        [class*="st-key-ecopulse_nav_"] button {
            min-height: 100px !important;
            height: 100px !important;
            padding: 12px 6px !important;
            border-radius: 16px !important;
            font-size: 16px !important;
        }

        [class*="st-key-ecopulse_nav_"] button p {
            font-size: 16px !important;
            font-weight: 900 !important;
        }
    }

    </style>
    """, unsafe_allow_html=True)


    # -----------------------------------------------
    # EIGHT MAIN SECTIONS
    # -----------------------------------------------

    st.markdown(
        """
        <div class="ecopulse-nav-heading">
            <span class="ecopulse-nav-kicker">YOUR COMMUNITY. YOUR IMPACT.</span>
            <span class="ecopulse-nav-title">Explore EcoLoop</span>
            <span class="ecopulse-nav-accent"></span>
        </div>
        """,
        unsafe_allow_html=True
    )

    # First row

    first_row = st.columns(4)

    with first_row[0]:
        if st.button(
            "🏠 Home",
            key="ecopulse_nav_home",
            use_container_width=True
        ):
            _open_ecoloop_section("Home")

    with first_row[1]:
        if st.button(
            "♻️ EcoLoop",
            key="ecopulse_nav_ecoloop",
            use_container_width=True
        ):
            _open_ecoloop_section("EcoLoop")

    with first_row[2]:
        if st.button(
            "👥 Community",
            key="ecopulse_nav_community",
            use_container_width=True
        ):
            _open_ecoloop_section("Community")

    with first_row[3]:
        if st.button(
            "📚 Learn & Grow",
            key="ecopulse_nav_learn",
            use_container_width=True
        ):
            _open_ecoloop_section("Learn & Grow")

    # Second row

    second_row = st.columns(4)

    with second_row[0]:
        if st.button(
            "🛍️ Market",
            key="ecopulse_nav_market",
            use_container_width=True
        ):
            _open_ecoloop_section("EcoLoop Market")

    with second_row[1]:
        if st.button(
            "🤖 AI Assistant",
            key="ecopulse_nav_assistant",
            use_container_width=True
        ):
            st.session_state["navigation_parent"] = "Home"
            st.session_state["current_page"] = "EcoLoop Assistant"

            st.session_state.pop(
                "main_category",
                None
            )

            st.rerun()

    with second_row[2]:
        if st.button(
            "👤 Account",
            key="ecopulse_nav_account",
            use_container_width=True
        ):
            _open_ecoloop_section("Account")

    with second_row[3]:

        if is_admin():

            if st.button(
                "🛡️ Administration",
                key="ecopulse_nav_admin",
                use_container_width=True
            ):
                _open_ecoloop_section("Administration")




 

# =====================================================
# ECOPULSE — SECTION LANDING PAGES
# =====================================================

def render_section_landing_page(category):

    section_data = {
        "EcoLoop": {
            "icon": "♻️",
            "colour": "#16864B",
            "description": (
                "Manage your environmental activities "
                "and track your impact."
            )
        },
        "Community": {
            "icon": "👥",
            "colour": "#E34B91",
            "description": (
                "Connect, participate and make an impact "
                "alongside your community."
            )
        },
        "Learn & Grow": {
            "icon": "📚",
            "colour": "#3188D8",
            "description": (
                "Discover learning resources and grow "
                "your environmental knowledge."
            )
        },
        "EcoLoop Market": {
            "icon": "🛍️",
            "colour": "#E69A27",
            "description": (
                "Explore materials, listings and "
                "marketplace opportunities."
            )
        },
        "AI Assistant": {
            "icon": "🤖",
            "colour": "#159E9A",
            "description": (
                "Get guidance from the EcoLoop Assistant."
            )
        },
        "Account": {
            "icon": "👤",
            "colour": "#8B5CC7",
            "description": (
                "Manage your account and explore NGIH information."
            )
        },
        "Administration": {
            "icon": "🛡️",
            "colour": "#C58A24",
            "description": (
                "Authorised management and administration tools."
            )
        }
    }

    # Subsection descriptions.

    page_descriptions = {
        "EcoLoop Nodes": "Explore environmental collection stations.",
        "Record Waste": "Submit your environmental contributions.",
        "Collection Management": "Manage collection activities.",
        "Environmental Impact": "View environmental impact information.",
        "Community Groups": "Connect with environmental groups.",
        "Challenges": "Participate in environmental challenges.",
        "Action Gallery": "Explore community environmental activities.",
        "Leaderboard": "View community rankings.",
        "Notifications Centre": "View your notifications.",
        "Explore & Learn": "Access environmental learning resources.",
        "Eco Quizzes": "Test your environmental knowledge.",
        "Browse Market": "Explore marketplace listings.",
        "Create Listing": "Create a marketplace listing.",
        "My Listings": "Manage your listings.",
        "Saved Listings": "View your saved listings.",
        "Wanted Materials": "Explore requested materials.",
        "EcoLoop Assistant": "Get help from your AI assistant.",
        "My Profile": "View and manage your profile.",
        "About NGIH": "Learn about Next Gen Impact Hub."
    }

    # Subsection icons.

    page_icons = {
        "EcoLoop Nodes": "📍",
        "Record Waste": "♻️",
        "Collection Management": "🚛",
        "Environmental Impact": "🌍",
        "Community Groups": "👥",
        "Challenges": "🎯",
        "Action Gallery": "📸",
        "Leaderboard": "🏆",
        "Notifications Centre": "🔔",
        "Explore & Learn": "📚",
        "Eco Quizzes": "🧠",
        "Browse Market": "🛍️",
        "Create Listing": "➕",
        "My Listings": "📋",
        "Saved Listings": "🔖",
        "Wanted Materials": "🔎",
        "EcoLoop Assistant": "🤖",
        "My Profile": "👤",
        "About NGIH": "🌱"
    }

    # Home remains the actual Home dashboard.

    if category == "Home":
        navigate_to("Home")
        st.rerun()
        return

    # Protect administration.

    if category == "Administration" and not is_admin():
        st.error("You are not authorised to access Administration.")
        navigate_to("Home")
        st.rerun()
        return

    config = section_data.get(category)

    if not config:
        st.error("This section could not be found.")
        return

    colour = config["colour"]

    # Match subsection buttons to the main navigation cards.

    st.markdown(
        f"""
        <style>
        div[class*="st-key-ecopulse_subsection_"] button {{
            background-color: {colour} !important;
            color: white !important;
            border: none !important;
            border-radius: 15px !important;
            min-height: 58px !important;
            height: 58px !important;
            padding: 8px 12px !important;
            font-size: 13px !important;
            font-weight: 800 !important;
            gap: 10px !important;
            box-shadow: 0 3px 9px rgba(0,0,0,0.10) !important;
            transition: all 0.2s ease !important;
        }}

        div[class*="st-key-ecopulse_subsection_"] button:hover {{
            filter: brightness(0.92);
            border: none !important;
            color: white !important;
            transform: translateY(-1px);
        }}

        div[class*="st-key-ecopulse_subsection_"] button p {{
            color: white !important;
            font-size: 13px !important;
            font-weight: 800 !important;
        }}

        @media (max-width: 768px) {{
            div[class*="st-key-ecopulse_subsection_"] button {{
                min-height: 55px !important;
                height: 55px !important;
                border-radius: 13px !important;
                padding: 7px 8px !important;
                font-size: 12px !important;
                gap: 8px !important;
            }}

            div[class*="st-key-ecopulse_subsection_"] button p {{
                font-size: 12px !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

    # Section heading.

    st.markdown(
        f"""
        <div class="ecopulse-section-hero"
             style="background:{colour};">
            <h2>{config['icon']} {html.escape(category)}</h2>
            <p>{html.escape(config['description'])}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Back to Home.

    if st.button(
        "← Back to Home",
        key=f"ecopulse_back_home_{category}",
        use_container_width=True
    ):
        navigate_to("Home")
        st.rerun()

    # Get the existing subsections.

    if category == "Administration":
        pages = ADMIN_PAGES
    else:
        pages = NAVIGATION.get(category, [])

    st.markdown(
        '<h3 class="eco-section-heading">Explore this section</h3>',
        unsafe_allow_html=True
    )

    # Notification badge counts are only needed in Community.

    unread_count = 0
    pending_count = 0

    if category == "Community" and is_logged_in():

        user_id = st.session_state.get("user_id")

        if user_id:

            try:
                unread_count = get_unread_notification_count(
                    supabase,
                    user_id
                )
            except Exception:
                unread_count = 0

            # This function becomes available after its import
            # is added to the streamlit_app.py import section.

            pending_counter = globals().get(
                "get_pending_action_count"
            )

            if callable(pending_counter):
                try:
                    pending_count = pending_counter(
                        supabase,
                        user_id
                    )
                except Exception:
                    pending_count = 0

    if pages:

        columns = st.columns(2)

        for index, page in enumerate(pages):

            with columns[index % 2]:

                description = page_descriptions.get(
                    page,
                    "Open this section."
                )

                icon = page_icons.get(page, "📌")

                # Stable key for each subsection button.

                page_slug = "".join(
                    character.lower() if character.isalnum() else "_"
                    for character in page
                )

                                # Compact notification indicators.

                display_name = (
                    "EcoLoop Connect"
                    if page == "Community Groups"
                    else page
                )

                button_label = f"{icon}  {display_name}"

                if page == "Notifications Centre":

                    if unread_count > 0:
                        unread_display = (
                            "99+" if unread_count > 99
                            else str(unread_count)
                        )
                        button_label += f"  🔴{unread_display}"

                    if pending_count > 0:
                        pending_display = (
                            "99+" if pending_count > 99
                            else str(pending_count)
                        )
                        button_label += f"  🟠{pending_display}"
                if st.button(
                    button_label,
                    key=f"ecopulse_subsection_{page_slug}",
                    help=description,
                    type="primary",
                    use_container_width=True
                ):
                    st.session_state["navigation_parent"] = category
                    navigate_to(page)
                    st.rerun()

    # Account status and logout remain accessible.

    if category == "Account":

        st.divider()

        if is_logged_in():

            profile = st.session_state.get("profile") or {}
            display_name = profile.get(
                "full_name",
                "EcoLoop Member"
            )

            st.caption(f"Signed in as {display_name}")

            if st.button(
                "Log Out",
                key="ecopulse_account_logout",
                use_container_width=True
            ):
                clear_user_session()
                st.rerun()

        else:

            st.caption("You are browsing as a guest.")

            if st.button(
                "Log In",
                key="ecopulse_account_login",
                use_container_width=True
            ):
                navigate_to("Login")
                st.rerun()


    

        


   
                          

    

# =====================================================
# PAGE 1 — HOME DASHBOARD
# =====================================================

def home_page():

    render_home_dashboard(
        supabase=supabase,
        is_logged_in=is_logged_in,
        navigate_to=navigate_to,
        app_tagline=APP_TAGLINE,
        eco_card=eco_card,
        show_empty_state=show_empty_state,
        get_user_points=get_user_points,
        leaderboard_renderer=leaderboard_page,
        admin_check=is_admin
    )


# =====================================================
# PAGE 2 — LOGIN
# =====================================================

def login_form():

    st.title("Welcome Back")
    st.write("Log in to continue your EcoLoop journey.")

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    st.divider()

    st.subheader("Member Login")

    with st.form("ecoloop_login_form"):

        email = st.text_input(
            "Email Address",
            placeholder="Enter your registered email"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )

        submitted = st.form_submit_button(
            "Log In",
            use_container_width=True
        )

        if submitted:

            if not email.strip() or not password:
                st.warning("Please enter your email and password.")

            else:
                try:

                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if set_user_session(response):

                        st.success("Welcome back to EcoLoop Node!")

                        st.session_state["current_page"] = "Home"
                        st.session_state["main_category"] = "Home"

                        st.rerun()

                    else:
                        st.error(
                            "Your login was not completed. "
                            "Please try again."
                        )

                except Exception as error:
                    st.error("We could not complete your login.")
                    st.caption(f"Authentication details: {str(error)}")

    st.divider()

    # FORGOT PASSWORD

    with st.expander("Forgot your password?"):

        st.write(
            "Enter your registered email address. "
            "We'll request a password-reset email."
        )

        reset_email = st.text_input(
            "Registered Email",
            key="password_reset_email",
            placeholder="Enter your email address"
        )

        if st.button(
            "Send Password Reset Link",
            use_container_width=True
        ):

            if not reset_email.strip():
                st.warning("Please enter your registered email.")

            else:
                try:

                    supabase.auth.reset_password_for_email(
                        reset_email.strip()
                    )

                    st.success(
                        "If the account exists, a password-reset "
                        "email will be sent. Check your inbox."
                    )

                except Exception as error:
                    st.error("We could not request the password reset.")
                    st.caption(f"Details: {str(error)}")

    st.divider()

    st.write("New to EcoLoop Node?")

    if st.button(
        "Create an Account",
        use_container_width=True
    ):
        navigate_to("Register")
        st.rerun()

         
  
# =====================================================
# PAGE 3 — REGISTRATION
# =====================================================

def registration_form():

    st.title("Join EcoLoop Node")

    st.write(
        "Create an account and become part of a community "
        "working towards a cleaner environment."
    )

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    with st.form("ecoloop_registration_form"):

        full_name = st.text_input(
            "Full Name",
            placeholder="Enter your full name"
        )

        email = st.text_input(
            "Email Address",
            placeholder="Enter your email"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Create a password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Enter your password again"
        )

        submitted = st.form_submit_button(
            "Create Account",
            use_container_width=True
        )

    if submitted:

        if not full_name.strip() or not email.strip():
            st.warning("Please complete your name and email.")

        elif len(password) < 8:
            st.warning(
                "Your password must contain at least 8 characters."
            )

        elif password != confirm_password:
            st.warning("Your passwords do not match.")

        else:

            try:

                response = supabase.auth.sign_up({
                    "email": email.strip(),
                    "password": password,
                    "options": {
                        "data": {
                            "full_name": full_name.strip()
                        }
                    }
                })

                user = getattr(response, "user", None)
                session = getattr(response, "session", None)

                if user and session:

                    set_user_session(response)

                    st.success(
                        "Your account has been created successfully!"
                    )

                    st.session_state["current_page"] = "Home"
                    st.session_state["main_category"] = "Home"
                    st.rerun()

                elif user:

                    st.success(
                        "Registration received. Please check your "
                        "email to confirm your account before logging in."
                    )

                else:

                    st.error(
                        "Registration could not be completed. "
                        "Please try again."
                    )

            except Exception as e:
                st.error(f"Registration failed: {e}")

    st.divider()

    st.write("Already have an account?")

    if st.button("Go to Login", use_container_width=True):
        navigate_to("Login")
        st.rerun()
      

# =====================================================
# PAGE 4 — MY PROFILE
# =====================================================

def account_page():

    if not require_login():
        return

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    try:
        current_user = supabase.auth.get_user().user

        if not current_user:
            st.warning("Please log in to view your profile.")
            return

        user_id = str(current_user.id)

        render_profile_page(
            supabase,
            user_id
        )

    except Exception as error:
        st.error("Your profile could not be opened.")
        st.exception(error)

    return


# =====================================================
# PAGE 5 — ECOLOOP NODES AND QR STATIONS
# =====================================================

# Your currently deployed EcoLoop Node application
APP_URL = (
    "https://ecoloop-node-2-g2jtmgyszhvgynvmnzuo7d.streamlit.app"
)


def generate_station_qr(station_code):

    station_url = (
        f"{APP_URL}/?station={station_code}"
    )

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4
    )

    qr.add_data(station_url)
    qr.make(fit=True)

    qr_image = qr.make_image(
        fill_color="#176B45",
        back_color="white"
    )

    image_buffer = io.BytesIO()
    qr_image.save(image_buffer, format="PNG")
    image_buffer.seek(0)

    return image_buffer


def load_collection_stations():

    if not supabase:
        return []

    try:

        response = (
            supabase
            .table("collection_stations")
            .select("*")
            .order("station_code")
            .execute()
        )

        return response.data or []

    except Exception:

        st.error("Could not load collection stations.")
        return []


def ecoloop_nodes_page():

    st.title("♻️ EcoLoop Nodes")

    st.write(
        "Explore registered EcoLoop collection stations "
        "and use their QR codes to identify where you "
        "are recording a contribution."
    )

    if not supabase:
        st.warning("The database connection is unavailable.")
        return

    # -----------------------------------------------
    # READ STATION CODE FROM QR LINK
    # -----------------------------------------------

    try:

        station_from_url = st.query_params.get("station")

        if isinstance(station_from_url, str):

            st.session_state["selected_station"] = (
                station_from_url.strip()
            )

    except Exception:
        pass

    # -----------------------------------------------
    # LOAD REGISTERED STATIONS
    # -----------------------------------------------

    stations = load_collection_stations()

    if not stations:

        show_empty_state(
            "No collection stations are currently available."
        )
        return

    st.metric(
        "Registered Collection Stations",
        len(stations)
    )

    st.divider()

    # -----------------------------------------------
    # SELECT A STATION
    # -----------------------------------------------

    station_options = {
        (
            f"{station.get('station_code', 'Unknown')} — "
            f"{station.get('station_name', 'Unnamed Station')}"
        ): station.get("station_code")
        for station in stations
    }

    available_codes = list(station_options.values())

    selected_code = st.session_state.get("selected_station")

    if selected_code not in available_codes:
        selected_code = available_codes[0]

    selected_label = next(
        (
            label
            for label, code in station_options.items()
            if code == selected_code
        ),
        list(station_options.keys())[0]
    )

    selected_label = st.selectbox(
        "Choose a collection station",
        options=list(station_options.keys()),
        index=list(station_options.keys()).index(selected_label)
    )

    selected_code = station_options[selected_label]

    st.session_state["selected_station"] = selected_code

    # -----------------------------------------------
    # DISPLAY SELECTED STATION
    # -----------------------------------------------

    selected_station = next(
        (
            station for station in stations
            if station.get("station_code") == selected_code
        ),
        None
    )

    if selected_station:

        st.subheader(
            selected_station.get(
                "station_name",
                "Collection Station"
            )
        )

        st.write(
            f"**Station Code:** {selected_code}"
        )

        st.caption(
            "Use this station's QR code when recording "
            "a waste contribution."
        )

        # -------------------------------------------
        # GENERATE QR CODE
        # -------------------------------------------

        qr_buffer = generate_station_qr(selected_code)

        col1, col2 = st.columns([1, 2])

        with col1:

            st.image(
                qr_buffer,
                caption=f"QR Code — {selected_code}",
                use_container_width=True
            )

            qr_buffer.seek(0)

            st.download_button(
                label="Download Station QR",
                data=qr_buffer,
                file_name=f"{selected_code}_QR.png",
                mime="image/png",
                use_container_width=True
            )

        with col2:

            eco_card(
                "Station identification",
                "This QR code opens EcoLoop Node with the "
                "station code included. Members can then "
                "select that station when submitting a "
                "contribution.",
                "📍"
            )

            eco_card(
                "Contribution verification",
                "Scanning a QR code identifies a station. "
                "It does not independently prove that waste "
                "was physically deposited. Contributions "
                "remain subject to the verification process.",
                "🔐"
            )

    st.divider()

    # -----------------------------------------------
    # ALL REGISTERED STATIONS
    # -----------------------------------------------

    st.subheader("All Registered Stations")

    station_rows = []

    for station in stations:

        station_rows.append({
            "Station Code": station.get("station_code"),
            "Station Name": station.get("station_name")
        })

    st.dataframe(
        pd.DataFrame(station_rows),
        use_container_width=True,
        hide_index=True
    )

# =====================================================
# PAGE 6 — RECORD WASTE CONTRIBUTIONS
# =====================================================

def record_waste_page():

    st.title("♻️ Record Waste")

    st.write(
        "Record your recyclable waste contribution "
        "and help us measure environmental impact."
    )

    # -----------------------------------------------
    # LOGIN REQUIREMENT
    # -----------------------------------------------

    if not require_login():
        return

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    # -----------------------------------------------
    # LOAD COLLECTION STATIONS
    # -----------------------------------------------

    stations = load_collection_stations()

    if not stations:

        st.warning(
            "There are currently no registered collection stations."
        )
        return

    station_options = {
        (
            f"{station.get('station_code')} — "
            f"{station.get('station_name')}"
        ): station.get("station_code")
        for station in stations
    }

    station_labels = list(station_options.keys())

    # -----------------------------------------------
    # MATERIAL CATEGORIES
    # -----------------------------------------------

    MATERIAL_TYPES = [
        "Plastic",
        "Paper",
        "Metal",
        "Glass",
        "Organic",
        "Electronic"
    ]

    st.subheader("Contribution Details")

    st.caption(
        "Please provide accurate information about "
        "the waste you are contributing."
    )


   
    # -----------------------------------------------
    # CONTRIBUTION FORM
    # -----------------------------------------------

    with st.form("record_waste_form"):

        default_station = st.session_state.get(
            "selected_station"
        )

        default_index = 0

        if default_station in station_options.values():
            default_index = list(
                station_options.values()
            ).index(default_station)

        selected_station_label = st.selectbox(
            "Collection Station",
            options=station_labels,
            index=default_index
        )

        material_type = st.selectbox(
            "Material Type",
            options=MATERIAL_TYPES
        )

        weight = st.number_input(
            "Weight (kg)",
            min_value=0.01,
            max_value=10000.0,
            value=1.0,
            step=0.1,
            format="%.2f"
        )

        submitted = st.form_submit_button(
            "Submit Contribution",
            use_container_width=True
        )

    if submitted:

        selected_station_code = station_options[
            selected_station_label
        ]

        if weight <= 0:

            st.warning(
                "Please enter a valid contribution weight."
            )

        else:

            try:

                user_id = st.session_state.get("user_id")

                if not user_id:

                    st.error(
                        "Your login session could not be identified."
                    )

                else:

                    contribution_data = {
                        "user_id": user_id,
                        "station_code": selected_station_code,
                        "material_type": material_type,
                        "weight": float(weight)
                    }

                    response = (
                        supabase
                        .table("waste_contributions")
                        .insert(contribution_data)
                        .execute()
                    )

                    if response.data:

                        saved_contribution = response.data[0]

                        st.session_state[
                            "ecoloop_last_contribution"
                        ] = {
                            "id": saved_contribution.get("id"),
                            "station_code": selected_station_code,
                            "material_type": material_type,
                            "weight": float(weight),
                            "status": "Pending verification"
                        }

                        st.session_state[
                            "ecoloop_show_contribution_success"
                        ] = True

                        st.rerun()

                    else:

                        st.error(
                            "Your contribution could not be confirmed. "
                            "Please try again."
                        )

            except Exception as e:

                st.error(
                    "Contribution submission failed."
                )

                st.error(f"Database error: {str(e)}")

    # -----------------------------------------------
    # CONTRIBUTION SUCCESS CONFIRMATION
    # -----------------------------------------------

    if st.session_state.get(
        "ecoloop_show_contribution_success",
        False
    ):

        contribution = st.session_state.get(
            "ecoloop_last_contribution",
            {}
        )

        st.success("♻️ Waste contributed successfully!")

        st.markdown("### Contribution Summary")

        summary_col1, summary_col2 = st.columns(2)

        with summary_col1:
            st.write("**Collection Station**")
            st.write(contribution.get("station_code", "N/A"))

            st.write("**Material**")
            st.write(contribution.get("material_type", "N/A"))

        with summary_col2:
            st.write("**Weight**")
            st.write(
                f"{contribution.get('weight', 0):.2f} kg"
            )

            st.write("**Status**")
            st.write(contribution.get("status", "Pending verification"))

        st.info(
            "Your contribution will count towards verified "
            "environmental impact after approval."
        )

        if st.button(
            "Record Another Contribution",
            key="ecoloop_record_another_contribution",
            use_container_width=True
        ):

            st.session_state[
                "ecoloop_show_contribution_success"
            ] = False

            st.session_state.pop(
                "ecoloop_last_contribution",
                None
            )

            st.rerun()
 



    # -----------------------------------------------
    # VERIFICATION EXPLANATION
    # -----------------------------------------------

    st.divider()

    st.subheader("What happens after submission?")

    eco_card(
        "1. Contribution submitted",
        "Your material type, weight and selected station "
        "are recorded in EcoLoop Node.",
        "📝"
    )

    eco_card(
        "2. Verification",
        "A coordinator reviews the contribution before "
        "it is accepted as verified.",
        "🔍"
    )

    eco_card(
        "3. Environmental impact",
        "Approved contributions can contribute to your "
        "verified waste totals and the community leaderboard.",
        "🌍"
    )

    st.caption(
        "Submitting a contribution does not automatically "
        "award points or mark it as verified."
    )

# =====================================================
# PAGE 7 — ENVIRONMENTAL IMPACT
# =====================================================

def environmental_impact_page():

    st.title("🌍 Environmental Impact")

    st.write(
        "Explore the measurable environmental "
        "contributions recorded through EcoLoop Node."
    )

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    # -----------------------------------------------
    # LOAD VERIFIED CONTRIBUTIONS
    # -----------------------------------------------

    try:

        response = (
            supabase
            .table("waste_contributions")
            .select(
                "material_type, weight, points, submitted_at"
            )
            .eq("verification_status", "verified")
            .execute()
        )

        contributions = response.data or []

    except Exception:

        st.error(
            "Environmental impact information could not be loaded."
        )
        return

    if not contributions:

        st.info(
            "No verified contributions have been recorded yet. "
            "The environmental dashboard will grow as contributions "
            "are verified."
        )
        return

    # -----------------------------------------------
    # CALCULATE TOTAL IMPACT
    # -----------------------------------------------

    total_weight = sum(
        float(item.get("weight") or 0)
        for item in contributions
    )

    total_contributions = len(contributions)

    total_points = sum(
        int(item.get("points") or 0)
        for item in contributions
    )

    unique_materials = len(set(
        item.get("material_type")
        for item in contributions
        if item.get("material_type")
    ))

    # -----------------------------------------------
    # MAIN IMPACT METRICS
    # -----------------------------------------------

    st.subheader("Community Impact Overview")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Verified Waste",
            f"{total_weight:,.2f} kg"
        )

    with col2:

        st.metric(
            "Verified Contributions",
            total_contributions
        )

    col3, col4 = st.columns(2)

    with col3:

        st.metric(
            "Material Categories",
            unique_materials
        )

    with col4:

        st.metric(
            "Points Awarded",
            total_points
        )

    st.divider()

    # -----------------------------------------------
    # MATERIAL BREAKDOWN
    # -----------------------------------------------

    st.subheader("Waste by Material Type")

    material_totals = {}

    for item in contributions:

        material = item.get(
            "material_type",
            "Other"
        )

        weight = float(item.get("weight") or 0)

        material_totals[material] = (
            material_totals.get(material, 0) + weight
        )

    material_df = pd.DataFrame(
        [
            {
                "Material": material,
                "Weight (kg)": weight
            }
            for material, weight in material_totals.items()
        ]
    )

    material_df = material_df.sort_values(
        "Weight (kg)",
        ascending=False
    )

    st.bar_chart(
        material_df.set_index("Material")
    )

    st.dataframe(
        material_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # -----------------------------------------------
    # CONTRIBUTION HISTORY
    # -----------------------------------------------

    st.subheader("Verified Contribution Records")

    history_rows = []

    for item in contributions:

        history_rows.append({
            "Material": item.get("material_type", "Unknown"),
            "Weight (kg)": float(item.get("weight") or 0),
            "Date": item.get("submitted_at", "")
        })

    history_df = pd.DataFrame(history_rows)

    if "Date" in history_df.columns:

        history_df = history_df.sort_values(
            "Date",
            ascending=False
        )

    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # -----------------------------------------------
    # ENVIRONMENTAL MESSAGE
    # -----------------------------------------------

    eco_card(
        "Measuring collective action",
        "Every verified contribution adds to the community's "
        "record of responsible waste management. These figures "
        "represent recorded waste weights, not estimates of "
        "carbon emissions or pollution prevented.",
        "🌱"
    )



  

# =====================================================
# PAGE 8 — ECOPULSE UNIVERSAL COMMUNITY LEADERBOARD
# =====================================================

def leaderboard_page():

    import html

    # -----------------------------------------------
    # ECOPULSE LEADERBOARD STYLING
    # -----------------------------------------------

    st.markdown("""
        <style>
        .leaderboard-hero {
            background: linear-gradient(135deg, #E34B91, #B82F70);
            color: white;
            padding: 25px 22px;
            border-radius: 18px;
            margin-bottom: 22px;
        }

        .leaderboard-hero h2 {
            color: white !important;
            font-size: 27px !important;
            font-weight: 900 !important;
            margin: 0 0 8px 0;
        }

        .leaderboard-hero p {
            color: white !important;
            font-size: 15px !important;
            font-weight: 600 !important;
            margin: 0;
        }

        .leaderboard-heading {
            color: #E34B91;
            font-size: 23px;
            font-weight: 900;
            margin-top: 24px;
            margin-bottom: 12px;
        }

        .leaderboard-card {
            background: #FFFFFF;
            border: 1px solid #F0D6E3;
            border-radius: 16px;
            padding: 17px;
            margin-bottom: 12px;
            box-shadow: 0 3px 10px rgba(0,0,0,0.04);
        }

        .leaderboard-rank {
            color: #A72C68;
            font-size: 19px;
            font-weight: 900;
            margin-bottom: 7px;
        }

        .leaderboard-name {
            color: #29232A;
            font-size: 17px;
            font-weight: 900;
            overflow-wrap: anywhere;
        }

        .leaderboard-points {
            color: #A72C68;
            font-size: 15px;
            font-weight: 800;
            margin-top: 6px;
        }

        .leaderboard-caption {
            color: #514650;
            font-size: 14px;
            font-weight: 600;
        }

        div[data-testid="stDataFrame"] {
            border: 1px solid #F0D6E3;
            border-radius: 12px;
            overflow: hidden;
        }

        .leaderboard-recognition {
            background: #FCECF4;
            border-left: 5px solid #E34B91;
            padding: 19px;
            border-radius: 13px;
            margin-top: 18px;
        }

        .leaderboard-recognition h4 {
            color: #9E2863;
            font-size: 18px;
            font-weight: 900;
            margin-bottom: 7px;
        }

        .leaderboard-recognition p {
            color: #44343E;
            font-size: 14px;
            font-weight: 600;
            margin: 0;
        }
        </style>
    """, unsafe_allow_html=True)

    # -----------------------------------------------
    # BACK TO COMMUNITY SUBSECTIONS
    # -----------------------------------------------

    if st.button(
        "← Back to Community",
        key="leaderboard_back_community",
        use_container_width=True
    ):
        st.session_state["current_page"] = "__section__:Community"
        st.session_state["main_category"] = "Community"
        st.rerun()

    # -----------------------------------------------
    # PAGE HEADER
    # -----------------------------------------------

    st.markdown("""
        <div class="leaderboard-hero">
            <h2>🏆 Community Leaderboard</h2>
            <p>
                Recognising individuals and communities
                making an impact through environmental action,
                learning and participation.
            </p>
        </div>
    """, unsafe_allow_html=True)

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    # -----------------------------------------------
    # LOAD UNIVERSAL INDIVIDUAL LEADERBOARD
    # -----------------------------------------------

    try:

        individual_response = (
            supabase
            .table("individual_leaderboard")
            .select("*")
            .order("universal_rank")
            .execute()
        )

        individuals = individual_response.data or []

    except Exception as e:

        st.error(
            f"Individual leaderboard could not load: {e}"
        )
        return

    # -----------------------------------------------
    # DISPLAY INDIVIDUAL RANKINGS
    # -----------------------------------------------

    st.markdown(
        '<div class="leaderboard-heading">🌟 Individual Rankings</div>',
        unsafe_allow_html=True
    )

    if individuals:

        medal_icons = {
            1: "🥇",
            2: "🥈",
            3: "🥉"
        }

        top_columns = st.columns(3)

        for index, member in enumerate(individuals[:3]):

            rank = member.get("universal_rank", "-")

            try:
                numeric_rank = int(rank)
            except (ValueError, TypeError):
                numeric_rank = None

            medal = medal_icons.get(numeric_rank, "🏅")

            name = html.escape(
                str(member.get("full_name") or "EcoLoop Member")
            )

            points = member.get("total_points") or 0

            with top_columns[index]:

                st.markdown(
                    f"""
                    <div class="leaderboard-card">
                        <div class="leaderboard-rank">
                            {medal} Rank {html.escape(str(rank))}
                        </div>
                        <div class="leaderboard-name">
                            {name}
                        </div>
                        <div class="leaderboard-points">
                            {html.escape(str(points))} Universal Points
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        individual_rows = []

        for member in individuals:

            individual_rows.append({
                "Rank": member.get("universal_rank"),
                "Member": (
                    member.get("full_name")
                    or "EcoLoop Member"
                ),
                "Universal Points": (
                    member.get("total_points") or 0
                )
            })

        st.dataframe(
            pd.DataFrame(individual_rows),
            use_container_width=True,
            hide_index=True
        )

    else:

        show_empty_state(
            "Individual rankings will appear as members join EcoLoop."
        )

    st.divider()

    # -----------------------------------------------
    # LOAD UNIVERSAL GROUP LEADERBOARD
    # -----------------------------------------------

    st.markdown(
        '<div class="leaderboard-heading">🤝 Community Group Rankings</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="leaderboard-caption">'
        'Groups earn points through activities recorded directly '
        'against their group accounts.'
        '</div>',
        unsafe_allow_html=True
    )

    try:

        group_response = (
            supabase
            .table("group_leaderboard")
            .select("*")
            .order("universal_rank")
            .execute()
        )

        groups = group_response.data or []

        if groups:

            group_rows = []

            for group in groups:

                group_rows.append({
                    "Rank": group.get("universal_rank"),
                    "Community Group": (
                        group.get("group_name")
                        or "Community Group"
                    ),
                    "Universal Points": (
                        group.get("total_points") or 0
                    )
                })

            st.dataframe(
                pd.DataFrame(group_rows),
                use_container_width=True,
                hide_index=True
            )

        else:

            show_empty_state(
                "Community group rankings will appear "
                "as groups earn points."
            )

    except Exception as e:

        st.error(
            f"Community group rankings could not load: {e}"
        )

    st.divider()

    # -----------------------------------------------
    # COMMUNITY RECOGNITION
    # -----------------------------------------------

    st.markdown("""
        <div class="leaderboard-recognition">
            <h4>🌍 One community. Many ways to make an impact.</h4>
            <p>
                Every verified contribution, completed quiz,
                learning activity, environmental action and
                approved challenge can contribute to universal points.
            </p>
        </div>
    """, unsafe_allow_html=True)


            

    

# =====================================================
# PAGE 10 — ECO QUIZ
# =====================================================

def get_quiz_options(question):

    raw_options = question.get("options")

    # Options stored as a dictionary
    if isinstance(raw_options, dict):

        return {
            str(key): str(value)
            for key, value in raw_options.items()
            if value is not None
        }

    # Options stored as a list
    if isinstance(raw_options, list):

        result = {}

        for index, option in enumerate(raw_options):

            default_key = chr(65 + index)

            if isinstance(option, dict):

                key = (
                    option.get("value")
                    or option.get("key")
                    or option.get("label")
                    or default_key
                )

                value = (
                    option.get("text")
                    or option.get("option_text")
                    or option.get("answer")
                    or option.get("label")
                    or str(option)
                )

                result[str(key)] = str(value)

            else:

                result[default_key] = str(option)

        return result

    # Options stored in separate database columns
    result = {}

    for letter, number in zip(
        ["A", "B", "C", "D"],
        ["1", "2", "3", "4"]
    ):

        value = (
            question.get(f"option_{letter.lower()}")
            or question.get(f"option{number}")
            or question.get(f"choice_{letter.lower()}")
        )

        if value is not None:
            result[letter] = str(value)

    return result


def get_quiz_result_data(response):

    data = getattr(response, "data", None)

    if isinstance(data, list) and data:
        return data[0]

    if isinstance(data, dict):
        return data

    return {}


def reset_quiz_session():

    st.session_state["quiz_attempt_id"] = None
    st.session_state["active_quiz_id"] = None
    st.session_state["active_quiz_title"] = None
    st.session_state["active_quiz_questions"] = []
    st.session_state["quiz_question_index"] = 0
    st.session_state["quiz_last_result"] = None
    st.session_state["quiz_completed"] = False
    st.session_state["quiz_final_score"] = None


def eco_quiz_page():

    st.title("🧠 Eco Quiz")

    st.write(
        "Test your environmental knowledge, "
        "learn new facts and earn points through "
        "approved quiz participation."
    )

    # -----------------------------------------------
    # LOGIN REQUIREMENT
    # -----------------------------------------------

    if not require_login():
        return

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    # -----------------------------------------------
    # INITIALISE QUIZ SESSION VARIABLES
    # -----------------------------------------------

    quiz_defaults = {
        "quiz_attempt_id": None,
        "active_quiz_id": None,
        "active_quiz_title": None,
        "active_quiz_questions": [],
        "quiz_question_index": 0,
        "quiz_last_result": None,
        "quiz_completed": False,
        "quiz_final_score": None
    }

    for key, value in quiz_defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value

    # -----------------------------------------------
    # LOAD AVAILABLE QUIZZES
    # -----------------------------------------------

    try:
        quiz_response = (
            supabase
            .table("quizzes")
            .select("*")
            .execute()
        )

        all_quizzes = quiz_response.data or []

    except Exception as e:
        st.error(
            f"Available quizzes could not be loaded: {e}"
        )
        return

    active_quizzes = [
        quiz for quiz in all_quizzes
        if quiz.get(
            "is_active",
            quiz.get("active", True)
        )
    ]
    if not active_quizzes and not st.session_state["quiz_attempt_id"]:

        show_empty_state(
            "There are no active quizzes available at the moment."
        )
        return

    # -----------------------------------------------
    # QUIZ SELECTION
    # -----------------------------------------------

    if not st.session_state["quiz_attempt_id"]:

        st.subheader("Available Quizzes")

        quiz_options = {}

        for quiz in active_quizzes:

            quiz_id = quiz.get("id")

            if not quiz_id:
                continue

            title = (
                quiz.get("title")
                or quiz.get("quiz_title")
                or quiz.get("name")
                or "Environmental Quiz"
            )

            quiz_options[title] = quiz

        if not quiz_options:

            show_empty_state(
                "No usable quizzes were found."
            )
            return

        selected_title = st.selectbox(
            "Choose a quiz",
            options=list(quiz_options.keys())
        )

        selected_quiz = quiz_options[selected_title]

        description = (
            selected_quiz.get("description")
            or selected_quiz.get("quiz_description")
            or "Test your environmental knowledge."
        )

        st.write(description)

        if st.button(
            "Start Quiz",
            use_container_width=True
        ):

            try:

                quiz_id = selected_quiz.get("id")

                question_response = (
                    supabase
                    .table("quiz_questions")
                    .select("*")
                    .eq("quiz_id", quiz_id)
                    .execute()
                )

                questions = question_response.data or []

                if not questions:

                    st.warning(
                        "This quiz does not have any questions yet."
                    )
                    return

                # Create an attempt.
                # The existing database trigger validates it.

                attempt_response = (
                    supabase
                    .table("quiz_attempts")
                    .insert({
                        "user_id": st.session_state["user_id"],
                        "quiz_id": quiz_id
                    })
                    .execute()
                )

                attempt_data = attempt_response.data or []

                if not attempt_data:

                    st.error(
                        "The quiz attempt could not be started."
                    )
                    return

                attempt_id = attempt_data[0].get("id")

                if not attempt_id:

                    st.error(
                        "The database did not return an attempt ID."
                    )
                    return

                st.session_state["quiz_attempt_id"] = attempt_id
                st.session_state["active_quiz_id"] = quiz_id
                st.session_state["active_quiz_title"] = selected_title
                st.session_state["active_quiz_questions"] = questions
                st.session_state["quiz_question_index"] = 0
                st.session_state["quiz_last_result"] = None
                st.session_state["quiz_completed"] = False
                st.session_state["quiz_final_score"] = None

                st.rerun()

            except Exception:

                st.error(
                    "The quiz could not be started. "
                    "Please try again."
                )

        return

    # -----------------------------------------------
    # ACTIVE QUIZ
    # -----------------------------------------------

    st.subheader(
        st.session_state["active_quiz_title"]
    )

    questions = st.session_state["active_quiz_questions"]

    current_index = st.session_state["quiz_question_index"]

    # -----------------------------------------------
    # COMPLETED QUIZ
    # -----------------------------------------------

    if st.session_state["quiz_completed"]:

        st.success("Quiz completed!")

        final_score = st.session_state.get(
            "quiz_final_score"
        )

        if final_score is not None:

            st.metric(
                "Your Final Score",
                final_score
            )

        st.write(
            "Your completed attempt has been processed "
            "by the EcoLoop Node database."
        )

        if st.button(
            "Return to Quiz Library",
            use_container_width=True
        ):

            reset_quiz_session()
            st.rerun()

        return

    # -----------------------------------------------
    # CHECK QUESTION POSITION
    # -----------------------------------------------

    if current_index >= len(questions):

        st.error(
            "The quiz has reached an unexpected state."
        )
        return

    question = questions[current_index]

    question_text = (
        question.get("question_text")
        or question.get("question")
        or question.get("text")
        or "Question text unavailable."
    )

    options = get_quiz_options(question)

    if not options:

        st.error(
            "The answer options for this question "
            "could not be loaded."
        )
        return

    # -----------------------------------------------
    # PROGRESS
    # -----------------------------------------------

    total_questions = len(questions)

    progress = (
        (current_index + 1) / total_questions
    )

    st.progress(progress)

    st.caption(
        f"Question {current_index + 1} of {total_questions}"
    )

    st.markdown(f"### {question_text}")

    # -----------------------------------------------
    # DISPLAY PREVIOUS ANSWER FEEDBACK
    # -----------------------------------------------

    previous_result = st.session_state.get(
        "quiz_last_result"
    )

    if previous_result:

        if previous_result.get("is_correct") is True:
            st.success("Your answer was correct.")

        elif previous_result.get("is_correct") is False:
            st.error("Your answer was not correct.")

        explanation = previous_result.get("explanation")

        if explanation:
            st.info(explanation)

        if current_index < total_questions:

            if st.button(
                "Next Question",
                use_container_width=True
            ):

                st.session_state["quiz_question_index"] += 1
                st.session_state["quiz_last_result"] = None
                st.rerun()

        return

    # -----------------------------------------------
    # ANSWER SUBMISSION
    # -----------------------------------------------

    with st.form(
        f"quiz_question_form_{current_index}"
    ):

        selected_key = st.radio(
            "Choose your answer",
            options=list(options.keys()),
            format_func=lambda key: (
                f"{key}. {options[key]}"
            )
        )

        submitted = st.form_submit_button(
            "Submit Answer",
            use_container_width=True
        )

        if submitted:

            try:

                answer_response = supabase.rpc(
                    "submit_quiz_answer",
                    {
                        "p_attempt_id": (
                            st.session_state["quiz_attempt_id"]
                        ),
                        "p_question_id": question["id"],
                        "p_selected_option": selected_key
                    }
                ).execute()

                result = get_quiz_result_data(
                    answer_response
                )

                if not result:

                    st.error(
                        "The database did not return "
                        "an answer result."
                    )
                    return

                is_correct = result.get(
                    "is_correct",
                    result.get("correct")
                )

                st.session_state["quiz_last_result"] = {
                    "is_correct": is_correct,
                    "explanation": result.get("explanation"),
                }

                # Finish the attempt after the final answer.

                if current_index == total_questions - 1:

                    finish_response = supabase.rpc(
                        "finish_quiz_attempt",
                        {
                            "p_attempt_id": (
                                st.session_state["quiz_attempt_id"]
                            )
                        }
                    ).execute()

                    finish_data = get_quiz_result_data(
                        finish_response
                    )

                    final_score = finish_data.get("score")

                    if final_score is None:

                        try:

                            attempt_result = (
                                supabase
                                .table("quiz_attempts")
                                .select("score")
                                .eq(
                                    "id",
                                    st.session_state["quiz_attempt_id"]
                                )
                                .maybe_single()
                                .execute()
                            )

                            if attempt_result.data:
                                final_score = attempt_result.data.get(
                                    "score"
                                )

                        except Exception:
                            pass

                    st.session_state["quiz_final_score"] = final_score
                    st.session_state["quiz_completed"] = True

                st.rerun()

            except Exception:

                st.error(
                    "Your answer could not be submitted. "
                    "Please try again."
                )

    st.caption(
        "Your answers are checked securely by the EcoLoop "
        "Node database."
    )
            
# =====================================================
# PAGE 11 — COMMUNITY GROUPS
# =====================================================

def community_groups_page():

    if not supabase:
        st.error("The database connection is unavailable.")
        return

    if not require_login():
        return

    user_id = st.session_state.get("user_id")

    if not user_id:
        st.error("Please sign in to access the Community Hub.")
        return

    render_community_groups_page(supabase, user_id)
    

# =====================================================
# PAGE 12 — ENVIRONMENTAL CHALLENGES
# =====================================================

def challenges_page():

    section_heading(
        "Environmental Challenges",
        "Take part in practical activities that create positive environmental change."
    )

    if not require_login():
        return

    user_id = st.session_state.get("user_id")

    try:
        challenges_response = (
            supabase.table("community_challenges")
            .select("*")
            .execute()
        )

        challenges = challenges_response.data or []

    except Exception:
        st.error("We could not load environmental challenges.")
        return

    if not challenges:
        show_empty_state(
            "There are no environmental challenges available yet."
        )
        return

    try:
        participation_response = (
            supabase.table("challenge_participants")
            .select("*")
            .eq("user_id", user_id)
            .execute()
        )

        participations = participation_response.data or []

    except Exception:
        participations = []

    joined_ids = {
        str(item.get("challenge_id"))
        for item in participations
        if item.get("challenge_id") is not None
    }

    st.write("Explore the challenges below and choose one to participate in.")

    for challenge in challenges:

        challenge_id = challenge.get("id")
        challenge_name = (
            challenge.get("challenge_name")
            or challenge.get("title")
            or challenge.get("name")
            or "Environmental Challenge"
        )

        description = (
            challenge.get("description")
            or challenge.get("challenge_description")
            or "Help your community take environmental action."
        )

        status = challenge.get("status", "Available")
        start_date = challenge.get("start_date")
        end_date = challenge.get("end_date")

        with st.container(border=True):

            st.subheader(f"🌍 {challenge_name}")

            st.write(description)

            col1, col2 = st.columns(2)

            with col1:
                st.caption(f"Status: {status}")

            with col2:
                if end_date:
                    st.caption(f"Ends: {end_date}")

            if start_date:
                st.caption(f"Starts: {start_date}")

            if str(challenge_id) in joined_ids:

                st.success("You have joined this challenge.")

            elif challenge_id is not None:

                if st.button(
                    "Join Challenge",
                    key=f"join_challenge_{challenge_id}",
                    use_container_width=True
                ):

                    try:
                        supabase.table(
                            "challenge_participants"
                        ).insert({
                            "challenge_id": challenge_id,
                            "user_id": user_id
                        }).execute()

                        st.success("You have joined the challenge!")
                        st.rerun()

                    except Exception:
                        st.warning(
                            "We could not register your participation. "
                            "You may already be registered, or the database "
                            "may require additional information."
                        )

            else:
                st.caption("Participation is not available for this challenge yet.")

# =====================================================
# PAGE 13 — ACTION GALLERY
# =====================================================

def action_gallery_page():

    from action_gallery import render_action_gallery

    section_heading(
        "Action Gallery",
        "Discover environmental actions and community initiatives."
    )

    # Check login
    if not st.session_state.get("logged_in"):
        st.warning("Please log in to access Action Gallery.")
        return

    # Get logged-in user
    user_id = st.session_state.get("user_id")

    if not user_id:
        st.error("Your account information could not be found. Please log in again.")
        return

    # Get existing profile information
    profile = st.session_state.get("profile") or {}

    user_name = (
        profile.get("full_name")
        or "EcoLoop Member"
    )

    user_role = (
        profile.get("role")
        or "member"
    )

    # Render separate Action Gallery module
    try:
        render_action_gallery(
            supabase=supabase,
            user_id=user_id,
            user_name=user_name,
            user_role=user_role
        )

    except Exception as error:
        st.error(f"Action Gallery could not load: {error}")
# =====================================================
# PAGE 14 — COLLECTION MANAGEMENT
# =====================================================

def collection_management_page():

    section_heading(
        "Collection Management",
        "View EcoLoop collection stations and recorded collection activity."
    )

    if not require_login():
        return

    # ---------------------------------------------
    # COLLECTION STATIONS
    # ---------------------------------------------

    st.subheader("📍 Collection Stations")

    try:
        stations = load_collection_stations()

    except Exception:
        stations = []

    if stations:

        for station in stations:

            station_code = station.get("station_code", "N/A")

            station_name = (
                station.get("station_name")
                or station_code
            )

            with st.container(border=True):

                st.markdown(f"**{station_name}**")

                st.caption(f"Station code: {station_code}")

    else:

        show_empty_state(
            "No collection stations are currently available."
        )

    # ---------------------------------------------
    # COLLECTION RECORDS
    # ---------------------------------------------

    st.divider()

    st.subheader("📦 Collection Records")

    try:
        records_response = (
            supabase.table("collection_records")
            .select("*")
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )

        records = records_response.data or []

    except Exception:

        records = []

        st.info(
            "Collection records are not available through your current access."
        )

    if records:

        display_records = []

        for record in records:

            display_records.append({
                "Station": (
                    record.get("station_code")
                    or record.get("station_name")
                    or "N/A"
                ),
                "Material": (
                    record.get("material_type")
                    or record.get("material")
                    or "N/A"
                ),
                "Weight (kg)": (
                    record.get("weight")
                    or record.get("quantity")
                    or 0
                ),
                "Date": (
                    record.get("created_at")
                    or record.get("collected_at")
                    or "N/A"
                )
            })

        st.dataframe(
            pd.DataFrame(display_records),
            use_container_width=True,
            hide_index=True
        )

    else:

        show_empty_state(
            "No collection records are available yet."
        )


# =====================================================
# PAGE 15 — NOTIFICATIONS CENTRE
# =====================================================

def notifications_page():

    section_heading(
        "Notifications Centre",
        "Your EcoLoop notifications, announcements and activity updates."
    )

    if not require_login():
        return

    user_id = st.session_state.get("user_id")
    profile = st.session_state.get("profile") or {}

    if not user_id:
        st.warning("Please sign in to view your notifications.")
        return

    # Confirm the actual Primary Super Admin account.
    primary_super_admin = is_primary_super_admin(
        user_id,
        profile
    )

    # Render the Notifications Centre.
    render_notifications(
        supabase=supabase,
        user_id=user_id,
        is_primary_super_admin=primary_super_admin
    )


# =====================================================
# UNIVERSAL POINTS SYSTEM
# =====================================================

# =====================================================
# UNIVERSAL POINTS SYSTEM
# =====================================================
                

def award_points(
    supabase,
    user_id,
    points,
    activity_type,
    description,
    contribution_id=None,
    quiz_attempt_id=None,
    group_id=None
):

    try:

        if not user_id:
            return {
                "success": False,
                "message": "User ID is missing."
            }

        if points <= 0:
            return {
                "success": False,
                "message": "Points must be greater than zero."
            }

        transaction = {
            "user_id": user_id,
            "points": int(points),
            "activity_type": activity_type,
            "description": description
        }

        if contribution_id:
            transaction["contribution_id"] = contribution_id

        if quiz_attempt_id:
            transaction["quiz_attempt_id"] = quiz_attempt_id

        if group_id:
            transaction["group_id"] = group_id

        supabase.table(
            "point_transactions"
        ).insert(transaction).execute()

        return {
            "success": True,
            "message": "Points awarded successfully."
        }

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
}
        
# =====================================================
# PAGE 16 — VERIFY CONTRIBUTIONS
# =====================================================

def verify_contributions_page():

    section_heading(
        "Verify Contributions",
        "Review and verify community waste contributions."
    )

    if not is_admin():
        st.error("Access denied. Administrator permissions are required.")
        return

    try:
        response = (
            supabase.table("waste_contributions")
            .select("*")
            .eq("verification_status", "pending")
            .order("submitted_at", desc=False)
            .execute()
        )

        contributions = response.data or []

    except Exception as e:
        st.error(f"Could not load pending contributions: {e}")
        return

    if not contributions:
        show_empty_state(
            "There are no pending contributions to review."
        )
        return

    st.write(
        f"**{len(contributions)} contribution(s)** are awaiting review."
    )

    for contribution in contributions:

        contribution_id = contribution.get("id")

        with st.container(border=True):

            st.markdown(
                f"**Contribution ID:** `{contribution_id}`"
            )

            st.write(
                f"**User:** {contribution.get('user_id', 'N/A')}"
            )

            st.write(
                f"**Station:** {contribution.get('station_code', 'N/A')}"
            )

            st.write(
                f"**Material:** {contribution.get('material_type', 'N/A')}"
            )

            st.write(
                f"**Weight:** {contribution.get('weight', 0)} kg"
            )

            st.caption(
                f"Submitted: {contribution.get('submitted_at', 'N/A')}"
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "Approve",
                    key=f"approve_{contribution_id}",
                    use_container_width=True
                ):

                    try:
                        response = (
                            supabase.table("waste_contributions")
                            .update({
                                "verification_status": "verified"
                            })
                            .eq("id", contribution_id)
                            .eq("verification_status", "pending")
                            .select("id")
                            .execute()
                        )

                        if response.data:

                            award_result = award_points(
                                supabase=supabase,
                                user_id=contribution.get("user_id"),
                                points=1,
                                activity_type="waste_contribution",
                                description=(
                                    f"Verified waste contribution: "
                                    f"{contribution.get('material_type')} "
                                    f"({contribution.get('weight')} kg)"
                                ),
                                contribution_id=contribution_id
                            )

                            if award_result["success"]:
                                st.success(
                                    "Contribution approved and 1 point awarded."
                                )
                                st.rerun()

                            else:
                                st.error(
                                    "Contribution approved, but points "
                                    "could not be awarded."
                                )
                                st.error(award_result["message"])

                        else:
                            st.error(
                                "No contribution was updated. "
                                "Check administrator permissions "
                                "and database policies."
                            )

                    except Exception as e:
                        st.error(f"Approval error: {e}")

# =====================================================
# PAGE 17 — ADMIN STUDIO
# =====================================================

def admin_studio_page():

    render_admin_studio_module(
        supabase,
        st.session_state.get("user_id"),
        st.session_state.get("profile") or {}
    )


# =====================================================
# PAGE 18 — ABOUT NGIH
# =====================================================

def about_ngih_page():

    section_heading(
        "About Next Gen Impact Hub",
        "Creating a generation of youth who lead and influence across governance, economy, environment and technology."
    )

    st.markdown(f"## {NGIH_NAME}")

    st.write(
        "Next Gen Impact Hub (NGIH) is a youth-led initiative established "
        "to create meaningful opportunities for young people to lead, "
        "contribute and influence the development of their communities."
    )

    st.write(
        "NGIH was born from a simple observation: young people often gain "
        "valuable leadership experience through schools, universities and "
        "youth structures, but their involvement frequently ends when their "
        "terms or positions come to an end. The skills, networks, knowledge "
        "and experience they have developed are not always given the space "
        "to grow into sustained community impact."
    )

    st.write(
        "At the same time, youth initiatives are often separated into "
        "individual areas of focus, limiting opportunities for young people "
        "to connect their interests, skills and ideas across different "
        "sectors. NGIH seeks to bridge these gaps by creating a platform "
        "where young people can continue contributing, collaborate across "
        "disciplines and turn their abilities into practical action."
    )

    st.write(
        "We believe youth leadership should not be limited to holding a "
        "position or serving a particular term. It should be a continuous "
        "journey of learning, building, participating and influencing."
    )

    st.divider()

    st.subheader("Our Vision")

    st.write(
        "To create a generation of youth who lead and influence across "
        "governance, economy, environment and technology."
    )

    st.write(
        "We envision young people who are confident in their ability to "
        "shape decisions, develop solutions, create opportunities and "
        "contribute meaningfully to the communities around them."
    )

    st.subheader("Our Mission")

    st.write(NGIH_MISSION)

    st.divider()

    st.subheader("Our Four Pillars")

    st.write(
        "NGIH operates across four interconnected pillars. Each pillar "
        "addresses a different area of development, while collectively "
        "creating opportunities for young people to develop diverse skills "
        "and contribute to broader community progress."
    )

    pillars = [
        (
            "🏛️ Governance & Civic Education",
            "We promote informed, responsible and active citizenship. "
            "Through public speaking, debate, civic education, human rights "
            "awareness and community dialogue, we encourage young people "
            "to understand public issues, express their views and participate "
            "in shaping the decisions that affect their communities."
        ),
        (
            "🌍 Climate Action & Environment",
            "We make environmental responsibility practical and accessible. "
            "Our focus includes climate awareness, environmental education, "
            "community clean-ups, tree planting, waste management, recycling "
            "and youth-led solutions that encourage more sustainable "
            "communities."
        ),
        (
            "💡 Business & Entrepreneurship",
            "We support young people in developing the knowledge and "
            "confidence to turn ideas into opportunities. Through "
            "entrepreneurship development, financial and digital literacy, "
            "business networking, mentorship and practical initiatives, "
            "we encourage innovation, enterprise and economic participation."
        ),
        (
            "🤖 Technology, Innovation, Media & Arts",
            "We use technology and creativity as tools for development. "
            "This pillar encourages digital and media literacy, content "
            "creation, digital storytelling, creative expression and "
            "technology-driven solutions to challenges affecting young "
            "people and their communities."
        )
    ]

    for title, description in pillars:

        with st.container(border=True):

            st.subheader(title)
            st.write(description)

    st.divider()

    st.subheader("How We Work")

    st.write(
        "NGIH is built around an approach that values participation, "
        "practical learning, initiative and accountability."
    )

    working_approach = [
        (
            "Youth-led",
            "Young people are not simply participants in our work. They "
            "are encouraged to develop ideas, lead initiatives, organise "
            "activities and take responsibility for creating change."
        ),
        (
            "Practical and action-oriented",
            "We believe learning should translate into action. Our approach "
            "connects knowledge with practical experiences, allowing young "
            "people to apply skills such as public speaking, debating, "
            "entrepreneurship, digital communication and problem-solving."
        ),
        (
            "Cross-sector collaboration",
            "We recognise that community challenges rarely exist in "
            "isolation. We create opportunities for young people from "
            "different interests and disciplines to work together, share "
            "knowledge and develop connected solutions."
        ),
        (
            "Self-sustaining initiative",
            "NGIH promotes initiative, resourcefulness and responsible "
            "management of available resources. We aim to build projects "
            "that can increasingly sustain their activities through "
            "partnerships, collaboration, community participation and "
            "reinvestment where appropriate."
        ),
        (
            "Accountability and documentation",
            "We value transparency and learning. Activities and initiatives "
            "should be documented through appropriate records, reports "
            "and evidence of participation so that progress can be "
            "understood and improved."
        )
    ]

    for title, description in working_approach:

        with st.container(border=True):

            st.markdown(f"**{title}**")
            st.write(description)

    st.divider()

    st.subheader("What Makes NGIH Different")

    st.write(
        "NGIH looks beyond the idea that young people should only lead "
        "while they occupy a particular position. We believe leadership "
        "experience should become a foundation for continued contribution, "
        "not something that is left behind when a term ends."
    )

    st.write(
        "Our cross-sector approach also recognises that young people "
        "have multiple abilities and interests. Someone can participate "
        "in civic discussions, contribute to environmental initiatives, "
        "develop a business idea and use technology or creative media "
        "to communicate solutions. These areas can reinforce one another "
        "rather than operate separately."
    )

    st.write(
        "We are interested in building a culture where young people "
        "do not wait for opportunities to be handed to them. They are "
        "encouraged to identify challenges, organise around ideas, "
        "use available resources and build initiatives that respond "
        "to real community needs."
    )

    st.divider()

    st.subheader("EcoLoop — Turning Environmental Action into Impact")

    st.write(
        "EcoLoop is a digital environmental and community engagement "
        "initiative developed under NGIH. It translates the Hub's "
        "commitment to youth-led environmental action and technology "
        "into a practical platform where individuals, communities, "
        "organisations and businesses can participate in environmental "
        "activities and connect with opportunities."
    )

    st.write(
        "EcoLoop goes beyond simply recording waste. It brings together "
        "environmental action, education, community participation and "
        "digital engagement in one platform. Its purpose is to make "
        "responsible environmental practices easier to understand, "
        "participate in and track."
    )

    ecoloop_features = [
        (
            "♻️ Waste Management & Node Stations",
            "Users can record different categories of waste, including "
            "plastic, paper, metal, glass, organic and electronic waste. "
            "EcoLoop's Node Stations support structured waste recording "
            "and encourage responsible disposal and recycling practices."
        ),
        (
            "🌱 Community Challenges & Action Gallery",
            "Users can participate in environmental and community "
            "challenges, contribute to approved activities and share "
            "evidence of positive action through the Action Gallery. "
            "This helps showcase participation and encourage collective "
            "responsibility."
        ),
        (
            "🤝 EcoLoop Connect",
            "A community engagement space where users can connect, "
            "communicate through chats and share stories, helping build "
            "a more connected community around shared interests and action."
        ),
        (
            "📚 Learn & Grow",
            "An educational space offering learning materials and "
            "environmental information, alongside Eco Quizzes that "
            "encourage users to test their knowledge and learn more "
            "about sustainability and responsible environmental practices."
        ),
        (
            "🛍️ EcoLoop Market",
            "A marketplace that connects users, businesses and other "
            "community participants. It provides opportunities to "
            "create listings, discover products and services, save "
            "items of interest and communicate with sellers."
        ),
        (
            "🏆 Points & Recognition",
            "EcoLoop incorporates points and recognition for eligible "
            "activities such as waste recording, learning activities, "
            "quizzes and approved challenges. These features encourage "
            "participation and help make individual contributions "
            "more visible."
        ),
        (
            "🤖 EcoLoop Assistant",
            "An in-platform guide designed to help users understand "
            "EcoLoop, navigate its features and find information about "
            "the different activities and services available."
        )
    ]

    for title, description in ecoloop_features:

        with st.container(border=True):

            st.subheader(title)
            st.write(description)

    st.write(
        "Through these interconnected features, EcoLoop seeks to make "
        "environmental participation more accessible while bringing "
        "together learning, community engagement, technology and "
        "opportunities for positive action."
    )

    st.info(
        "EcoLoop reflects NGIH's belief that technology should do more "
        "than provide convenience. It can help people learn, participate, "
        "connect and turn everyday environmental action into measurable "
        "community impact."
    )

    st.divider()

    st.subheader("Our Identity")

    st.write(
        "NGIH was founded by Munashe Roy Mutopa, whose vision was to "
        "create a platform where young people could continue developing "
        "their leadership, skills and influence beyond individual "
        "positions or terms of service."
    )

    st.write(
        "The idea behind NGIH was first conceived on 8 April 2026, "
        "which is recognised as the initiative's founding anniversary."
    )

    st.caption("Founder & General Coordinator: Munashe Roy Mutopa")
    st.caption("Founded: 8 April 2026")

    st.divider()

    st.write(
        "Next Gen Impact Hub is committed to building a generation "
        "of young people who do not simply wait for the future, but "
        "actively participate in shaping it."
    )

    st.caption(f"Powered by {NGIH_NAME} (NGIH)")


# =====================================================
# PAGE 19 — SYSTEM DIAGNOSTICS
# =====================================================

def system_diagnostics_page():

    section_heading(
        "System Diagnostics",
        "Monitor the basic health and configuration of EcoLoop Node."
    )

    if not is_admin():
        st.error("Access denied. Administrator permissions are required.")
        return

    st.subheader("🔧 System Status")

    # ---------------------------------------------
    # APPLICATION STATUS
    # ---------------------------------------------

    st.metric("Application", APP_NAME)
    st.metric("Application Version", APP_VERSION)

    # ---------------------------------------------
    # DATABASE CONNECTION
    # ---------------------------------------------

    if supabase is not None:

        try:
            supabase.table("profiles").select("id").limit(1).execute()

            st.success("Database connection: Operational")

        except Exception as error:

            st.error("Database connection: Check required")

            st.caption(
                f"Error type: {type(error).__name__}"
            )

    else:

        st.error("Database connection: Not established")

        st.caption(
            f"Connection error type: {supabase_error or 'Unknown'}"
        )

    # ---------------------------------------------
    # SESSION STATUS
    # ---------------------------------------------

    st.divider()

    st.subheader("👤 Session Status")

    st.write(
        f"Login status: {'Logged in' if is_logged_in() else 'Logged out'}"
    )

    st.write(
        f"Administrator access: {'Yes' if is_admin() else 'No'}"
    )

    # ---------------------------------------------
    # CONFIGURATION
    # ---------------------------------------------

    st.divider()

    st.subheader("⚙️ Application Configuration")

    st.write(f"Application name: {APP_NAME}")

    st.write(f"Version: {APP_VERSION}")

    st.write("Database provider: Supabase")

    st.write("Interface framework: Streamlit")

    st.info(
        "This page performs basic connection checks only. "
        "It does not expose credentials, authentication tokens "
        "or private database information."
    )

    st.caption(
        "For technical errors, check the Streamlit application logs "
        "and Supabase project logs."
    )

# =====================================================
# FINAL SECTION — FOOTER AND APP ROUTER
# =====================================================

# ---------------------------------------------
# COLLECTION MANAGEMENT PAGE
# ---------------------------------------------

def collection_management_page():

    profile = st.session_state.get("profile") or {}

    user_role = profile.get("role")

    render_collection_stations(
        supabase,
        user_role=user_role
    )


# =====================================================
# AD CENTER PAGE
# =====================================================

def ad_center_page():

    from ad_center_ui import render_ad_center

    render_ad_center(
        supabase,
        st.session_state.get("user_id"),
        st.session_state.get("profile") or {}
    )
    

# ---------------------------------------------
# PAGE ROUTING
# ---------------------------------------------

PAGE_ROUTES = {

    "Home": home_page,

    "Login": login_form,
    "Register": registration_form,

    "EcoLoop Nodes": ecoloop_nodes_page,
    "Record Waste": record_waste_page,
    "Collection Management": collection_management_page,
    "Environmental Impact": environmental_impact_page,

    "Community Groups": community_groups_page,

    "Challenges": lambda: render_challenges_page(
        supabase,
        st.session_state.get("user_id"),
        is_admin()
    ),

    "Action Gallery": action_gallery_page,
    "Leaderboard": leaderboard_page,
    "Notifications Centre": notifications_page,

    "EcoLoop Assistant": render_ai_assistant,

    "Explore & Learn": lambda: render_explore_learn(
        supabase,
        user_id=st.session_state.get("user_id"),
        user_name=(
            (st.session_state.get("profile") or {}).get("full_name")
            or "EcoLoop Member"
        ),
        group_id=None,
        is_coordinator=(
            (st.session_state.get("profile") or {}).get("role")
            in ["coordinator", "admin", "super_admin"]
        )
    ),

    "Eco Quizzes": lambda: render_eco_quizzes(
        supabase,
        st.session_state.get("user_id"),
        st.session_state.get("profile")
    ),

    "EcoLoop Market": lambda: render_ecoloop_market(
        supabase=supabase,
        dashboard_state_key="current_page",
        dashboard_page="Home",
        community_page="Community Groups"
    ),

    "Verify Contributions": verify_contributions_page,
    "System Diagnostics": system_diagnostics_page,
    "Admin Studio": admin_studio_page,
    "Ad Center": ad_center_page,

    "My Profile": account_page,
    "About NGIH": about_ngih_page
}


# ---------------------------------------------
# RENDER NAVIGATION
# ---------------------------------------------

show_app_header()
render_navigation()


# ---------------------------------------------
# DISPLAY SELECTED PAGE
# ---------------------------------------------

current_page = st.session_state.get(
    "current_page",
    "Home"
)

# LEVEL 2: SECTION LANDING PAGE
if str(current_page).startswith("__section__:"):

    section_name = str(current_page).split(":", 1)[1]

    render_section_landing_page(section_name)

# LEVEL 3: SELECTED DESTINATION PAGE
else:

    parent_section = st.session_state.get(
        "navigation_parent"
    )

    if (
        parent_section
        and current_page not in ["Home", "Login", "Register"]
    ):

        back_label = (
            "← Back to Dashboard"
            if parent_section == "Home"
            else f"← Back to {parent_section}"
        )

        if st.button(
            back_label,
            key="ecopulse_back_to_parent"
        ):

            if parent_section == "Home":

                st.session_state["current_page"] = "Home"

                st.session_state.pop(
                    "navigation_parent",
                    None
                )

                st.session_state.pop(
                    "main_category",
                    None
                )

            else:

                st.session_state["current_page"] = (
                    f"__section__:{parent_section}"
                )

                st.session_state["main_category"] = parent_section

            st.rerun()

    selected_page = PAGE_ROUTES.get(
        current_page,
        home_page
    )

    selected_page()



    


            




            


# ---------------------------------------------
# NGIH FOOTER — ECOLOOP
# ---------------------------------------------

st.divider()

st.markdown("### ♻️ EcoLoop")

st.markdown("**Powered by Next Gen Impact Hub (NGIH)**")

st.caption("Designed by Munashe Roy Mutopa — Founder & General Coordinator")

st.caption("Version 2.0")

st.caption("© 2026 Next Gen Impact Hub. All rights reserved.")

# ============================================================
# OVERRIDE - MY PROFILE - PASTE AT BOTTOM ONLY - DO NOT EDIT TOP
# ============================================================

def _ecoloop_my_profile_override(supabase, user_id):

    try:
        me = get_member_profile(supabase, user_id) or {}
    except Exception:
        me = {}

    st.markdown("### 👤 My Profile")

    avatar = get_avatar_url(supabase, me)

    if avatar:
        st.image(avatar, width=200, caption="Your profile picture")
    else:
        st.info("No profile picture yet.")

    st.write(f"**{me.get('display_name') or ''}**")
    st.write(f"@{me.get('username') or ''}")
    st.write(me.get("bio") or "")

    st.markdown("---")


# ============================================================
# ACCOUNT PROFILE OVERRIDE - SHARED PROFILE MODULE
# ============================================================

try:
    _orig_account_profiles = render_account_profiles
except Exception:
    _orig_account_profiles = None


def render_account_profiles(supabase, page="profile", **kwargs):

    if page == "profile":
        try:
            current_user = supabase.auth.get_user().user
            uid = str(current_user.id) if current_user else None

            if uid:
                render_profile_page(supabase, uid)
                return

        except Exception as e:
            st.error(f"Profile could not load: {e}")
            return

    if _orig_account_profiles is not None:
        try:
            _orig_account_profiles(supabase, page=page, **kwargs)
        except TypeError:
            _orig_account_profiles(supabase, page)
