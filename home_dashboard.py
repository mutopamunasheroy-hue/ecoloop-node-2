
"""
EcoLoop — EcoPulse Home Dashboard
Responsive light design. Preserves existing application functionality.
"""

import html
import pandas as pd
import streamlit as st


# =====================================================
# ECOPULSE COLOUR SYSTEM
# =====================================================

COLOURS = {
    "home": "#7544D8",
    "ecoloop": "#16864B",
    "community": "#E34B91",
    "learn": "#3188D8",
    "market": "#E69A27",
    "assistant": "#159E9A",
    "account": "#8B5CC7",
    "admin": "#C58A24",
}

LIGHT_BACKGROUND = "#F6F7FC"
CARD_BACKGROUND = "#FFFFFF"
TEXT_PRIMARY = "#24243B"
TEXT_MUTED = "#73758A"
BORDER = "#E9EAF2"


# =====================================================
# DESIGN SYSTEM
# =====================================================

def _dashboard_styles():

    st.markdown("""
    <style>

    /* Main dashboard background */

    [data-testid="stAppViewContainer"] {
        background: #F6F7FC;
    }

    [data-testid="stMain"] {
        background: #F6F7FC;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 5rem;
        max-width: 1400px;
    }

    /* Welcome hero */

    .eco-pulse-hero {
        position: relative;
        overflow: hidden;
        padding: 32px;
        border-radius: 24px;
        margin: 8px 0 26px 0;
        color: #FFFFFF;
        background: linear-gradient(
            120deg,
            #30245E 0%,
            #6550B5 55%,
            #159E9A 100%
        );
        box-shadow: 0 12px 30px rgba(62, 48, 125, .16);
    }

    .eco-pulse-hero h1,
    .eco-pulse-hero h2,
    .eco-pulse-hero p {
        color: #FFFFFF !important;
    }

    .eco-pulse-hero h1 {
        font-size: clamp(26px, 4vw, 38px);
        font-weight: 850;
        letter-spacing: -1px;
        margin: 0 0 9px 0;
    }

    .eco-pulse-hero h2 {
        font-size: clamp(23px, 3vw, 32px);
        font-weight: 800;
        margin: 0 0 8px 0;
    }

    .eco-pulse-hero p {
        font-size: 15px;
        line-height: 1.6;
        opacity: .93;
        margin: 0;
    }

    .eco-hero-tag {
        display: inline-block;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        padding: 6px 11px;
        border-radius: 20px;
        margin-bottom: 13px;
        color: #FFFFFF;
        background: rgba(255,255,255,.17);
    }

    /* Section headings */

    .eco-section-heading {
        color: #24243B;
        font-size: 23px;
        font-weight: 850;
        letter-spacing: -.5px;
        margin: 27px 0 14px 0;
    }

    .eco-section-subtitle {
        color: #73758A;
        font-size: 13px;
        margin: -8px 0 17px 0;
    }

    /* Impact cards */

    .eco-impact-card {
        background: #FFFFFF;
        border: 1px solid #E9EAF2;
        border-radius: 17px;
        padding: 17px 15px;
        min-height: 118px;
        box-shadow: 0 4px 15px rgba(38, 38, 75, .045);
    }

    .eco-impact-icon {
        font-size: 21px;
        margin-bottom: 9px;
    }

    .eco-impact-label {
        color: #73758A;
        font-size: 12px;
        font-weight: 650;
        margin-bottom: 5px;
    }

    .eco-impact-value {
        color: #24243B;
        font-size: clamp(19px, 2.5vw, 25px);
        font-weight: 850;
        line-height: 1.2;
    }

    /* Navigation section cards */

    .eco-section-card {
        min-height: 155px;
        padding: 20px;
        border-radius: 19px;
        margin-bottom: 9px;
        background: #FFFFFF;
        border: 1px solid #E9EAF2;
        box-shadow: 0 5px 18px rgba(38, 38, 75, .055);
        transition: transform .2s ease, box-shadow .2s ease;
    }

    .eco-section-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 24px rgba(38, 38, 75, .10);
    }

    .eco-section-icon {
        display: flex;
        width: 47px;
        height: 47px;
        border-radius: 15px;
        align-items: center;
        justify-content: center;
        color: #FFFFFF;
        font-size: 25px;
        margin-bottom: 13px;
    }

    .eco-section-card h3 {
        color: #24243B;
        font-size: 17px;
        font-weight: 800;
        margin: 0 0 7px 0;
    }

    .eco-section-card p {
        color: #73758A;
        font-size: 12px;
        line-height: 1.5;
        margin: 0;
    }

    /* Buttons */

    div.stButton > button {
        border-radius: 12px;
        font-weight: 700;
        min-height: 42px;
        transition: all .2s ease;
    }

    div.stButton > button:hover {
        transform: translateY(-1px);
    }

    /* Advertisement */

    .eco-ad-slot {
        padding: 23px;
        border-radius: 20px;
        margin: 23px 0;
        color: #FFFFFF;
        background: linear-gradient(
            120deg,
            #24234B,
            #6550B5
        );
        box-shadow: 0 7px 20px rgba(36, 35, 75, .12);
    }

    .eco-ad-slot h3,
    .eco-ad-slot p {
        color: #FFFFFF !important;
    }

    .eco-ad-slot h3 {
        font-size: 20px;
        font-weight: 800;
        margin: 12px 0 7px 0;
    }

    .eco-ad-slot p {
        font-size: 13px;
        opacity: .9;
        margin: 0;
    }

    .eco-ad-label {
        display: inline-block;
        padding: 5px 11px;
        border-radius: 20px;
        background: rgba(255,255,255,.16);
        color: #FFFFFF;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 1px;
    }

    /* General dashboard panels */

    .eco-dashboard-panel {
        background: #FFFFFF;
        border: 1px solid #E9EAF2;
        border-radius: 18px;
        padding: 19px;
        box-shadow: 0 4px 16px rgba(38, 38, 75, .045);
        margin-bottom: 16px;
    }

    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E9EAF2;
        border-radius: 15px;
        padding: 13px;
        box-shadow: 0 3px 12px rgba(38, 38, 75, .04);
    }

    [data-testid="stMetricLabel"] {
        color: #73758A;
        font-size: 12px;
        font-weight: 650;
    }

    [data-testid="stMetricValue"] {
        color: #24243B;
        font-weight: 850;
    }

    /* Mobile */

    @media (max-width: 700px) {

        .block-container {
            padding-top: 1rem;
            padding-left: .8rem;
            padding-right: .8rem;
        }

        .eco-pulse-hero {
            padding: 23px 19px;
            border-radius: 19px;
        }

        .eco-section-heading {
            font-size: 20px;
        }

        .eco-section-card {
            min-height: 145px;
            padding: 15px;
            border-radius: 16px;
        }

        .eco-section-icon {
            width: 42px;
            height: 42px;
            font-size: 22px;
        }

        .eco-impact-card {
            padding: 13px 11px;
            min-height: 105px;
        }

        .eco-dashboard-panel {
            padding: 13px;
        }
    }

    </style>
    """, unsafe_allow_html=True)


# =====================================================
# HELPERS
# =====================================================

def _safe_name(value):
    return html.escape(str(value or "EcoLoop Member"))


def _go_to_page(navigate_to, page):
    navigate_to(page)
    st.rerun()


def _render_section_card(
    title,
    description,
    icon,
    colour,
    page,
    navigate_to,
    key
):

    st.markdown(
        f"""
        <div class="eco-section-card">
            <div class="eco-section-icon"
                 style="background:{colour};">
                {icon}
            </div>
            <h3>{html.escape(title)}</h3>
            <p>{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        f"Open {title} →",
        key=key,
        use_container_width=True
    ):
        _go_to_page(navigate_to, page)


def _render_impact_card(icon, label, value):

    st.markdown(
        f"""
        <div class="eco-impact-card">
            <div class="eco-impact-icon">{icon}</div>
            <div class="eco-impact-label">
                {html.escape(str(label))}
            </div>
            <div class="eco-impact-value">
                {html.escape(str(value))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def _render_advertisement():

    st.markdown("""
    <div class="eco-ad-slot">
        <span class="eco-ad-label">Advertisement</span>
        <h3>Discover opportunities with EcoLoop</h3>
        <p>
            Featured partner campaigns and community promotions
            will appear here.
        </p>
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# HOME DASHBOARD
# =====================================================

def render_home_dashboard(
    supabase,
    is_logged_in,
    navigate_to,
    app_tagline,
    eco_card,
    show_empty_state,
    get_user_points,
    leaderboard_renderer=None,
    admin_check=None
):

    _dashboard_styles()

    tagline = html.escape(
        str(
            app_tagline
            or "Turning everyday environmental action into measurable community impact."
        )
    )

    # -------------------------------------------------
    # HERO
    # -------------------------------------------------

    st.markdown(
        f"""
        <div class="eco-pulse-hero">
            <span class="eco-hero-tag">NEXT GEN IMPACT HUB</span>
            <h1>♻️ Welcome to EcoLoop</h1>
            <p>{tagline}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    if not supabase:
        st.warning(
            "The database connection is currently unavailable. "
            "Some dashboard information may not load."
        )

    # -------------------------------------------------
    # GUEST VIEW
    # -------------------------------------------------

    if not is_logged_in():

        st.markdown(
            '<h3 class="eco-section-heading">'
            'Small actions. Measurable impact.</h3>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<p class="eco-section-subtitle">'
            'Discover what you can do with EcoLoop.</p>',
            unsafe_allow_html=True
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            eco_card(
                "Record your environmental action",
                "Contribute recyclable waste and help build "
                "a cleaner, more sustainable community.",
                "♻️"
            )

        with col2:
            eco_card(
                "Connect with your community",
                "Join environmental groups, take part in "
                "challenges and learn from other members.",
                "🌍"
            )

        with col3:
            eco_card(
                "Track environmental progress",
                "Follow verified contributions and discover "
                "how community action creates measurable impact.",
                "📊"
            )

        st.markdown(
            '<h3 class="eco-section-heading">Get started</h3>',
            unsafe_allow_html=True
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Create an Account",
                key="ecopulse_guest_register",
                use_container_width=True
            ):
                _go_to_page(navigate_to, "Register")

        with col2:
            if st.button(
                "Log In",
                key="ecopulse_guest_login",
                use_container_width=True
            ):
                _go_to_page(navigate_to, "Login")

        st.markdown(
            '<h3 class="eco-section-heading">About EcoLoop</h3>',
            unsafe_allow_html=True
        )

        st.write(
            "EcoLoop is a community-focused environmental "
            "technology platform developed under Next Gen "
            "Impact Hub (NGIH). It encourages responsible waste "
            "management, environmental learning and community "
            "participation."
        )

        return

    # -------------------------------------------------
    # MEMBER WELCOME
    # -------------------------------------------------

    profile = st.session_state.get("profile") or {}
    user = st.session_state.get("user")
    metadata = getattr(user, "user_metadata", None) or {}

    display_name = (
        profile.get("full_name")
        or metadata.get("full_name")
        or "EcoLoop Member"
    )

    user_id = st.session_state.get("user_id")

    st.markdown(
        f"""
        <div class="eco-pulse-hero">
            <span class="eco-hero-tag">YOUR ECOLOOP JOURNEY</span>
            <h2>Welcome back, {_safe_name(display_name)}!</h2>
            <p>Your environmental journey, all in one place.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # -------------------------------------------------
    # LOAD CONTRIBUTIONS
    # -------------------------------------------------

    contributions = []
    verified = []
    verified_weight = 0.0
    pending_count = 0

    if supabase and user_id:

        try:
            response = (
                supabase.table("waste_contributions")
                .select(
                    "id, material_type, weight, "
                    "verification_status, submitted_at, points"
                )
                .eq("user_id", user_id)
                .order("submitted_at", desc=True)
                .execute()
            )

            contributions = response.data or []

            verified = [
                item for item in contributions
                if item.get("verification_status") == "verified"
            ]

            verified_weight = sum(
                float(item.get("weight") or 0)
                for item in verified
            )

            pending_count = sum(
                1 for item in contributions
                if item.get("verification_status") == "pending"
            )

        except Exception:
            st.warning(
                "Your contribution summary could not be loaded."
            )

    # -------------------------------------------------
    # POINTS
    # -------------------------------------------------

    total_points = 0

    if supabase and user_id:

        try:
            total_points = get_user_points(supabase, user_id)

        except Exception:
            total_points = 0

    # -------------------------------------------------
    # IMPACT OVERVIEW
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'Your EcoLoop Overview</h3>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="eco-section-subtitle">'
        'A snapshot of your recorded environmental activity.</p>',
        unsafe_allow_html=True
    )

    metric_columns = st.columns(4)

    metrics = [
        ("📦", "Total Submissions", len(contributions)),
        ("♻️", "Verified Waste", f"{verified_weight:.2f} kg"),
        ("⭐", "Points Earned", total_points),
        ("⏳", "Pending Verification", pending_count),
    ]

    for column, metric in zip(metric_columns, metrics):

        with column:
            _render_impact_card(
                metric[0],
                metric[1],
                metric[2]
            )

    # -------------------------------------------------
    # EXISTING LEADERBOARD
    # -------------------------------------------------

    if callable(leaderboard_renderer):

        st.markdown(
            '<h3 class="eco-section-heading">'
            'Community Leaderboard</h3>',
            unsafe_allow_html=True
        )

        leaderboard_renderer()

    # -------------------------------------------------
    # ADVERTISEMENT
    # -------------------------------------------------

    _render_advertisement()

    # -------------------------------------------------
    # EXPLORE ALL MAIN SECTIONS
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'Explore EcoLoop</h3>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="eco-section-subtitle">'
        'Everything you need, organised in one place.</p>',
        unsafe_allow_html=True
    )

    features = [
        (
            "EcoLoop",
            "Explore collection stations, record waste "
            "and track environmental impact.",
            "♻️",
            COLOURS["ecoloop"],
            "EcoLoop Nodes"
        ),
        (
            "Community",
            "Connect with members, join groups and "
            "participate in environmental activities.",
            "🌍",
            COLOURS["community"],
            "Community Groups"
        ),
        (
            "Learn & Grow",
            "Explore learning resources and test "
            "your environmental knowledge.",
            "📚",
            COLOURS["learn"],
            "Explore & Learn"
        ),
        (
            "EcoLoop Market",
            "Discover materials, listings and "
            "community marketplace opportunities.",
            "🛍️",
            COLOURS["market"],
            "Browse Market"
        ),
        (
            "AI Assistant",
            "Get guidance and information from "
            "the EcoLoop Assistant.",
            "🤖",
            COLOURS["assistant"],
            "EcoLoop Assistant"
        ),
        (
            "Account",
            "Manage your profile and view "
            "information about NGIH.",
            "👤",
            COLOURS["account"],
            "My Profile"
        ),
    ]

    if callable(admin_check):

        try:
            if admin_check():
                features.append(
                    (
                        "Administration",
                        "Access authorised management "
                        "and administration tools.",
                        "🛡️",
                        COLOURS["admin"],
                        "Admin Studio"
                    )
                )

        except Exception:
            pass

    columns = st.columns(2)

    for index, feature in enumerate(features):

        title, description, icon, colour, page = feature

        with columns[index % 2]:

            _render_section_card(
                title,
                description,
                icon,
                colour,
                page,
                navigate_to,
                f"ecopulse_section_{index}"
            )

    # -------------------------------------------------
    # ADMIN STUDIO ACCESS
    # -------------------------------------------------

    # Administration is represented by its own
    # coloured section card above for authorised users.

    # -------------------------------------------------
    # RECENT CONTRIBUTIONS
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'Your Recent Contributions</h3>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="eco-section-subtitle">'
        'Your latest recorded environmental contributions.</p>',
        unsafe_allow_html=True
    )

    if contributions:

        recent_rows = []

        for item in contributions[:5]:

            recent_rows.append({
                "Material": item.get("material_type", "Unknown"),
                "Weight (kg)": item.get("weight", 0),
                "Status": str(
                    item.get("verification_status", "Unknown")
                ).capitalize(),
                "Date": item.get("submitted_at", "")
            })

        st.dataframe(
            pd.DataFrame(recent_rows),
            use_container_width=True,
            hide_index=True
        )

    else:

        show_empty_state(
            "You have not recorded any waste contributions yet. "
            "Your first contribution can start your EcoLoop journey."
        )

    # -------------------------------------------------
    # QUICK ACTIONS
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">Quick Actions</h3>',
        unsafe_allow_html=True
    )

    action_columns = st.columns(3)

    with action_columns[0]:

        if st.button(
            "♻️ Record Waste",
            key="ecopulse_quick_record_waste",
            use_container_width=True
        ):
            _go_to_page(navigate_to, "Record Waste")

    with action_columns[1]:

        if st.button(
            "📊 View Impact",
            key="ecopulse_quick_view_impact",
            use_container_width=True
        ):
            _go_to_page(navigate_to, "Environmental Impact")

    with action_columns[2]:

        if st.button(
            "🏆 Leaderboard",
            key="ecopulse_quick_leaderboard",
            use_container_width=True
        ):
            _go_to_page(navigate_to, "Leaderboard")

    # -------------------------------------------------
    # COMMUNITY MESSAGE
    # -------------------------------------------------

    st.markdown(
        """
        <div class="eco-dashboard-panel">
            <h3 style="color:#16864B; margin-top:0;">
                🌱 Every contribution counts
            </h3>
            <p style="color:#73758A; margin-bottom:0;">
                Your verified environmental actions contribute
                to a wider community effort towards responsible
                waste management and environmental protection.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )
