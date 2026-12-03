
"""
EcoLoop Node — Modern Home Dashboard
Visual redesign preserving existing application functionality.
"""

import html
import pandas as pd
import streamlit as st


# =====================================================
# DESIGN SYSTEM
# =====================================================

def _dashboard_styles():
    st.markdown("""
    <style>
    .eco-home-hero {
        padding: 30px 28px;
        border-radius: 22px;
        margin: 8px 0 22px 0;
        background: linear-gradient(120deg, #176B45, #168C83);
        color: #FFFFFF !important;
        box-shadow: 0 8px 24px rgba(23,107,69,.16);
    }

    .eco-home-hero h1,
    .eco-home-hero h2,
    .eco-home-hero p {
        color: #FFFFFF !important;
        margin-bottom: 6px;
    }

    .eco-home-hero h1 {
        font-size: clamp(25px, 4vw, 36px);
        font-weight: 800;
    }

    .eco-home-hero p {
        opacity: .92;
        font-size: 15px;
    }

    .eco-section-heading {
        font-size: 22px;
        font-weight: 800;
        margin: 26px 0 14px 0;
        letter-spacing: -.4px;
    }

    .eco-impact-panel {
        padding: 18px;
        border-radius: 18px;
        background: var(--eco-surface, #FFFFFF);
        border: 1px solid var(--eco-border, #DCE5DC);
        box-shadow: 0 5px 18px rgba(20,50,30,.06);
        margin: 8px 0 20px 0;
    }

    .eco-preview-card {
        min-height: 155px;
        padding: 20px;
        margin: 0 0 10px 0;
        border-radius: 18px;
        background: var(--eco-surface, #FFFFFF);
        border: 1px solid var(--eco-border, #DCE5DC);
        box-shadow: 0 5px 18px rgba(20,50,30,.06);
        transition: transform .2s ease, box-shadow .2s ease;
    }

    .eco-preview-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 25px rgba(20,50,30,.11);
    }

    .eco-feature-icon {
        width: 43px;
        height: 43px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 13px;
        background: rgba(168,217,79,.20);
        font-size: 23px;
        margin-bottom: 12px;
    }

    .eco-preview-card h3 {
        font-size: 17px;
        font-weight: 750;
        margin: 0 0 7px 0;
        color: var(--eco-text, #17231D);
    }

    .eco-preview-card p {
        font-size: 13px;
        line-height: 1.5;
        margin: 0;
        color: var(--eco-muted, #52645A);
    }

    .eco-ad-slot {
        padding: 22px;
        border-radius: 18px;
        margin: 22px 0;
        background: linear-gradient(120deg, #203D32, #176B45);
        border: 1px solid rgba(168,217,79,.35);
        color: #FFFFFF !important;
    }

    .eco-ad-slot h3,
    .eco-ad-slot p {
        color: #FFFFFF !important;
    }

    .eco-ad-slot h3 {
        font-size: 20px;
        margin: 10px 0 6px 0;
    }

    .eco-ad-slot p {
        font-size: 14px;
        opacity: .9;
    }

    .eco-ad-label {
        display: inline-block;
        padding: 5px 11px;
        border-radius: 20px;
        background: rgba(255,255,255,.15);
        color: #FFFFFF;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1px;
        text-transform: uppercase;
    }

    [data-testid="stMetric"] {
        padding: 12px;
        border-radius: 13px;
        background: var(--eco-surface-alt, #EDF3EC);
        border: 1px solid var(--eco-border, #DCE5DC);
    }

    [data-testid="stMetricLabel"] {
        font-size: 12px;
        font-weight: 650;
    }

    [data-testid="stMetricValue"] {
        font-weight: 800;
    }

    @media (max-width: 700px) {
        .eco-home-hero {
            padding: 23px 18px;
            border-radius: 17px;
        }

        .eco-preview-card {
            min-height: 145px;
            padding: 15px;
        }

        .eco-impact-panel {
            padding: 12px;
        }

        .eco-section-heading {
            font-size: 20px;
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


def _render_feature_card(
    title, description, icon, page, navigate_to, key
):
    st.markdown(
        f"""
        <div class="eco-preview-card">
            <div class="eco-feature-icon">{icon}</div>
            <h3>{html.escape(title)}</h3>
            <p>{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        f"Explore {title}",
        key=key,
        use_container_width=True
    ):
        _go_to_page(navigate_to, page)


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

    # -------------------------------------------------
    # HEADER
    # -------------------------------------------------

    st.markdown("""
    <div class="eco-home-hero">
        <h1>♻️ Welcome to EcoLoop</h1>
        <p>Turning everyday environmental action into
        measurable community impact.</p>
    </div>
    """, unsafe_allow_html=True)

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
                key="home_guest_register",
                use_container_width=True
            ):
                _go_to_page(navigate_to, "Register")

        with col2:
            if st.button(
                "Log In",
                key="home_guest_login",
                use_container_width=True
            ):
                _go_to_page(navigate_to, "Login")

        st.divider()
        st.subheader("About EcoLoop Node")

        st.write(
            "EcoLoop Node is a community-focused environmental "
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
        <div class="eco-home-hero">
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
    # ORIGINAL METRICS
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'Your EcoLoop Overview</h3>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="eco-impact-panel">',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Submissions", len(contributions))

    with col2:
        st.metric("Verified Waste", f"{verified_weight:.2f} kg")

    with col3:
        st.metric("Points Earned", total_points)

    with col4:
        st.metric("Pending Verification", pending_count)

    st.markdown("</div>", unsafe_allow_html=True)

    # -------------------------------------------------
    # EXISTING LEADERBOARD
    # -------------------------------------------------

    if callable(leaderboard_renderer):
        leaderboard_renderer()

    # -------------------------------------------------
    # ADVERTISEMENT
    # -------------------------------------------------

    _render_advertisement()

    # -------------------------------------------------
    # FEATURE CARDS
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">Explore EcoLoop</h3>',
        unsafe_allow_html=True
    )

    features = [
        (
            "EcoLoop Nodes",
            "Explore collection stations and environmental activity.",
            "♻️",
            "EcoLoop Nodes"
        ),
        (
            "Community",
            "Connect with members and environmental groups.",
            "🌍",
            "Community Groups"
        ),
        (
            "Explore & Learn",
            "Discover environmental learning materials.",
            "📚",
            "Explore & Learn"
        ),
        (
            "Challenges",
            "Take part in environmental challenges.",
            "🎯",
            "Challenges"
        ),
        (
            "Eco Quizzes",
            "Test your environmental knowledge.",
            "🧠",
            "Eco Quizzes"
        ),
        (
            "Action Gallery",
            "Discover environmental activities and contributions.",
            "📸",
            "Action Gallery"
        ),
        (
            "EcoLoop Market",
            "Explore materials and community listings.",
            "🛍️",
            "EcoLoop Market"
        )
    ]

    columns = st.columns(2)

    for index, feature in enumerate(features):
        title, description, icon, page = feature

        with columns[index % 2]:
            _render_feature_card(
                title,
                description,
                icon,
                page,
                navigate_to,
                f"home_feature_{index}"
            )

    # -------------------------------------------------
    # ADMIN ACCESS
    # -------------------------------------------------

    if callable(admin_check):
        try:
            if admin_check():
                st.markdown(
                    '<h3 class="eco-section-heading">'
                    'Administration</h3>',
                    unsafe_allow_html=True
                )

                if st.button(
                    "Open Admin Studio",
                    key="home_admin_studio",
                    use_container_width=True
                ):
                    _go_to_page(navigate_to, "Admin Studio")

        except Exception:
            pass

    # -------------------------------------------------
    # RECENT CONTRIBUTIONS
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'Your Recent Contributions</h3>',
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

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button(
            "♻️ Record Waste",
            key="home_quick_record_waste",
            use_container_width=True
        ):
            _go_to_page(navigate_to, "Record Waste")

    with col2:
        if st.button(
            "📊 View Impact",
            key="home_quick_view_impact",
            use_container_width=True
        ):
            _go_to_page(navigate_to, "Environmental Impact")

    with col3:
        if st.button(
            "🏆 Leaderboard",
            key="home_quick_leaderboard",
            use_container_width=True
        ):
            _go_to_page(navigate_to, "Leaderboard")

    # -------------------------------------------------
    # COMMUNITY MESSAGE
    # -------------------------------------------------

    st.divider()

    eco_card(
        "Every contribution counts",
        "Your verified environmental actions contribute "
        "to a wider community effort towards responsible "
        "waste management and environmental protection.",
        "🌱"
    )
