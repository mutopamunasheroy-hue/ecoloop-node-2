
"""
EcoLoop Node — Home Dashboard
Modern presentation using existing application data and navigation.
"""

import html
from datetime import date, datetime

import pandas as pd
import streamlit as st


def _safe_name(value):
    return html.escape(str(value or "EcoLoop Member"))


def _parse_datetime(value):
    if not value:
        return None

    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )
    except (TypeError, ValueError):
        return None


def _go_to_page(navigate_to, page):
    navigate_to(page)
    st.rerun()


def _render_feature_card(
    title,
    description,
    icon,
    page,
    navigate_to,
    key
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
        f"Open {title}",
        key=key,
        use_container_width=True
    ):
        _go_to_page(navigate_to, page)


def _render_advertisement():
    st.markdown(
        """
        <div class="eco-ad-slot">
            <div class="eco-ad-label">Advertisement</div>
            <h3>Discover opportunities with EcoLoop</h3>
            <p>
                This space is reserved for featured partner
                campaigns and relevant community promotions.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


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
    """
    Render the EcoLoop Node Home dashboard.

    get_user_points:
        Existing points function imported by streamlit_app.py.

    leaderboard_renderer:
        Optional callable containing the existing Home leaderboard
        rendering code. It must be the existing Home renderer,
        not a replacement leaderboard.
    """

    # -------------------------------------------------
    # HOME HEADER
    # -------------------------------------------------

    st.markdown(
        """
        <div class="eco-home-hero">
            <h1>♻️ Welcome to EcoLoop</h1>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write(app_tagline)

    if not supabase:
        st.warning(
            "The database connection is currently unavailable. "
            "Some dashboard information may not load."
        )

    # -------------------------------------------------
    # GUEST DASHBOARD
    # -------------------------------------------------

    if not is_logged_in():

        st.subheader("Small actions. Measurable impact.")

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

        st.subheader("Get started")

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
    # MEMBER INFORMATION
    # -------------------------------------------------

    profile = st.session_state.get("profile") or {}
    user = st.session_state.get("user")
    user_metadata = getattr(user, "user_metadata", None) or {}

    display_name = (
        profile.get("full_name")
        or user_metadata.get("full_name")
        or "EcoLoop Member"
    )

    user_id = st.session_state.get("user_id")

    st.markdown(
        f"""
        <div class="eco-home-hero">
            <h2>Welcome back, {_safe_name(display_name)}!</h2>
            <p>Here is an overview of your EcoLoop activity.</p>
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
    monthly_verified = []
    monthly_weight = 0.0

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

            today = date.today()

            for item in verified:
                submitted = _parse_datetime(
                    item.get("submitted_at")
                )

                if submitted and (
                    submitted.year == today.year
                    and submitted.month == today.month
                ):
                    monthly_verified.append(item)

                    monthly_weight += float(
                        item.get("weight") or 0
                    )

        except Exception:
            st.warning(
                "Your contribution summary could not be loaded."
            )

    # -------------------------------------------------
    # EXISTING UNIFIED POINTS SYSTEM
    # -------------------------------------------------

    total_points = 0

    if supabase and user_id:
        try:
            total_points = get_user_points(
                supabase,
                user_id
            )
        except Exception:
            total_points = 0

    # -------------------------------------------------
    # MONTHLY IMPACT
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'Your Impact This Month</h3>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="eco-impact-panel">',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Verified Contributions",
            len(monthly_verified)
        )

    with col2:
        st.metric(
            "Waste Recycled",
            f"{monthly_weight:.2f} kg"
        )

    with col3:
        st.metric(
            "Total Points",
            total_points
        )

    st.markdown("</div>", unsafe_allow_html=True)

    # -------------------------------------------------
    # OVERALL CONTRIBUTION SUMMARY
    # -------------------------------------------------

    with st.expander("View your overall contribution summary"):

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Total Submissions",
                len(contributions)
            )

        with col2:
            st.metric(
                "Verified Waste",
                f"{verified_weight:.2f} kg"
            )

        with col3:
            st.metric(
                "Pending Verification",
                pending_count
            )

    # -------------------------------------------------
    # EXISTING HOME LEADERBOARD
    # -------------------------------------------------

    # This calls the existing Home leaderboard renderer
    # without creating a new leaderboard.
    if callable(leaderboard_renderer):
        leaderboard_renderer()

    # -------------------------------------------------
    # ADVERTISEMENT
    # -------------------------------------------------

    _render_advertisement()

    # -------------------------------------------------
    # EXPLORE ECOLOOP
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'Explore EcoLoop</h3>',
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
        ),
        (
            "EcoLoop Assistant",
            "Get help with environmental questions and EcoLoop.",
            "🤖",
            "EcoLoop Assistant"
        ),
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
                    _go_to_page(
                        navigate_to,
                        "Admin Studio"
                    )

        except Exception:
            pass

    # -------------------------------------------------
    # ECOLOOP ASSISTANT
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">'
        'EcoLoop Assistant</h3>',
        unsafe_allow_html=True
    )

    st.write(
        "Need help with recycling, waste management, "
        "environmental questions or using EcoLoop Node? "
        "Ask your EcoLoop Assistant."
    )

    if st.button(
        "Open EcoLoop Assistant",
        key="home_open_ai_assistant",
        use_container_width=True
    ):
        _go_to_page(
            navigate_to,
            "EcoLoop Assistant"
        )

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
                "Material": item.get(
                    "material_type",
                    "Unknown"
                ),
                "Weight (kg)": item.get("weight", 0),
                "Status": str(
                    item.get(
                        "verification_status",
                        "Unknown"
                    )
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
        '<h3 class="eco-section-heading">'
        'Quick Actions</h3>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button(
            "♻️ Record Waste",
            key="home_quick_record_waste",
            use_container_width=True
        ):
            _go_to_page(
                navigate_to,
                "Record Waste"
            )

    with col2:
        if st.button(
            "📊 View Impact",
            key="home_quick_view_impact",
            use_container_width=True
        ):
            _go_to_page(
                navigate_to,
                "Environmental Impact"
            )

    with col3:
        if st.button(
            "🏆 Leaderboard",
            key="home_quick_leaderboard",
            use_container_width=True
        ):
            _go_to_page(
                navigate_to,
                "Leaderboard"
            )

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
