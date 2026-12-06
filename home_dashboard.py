
"""
EcoLoop — EcoPulse Home Dashboard
Responsive Tropical Energy + Ocean Depth design.
Preserves existing application functionality.
Includes live Ad Center integration.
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

# Theme-aware colours are inherited from the main
# application design system in streamlit_app.py.

LIGHT_BACKGROUND = "#BFD5AD"
CARD_BACKGROUND = "#FFFFFF"
TEXT_PRIMARY = "#172B20"
TEXT_MUTED = "#526A5A"
BORDER = "#C9DCC8"


# =====================================================
# DESIGN SYSTEM
# =====================================================

def _dashboard_styles():

    st.markdown("""
    <style>

    /* =================================================
       1. APPLICATION BACKGROUND
    ================================================= */

    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background: transparent !important;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 5rem;
        max-width: 1400px;
    }

    /* =================================================
       2. WELCOME BANNER
    ================================================= */

    .eco-pulse-hero {
        position: relative;
        overflow: hidden;
        padding: 32px;
        border-radius: 24px;
        margin: 8px 0 26px 0;
        color: #FFFFFF;

        background:
            radial-gradient(
                circle at 90% 10%,
                rgba(168, 217, 79, .22),
                transparent 35%
            ),
            linear-gradient(
                120deg,
                #123D2B 0%,
                #176B45 55%,
                #168C83 100%
            );

        box-shadow: 0 12px 30px rgba(18, 61, 43, .22);
    }

    .eco-pulse-hero h1,
    .eco-pulse-hero h2,
    .eco-pulse-hero p {
        color: #FFFFFF !important;
    }

    .eco-pulse-hero h1 {
        font-size: clamp(28px, 4vw, 40px);
        font-weight: 900;
        letter-spacing: -.8px;
        margin: 0 0 9px 0;
    }

    .eco-pulse-hero h2 {
        font-size: clamp(25px, 3vw, 34px);
        font-weight: 900;
        margin: 0 0 8px 0;
    }

    .eco-pulse-hero p {
        font-size: 16px;
        font-weight: 600;
        line-height: 1.6;
        opacity: .96;
        margin: 0;
    }

    .eco-hero-tag {
        display: inline-block;
        font-size: 12px;
        font-weight: 900;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        padding: 7px 12px;
        border-radius: 20px;
        margin-bottom: 13px;
        color: #FFFFFF;
        background: rgba(255,255,255,.17);
        border: 1px solid rgba(255,255,255,.2);
    }

    /* =================================================
       3. SECTION HEADINGS
    ================================================= */

    .eco-section-heading {
        color: var(--eco-heading, #176B45) !important;
        font-size: 25px;
        font-weight: 900;
        letter-spacing: -.5px;
        margin: 27px 0 14px 0;
    }

    .eco-section-subtitle {
        color: var(--eco-muted, #526A5A) !important;
        font-size: 15px;
        font-weight: 600;
        margin: -8px 0 17px 0;
    }

    /* =================================================
       4. HOME FEATURE CARDS
    ================================================= */

    .eco-section-card {
        min-height: 180px;
        padding: 21px;
        border-radius: 20px;
        margin-bottom: 9px;

        background: var(--eco-surface, #FFFFFF);
        color: var(--eco-text, #172B20);

        border: 1px solid var(--eco-border, #C9DCC8);
        box-shadow: var(--eco-card-shadow, 0 5px 18px rgba(18, 61, 43, .10));

        transition:
            transform .2s ease,
            box-shadow .2s ease,
            border-color .2s ease;
    }

    .eco-section-card:hover {
        transform: translateY(-3px);
        box-shadow: var(--eco-shadow-hover, 0 10px 28px rgba(18, 61, 43, .16));
        border-color: var(--eco-teal, #168C83);
    }

    .eco-section-icon {
        display: flex;
        width: 56px;
        height: 56px;
        border-radius: 17px;
        align-items: center;
        justify-content: center;
        color: #FFFFFF;
        font-size: 30px;
        margin-bottom: 14px;
    }

    .eco-section-card h3 {
        color: var(--eco-heading, #176B45) !important;
        font-size: 20px;
        font-weight: 900;
        margin: 0 0 8px 0;
    }

    .eco-section-card p {
        color: var(--eco-muted, #526A5A) !important;
        font-size: 14px;
        font-weight: 600;
        line-height: 1.5;
        margin: 0;
    }

    /* =================================================
       5. GENERAL BUTTONS
    ================================================= */

    div.stButton > button {
        border-radius: 13px;
        font-size: 15px;
        font-weight: 850;
        min-height: 48px;
        transition: all .2s ease;
    }

    div.stButton > button:hover {
        transform: translateY(-1px);
    }

    /* =================================================
       6. ADVERTISEMENT
    ================================================= */

    .eco-ad-slot {
        min-height: 190px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        padding: 36px;
        border-radius: 24px;
        margin: 27px 0;
        color: #FFFFFF;

        background:
            radial-gradient(
                circle at 90% 10%,
                rgba(168, 217, 79, .18),
                transparent 35%
            ),
            linear-gradient(
                120deg,
                #123D2B,
                #176B45 60%,
                #105E59
            );

        box-shadow: 0 9px 25px rgba(18, 61, 43, .18);
    }

    .eco-ad-slot h3,
    .eco-ad-slot p {
        color: #FFFFFF !important;
    }

    .eco-ad-slot h3 {
        font-size: clamp(23px, 3vw, 29px);
        font-weight: 900;
        margin: 15px 0 10px 0;
    }

    .eco-ad-slot p {
        font-size: 15px;
        font-weight: 600;
        line-height: 1.6;
        opacity: .96;
        margin: 0;
    }

    .eco-ad-label {
        display: inline-block;
        width: fit-content;
        padding: 7px 13px;
        border-radius: 20px;
        background: rgba(255,255,255,.16);
        color: #FFFFFF;
        font-size: 11px;
        font-weight: 900;
        letter-spacing: 1px;
        border: 1px solid rgba(255,255,255,.2);
    }

    .eco-ad-media {
        width: 100%;
        overflow: hidden;
        border-radius: 18px;
        margin-top: 18px;
    }

    .eco-ad-media img {
        width: 100%;
        height: auto;
        display: block;
        border-radius: 18px;
        object-fit: cover;
    }

    .eco-ad-description {
        font-size: 15px;
        line-height: 1.65;
        margin-top: 8px;
    }

    /* =================================================
       7. COMMUNITY LEADERBOARD PREVIEW
    ================================================= */

    .eco-leaderboard-slot {
        background: var(--eco-surface, #FFFFFF);
        border: 1px solid var(--eco-border, #C9DCC8);
        border-left: 6px solid #E34B91;
        border-radius: 18px;
        padding: 20px;
        margin: 22px 0;
        box-shadow: var(--eco-card-shadow, 0 5px 18px rgba(18, 61, 43, .10));
    }

    .eco-leaderboard-slot h3 {
        color: var(--eco-heading, #176B45) !important;
        font-size: 22px;
        font-weight: 900;
        margin: 0 0 7px 0;
    }

    .eco-leaderboard-slot p {
        color: var(--eco-muted, #526A5A) !important;
        font-size: 14px;
        font-weight: 650;
        margin: 0;
    }

    .eco-leaderboard-member {
        background: var(--eco-surface-alt, #E7F0E2);
        border: 1px solid var(--eco-border, #C9DCC8);
        border-radius: 14px;
        padding: 15px 12px;
        min-height: 125px;
        text-align: center;
        margin-top: 16px;
    }

    .eco-leaderboard-medal {
        font-size: 27px;
        margin-bottom: 5px;
    }

    .eco-leaderboard-rank {
        color: #A72C68;
        font-size: 12px;
        font-weight: 900;
        margin-bottom: 6px;
    }

    .eco-leaderboard-name {
        color: var(--eco-text, #172B20) !important;
        font-size: 14px;
        font-weight: 900;
        overflow-wrap: anywhere;
    }

    .eco-leaderboard-points {
        color: #A72C68;
        font-size: 13px;
        font-weight: 800;
        margin-top: 7px;
    }

    /* =================================================
       8. GENERAL DASHBOARD PANELS
    ================================================= */

    .eco-dashboard-panel {
        background: var(--eco-surface, #FFFFFF);
        border: 1px solid var(--eco-border, #C9DCC8);
        border-radius: 18px;
        padding: 19px;
        box-shadow: var(--eco-card-shadow, 0 4px 16px rgba(18, 61, 43, .08));
        margin-bottom: 16px;
    }

    /* =================================================
       9. ECOLOOP OVERVIEW PANEL
    ================================================= */

    .st-key-ecopulse_overview_panel {
        background:
            linear-gradient(
                125deg,
                #2478C1,
                #3188D8 65%,
                #168CBB
            ) !important;

        padding: 24px !important;
        border-radius: 22px !important;
        margin: 20px 0 28px 0 !important;
        box-shadow: 0 8px 22px rgba(49, 136, 216, .22) !important;
    }

    .st-key-ecopulse_overview_panel,
    .st-key-ecopulse_overview_panel * {
        color: #FFFFFF !important;
    }

    .st-key-ecopulse_overview_panel [data-testid="stMetric"] {
        background-color: rgba(255,255,255,.16) !important;
        border: 1px solid rgba(255,255,255,.35) !important;
        border-radius: 15px !important;
        padding: 15px !important;
    }

    .st-key-ecopulse_overview_panel [data-testid="stMetricLabel"],
    .st-key-ecopulse_overview_panel [data-testid="stMetricValue"],
    .st-key-ecopulse_overview_panel [data-testid="stMetricDelta"] {
        color: #FFFFFF !important;
        font-weight: 900 !important;
    }

    /* =================================================
       10. RECENT CONTRIBUTIONS PANEL
    ================================================= */

    .st-key-ecopulse_recent_panel {
        background: linear-gradient(
            125deg,
            #6740BE,
            #7544D8
        );

        padding: 24px;
        border-radius: 22px;
        margin: 20px 0 28px 0;
        box-shadow: 0 8px 22px rgba(117, 68, 216, .17);
    }

    .st-key-ecopulse_recent_panel h3,
    .st-key-ecopulse_recent_panel p {
        color: #FFFFFF !important;
    }

    .st-key-ecopulse_recent_panel [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
    }

    .st-key-ecopulse_recent_panel [data-testid="stAlert"] {
        background: rgba(255,255,255,.96);
        border-radius: 12px;
    }

    /* =================================================
       11. EVERY CONTRIBUTION COUNTS PANEL
    ================================================= */

    .eco-every-contribution {
        background:
            radial-gradient(
                circle at 90% 10%,
                rgba(168, 217, 79, .23),
                transparent 35%
            ),
            linear-gradient(
                120deg,
                #176B45,
                #16864B 60%,
                #168C83
            );

        color: #FFFFFF;
        padding: 27px;
        border-radius: 22px;
        margin: 24px 0 12px 0;
        box-shadow: 0 8px 22px rgba(22, 134, 75, .20);
    }

    .eco-every-contribution h3,
    .eco-every-contribution p {
        color: #FFFFFF !important;
    }

    .eco-every-contribution h3 {
        font-size: 23px;
        font-weight: 900;
        margin: 0 0 9px 0;
    }

    .eco-every-contribution p {
        font-size: 15px;
        font-weight: 600;
        line-height: 1.65;
        margin: 0;
        opacity: .97;
    }

    .eco-every-contribution-icon {
        font-size: 35px;
        margin-bottom: 10px;
    }

    /* =================================================
       12. ECOLOOP ASSISTANT SHORTCUT
    ================================================= */

    .st-key-ecopulse_assistant_shortcut {
        background:
            linear-gradient(
                125deg,
                #117F7C,
                #159E9A
            ) !important;

        padding: 21px !important;
        border-radius: 20px !important;
        margin: 24px 0 !important;
        box-shadow: 0 7px 20px rgba(21, 158, 154, .22) !important;
    }

    .st-key-ecopulse_assistant_shortcut h3,
    .st-key-ecopulse_assistant_shortcut p {
        color: #FFFFFF !important;
    }

    .st-key-ecopulse_assistant_shortcut div[data-testid="stButton"] button {
        background-color: #0B6866 !important;
        color: #FFFFFF !important;
        border: 2px solid #FFFFFF !important;
        border-radius: 13px !important;
        font-size: 15px !important;
        font-weight: 900 !important;
        min-height: 50px !important;
    }

    .st-key-ecopulse_assistant_shortcut div[data-testid="stButton"] button p {
        color: #FFFFFF !important;
        font-weight: 900 !important;
    }

    .st-key-ecopulse_assistant_shortcut div[data-testid="stButton"] button:hover {
        background-color: #084F4D !important;
        border-color: #FFFFFF !important;
    }

    /* =================================================
       13. QUICK ACTION BUTTONS
    ================================================= */

    .st-key-ecopulse_action_record div[data-testid="stButton"] button {
        background: #16864B !important;
        color: #FFFFFF !important;
        border: 1px solid #16864B !important;
    }

    .st-key-ecopulse_action_impact div[data-testid="stButton"] button {
        background: #7544D8 !important;
        color: #FFFFFF !important;
        border: 1px solid #7544D8 !important;
    }

    .st-key-ecopulse_action_leaderboard div[data-testid="stButton"] button {
        background: #3188D8 !important;
        color: #FFFFFF !important;
        border: 1px solid #3188D8 !important;
    }

    .st-key-ecopulse_action_record div[data-testid="stButton"] button:hover,
    .st-key-ecopulse_action_impact div[data-testid="stButton"] button:hover,
    .st-key-ecopulse_action_leaderboard div[data-testid="stButton"] button:hover {
        filter: brightness(.92);
    }

    /* =================================================
       14. MOBILE
    ================================================= */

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
            font-size: 22px;
        }

        .eco-section-card {
            min-height: 180px;
            padding: 16px;
            border-radius: 17px;
        }

        .eco-section-icon {
            width: 50px;
            height: 50px;
            font-size: 27px;
        }

        .eco-section-card h3 {
            font-size: 18px;
        }

        .eco-section-card p {
            font-size: 13px;
        }

        .eco-dashboard-panel {
            padding: 14px;
        }

        .eco-ad-slot {
            min-height: 170px;
            padding: 25px 20px;
            border-radius: 19px;
        }

        .eco-ad-slot h3 {
            font-size: 23px;
        }

        .st-key-ecopulse_overview_panel,
        .st-key-ecopulse_recent_panel {
            padding: 16px !important;
            border-radius: 18px !important;
        }

        .st-key-ecopulse_overview_panel [data-testid="stMetric"] {
            padding: 10px !important;
        }

        .eco-every-contribution {
            padding: 21px;
            border-radius: 18px;
        }

        .st-key-ecopulse_assistant_shortcut {
            padding: 17px !important;
        }

        .eco-leaderboard-member {
            padding: 12px 7px;
        }

        .eco-leaderboard-name {
            font-size: 12px;
        }

        .eco-leaderboard-points {
            font-size: 11px;
        }
    }

    /* =================================================
       15. REDUCED MOTION
    ================================================= */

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


# =====================================================
# HELPERS
# =====================================================

def _safe_name(value):
    return html.escape(str(value or "EcoLoop Member"))


def _go_to_page(navigate_to, page):
    navigate_to(page)
    st.rerun()


def _go_to_home_destination(navigate_to, page):
    """
    Open a standalone destination from Home and retain
    Home as its return destination.
    """

    st.session_state["navigation_parent"] = "Home"
    st.session_state.pop("main_category", None)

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


# =====================================================
# AD CENTER INTEGRATION
# =====================================================

def _render_advertisement(supabase, user_id, navigate_to):
    """
    Load and display the current Home advertisement.

    Uses ad_center.py as the central advertisement API.
    """

    # Keep dismissal limited to the current Streamlit session.
    dismissed_ads = st.session_state.setdefault(
        "ecoloop_dismissed_home_ads",
        set()
    )

    # Load the central advertisement API.
    try:
        import ad_center as ad_api
    except Exception:
        _render_advertise_with_ecoloop(navigate_to)
        return

    # Load an eligible Home advertisement.
    try:
        result = ad_api.get_home_advertisement(
            supabase,
            user_id
        )
    except Exception:
        _render_advertise_with_ecoloop(navigate_to)
        return

    if not isinstance(result, dict):
        _render_advertise_with_ecoloop(navigate_to)
        return

    # No eligible advert: display the EcoLoop fallback.
    if result.get("type") != "advertisement":
        _render_advertise_with_ecoloop(navigate_to)
        return

    advertisement = result.get("advertisement") or {}

    if not isinstance(advertisement, dict):
        _render_advertise_with_ecoloop(navigate_to)
        return

    advertisement_id = advertisement.get("id")

    if not advertisement_id:
        _render_advertise_with_ecoloop(navigate_to)
        return

    # Do not show an advert dismissed during this session.
    if str(advertisement_id) in dismissed_ads:
        return

    # Read the API's mapped advertisement fields.
    headline = (
        advertisement.get("headline")
        or advertisement.get("title")
        or "Featured EcoLoop Promotion"
    )

    description = (
        advertisement.get("description")
        or advertisement.get("message")
        or ""
    )

    label = (
        advertisement.get("promotion_label")
        or advertisement.get("label")
        or "ADVERTISEMENT"
    )

    creative_format = str(
        advertisement.get("creative_format")
        or advertisement.get("format")
        or "image"
    ).lower()

    media_url = advertisement.get("media_url")

    destination_url = advertisement.get("destination_url")

    # Record one impression per advertisement per session.
    # The API requires a signed-in user for impression recording.
    if user_id:
        impression_key = (
            f"ecoloop_home_impression_{user_id}_{advertisement_id}"
        )

        if not st.session_state.get(impression_key):

            try:
                ad_api.record_ad_impression(
                    supabase,
                    advertisement_id,
                    user_id,
                    "home"
                )

                st.session_state[impression_key] = True

            except Exception:
                # An impression failure must not prevent
                # the advertisement from being displayed.
                pass

    # Advertisement container.
    st.markdown(
        f"""
        <div class="eco-ad-slot">
            <span class="eco-ad-label">
                {html.escape(str(label).upper())}
            </span>

            <h3>{html.escape(str(headline))}</h3>

            <div class="eco-ad-description">
                {html.escape(str(description))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Display image or video media.
    if media_url:

        try:
            if creative_format == "video":
                st.video(media_url)

            else:
                st.image(
                    media_url,
                    use_container_width=True
                )

        except Exception:
            st.info(
                "This advertisement's media is temporarily unavailable."
            )

    # Advertiser destination.
    if destination_url:

        try:
            st.link_button(
                "Visit Advertiser →",
                destination_url,
                use_container_width=True
            )
        except Exception:
            st.caption(
                "The advertiser's destination is temporarily unavailable."
            )

    # Dismiss and report controls.
    control_columns = st.columns([1, 1])

    with control_columns[0]:

        if st.button(
            "✕ Dismiss",
            key=f"ecoloop_dismiss_ad_{advertisement_id}",
            use_container_width=True
        ):

            dismissed_ads.add(str(advertisement_id))

            st.session_state[
                "ecoloop_dismissed_home_ads"
            ] = dismissed_ads

            st.rerun()

    with control_columns[1]:

        if user_id:

            with st.popover(
                "Report advertisement",
                use_container_width=True
            ):

                st.caption(
                    "Let us know why this advertisement should be reviewed."
                )

                report_reasons = {
                    "Inappropriate content": "inappropriate",
                    "Misleading information": "misleading",
                    "Broken destination": "broken_destination",
                    "Copyright concern": "copyright_concern",
                    "Spam": "spam",
                    "Other": "other",
                }

                selected_reason = st.selectbox(
                    "Reason",
                    options=list(report_reasons.keys()),
                    key=f"ecoloop_ad_report_reason_{advertisement_id}"
                )

                if st.button(
                    "Submit Report",
                    key=f"ecoloop_submit_ad_report_{advertisement_id}",
                    use_container_width=True
                ):

                    try:
                        ad_api.report_advertisement(
                            supabase,
                            user_id,
                            advertisement_id,
                            report_reasons[selected_reason]
                        )

                        st.success(
                            "Thank you. Your report has been submitted for review."
                        )

                    except Exception:
                        st.error(
                            "Your report could not be submitted. Please try again later."
                        )

        else:
            st.caption("Sign in to report this advertisement.")


def _render_advertise_with_ecoloop(navigate_to):
    """
    Display the Home fallback when no eligible advertisement
    is available.
    """

    st.markdown("""
    <div class="eco-ad-slot">
        <span class="eco-ad-label">ADVERTISE WITH ECOLOOP</span>

        <h3>Have something worth sharing?</h3>

        <p>
            Promote your business, music, creative work,
            product, event or campaign through EcoLoop.
        </p>
    </div>
    """, unsafe_allow_html=True)

    if st.button(
        "Ask EcoLoop Assistant →",
        key="ecoloop_home_advertising_enquiry",
        use_container_width=True
    ):

        _go_to_home_destination(
            navigate_to,
            "EcoLoop Assistant"
        )


# =====================================================
# COMMUNITY LEADERBOARD
# =====================================================

def _render_leaderboard_slot(supabase, navigate_to):

    st.markdown("""
    <div class="eco-leaderboard-slot">
        <h3>🏆 Community Leaderboard</h3>
        <p>Celebrating members making an impact across EcoLoop.</p>
    """, unsafe_allow_html=True)

    if not supabase:

        st.info(
            "Leaderboard rankings are temporarily unavailable."
        )

    else:

        try:

            response = (
                supabase
                .table("individual_leaderboard")
                .select(
                    "universal_rank, full_name, total_points"
                )
                .order("universal_rank")
                .limit(3)
                .execute()
            )

            individuals = response.data or []

            if individuals:

                medals = {
                    1: "🥇",
                    2: "🥈",
                    3: "🥉"
                }

                columns = st.columns(3)

                for index, member in enumerate(individuals[:3]):

                    rank = member.get("universal_rank")

                    try:
                        rank_number = int(rank)
                    except (ValueError, TypeError):
                        rank_number = index + 1

                    medal = medals.get(rank_number, "🏅")

                    name = _safe_name(
                        member.get("full_name")
                    )

                    try:
                        points = int(
                            member.get("total_points") or 0
                        )

                        points_display = f"{points:,}"

                    except (ValueError, TypeError):

                        points_display = html.escape(
                            str(member.get("total_points") or 0)
                        )

                    with columns[index]:

                        st.markdown(
                            f"""
                            <div class="eco-leaderboard-member">

                                <div class="eco-leaderboard-medal">
                                    {medal}
                                </div>

                                <div class="eco-leaderboard-rank">
                                    RANK {html.escape(str(rank))}
                                </div>

                                <div class="eco-leaderboard-name">
                                    {name}
                                </div>

                                <div class="eco-leaderboard-points">
                                    {points_display} Points
                                </div>

                            </div>
                            """,
                            unsafe_allow_html=True
                        )

            else:

                st.info(
                    "Individual rankings will appear here "
                    "as members earn universal points."
                )

        except Exception:

            st.warning(
                "The community leaderboard could not be loaded right now."
            )

    st.markdown("</div>", unsafe_allow_html=True)

    if st.button(
        "View Full Leaderboard →",
        key="ecopulse_home_full_leaderboard",
        use_container_width=True
    ):

        _go_to_home_destination(
            navigate_to,
            "Leaderboard"
        )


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
    # 1. WELCOME TO ECOLOOP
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
    # 2. LIVE AD CENTER ADVERTISEMENT
    # -------------------------------------------------

    user_id = st.session_state.get("user_id")

    _render_advertisement(
        supabase=supabase,
        user_id=user_id,
        navigate_to=navigate_to
    )

    # -------------------------------------------------
    # 3. LIVE COMMUNITY LEADERBOARD PREVIEW
    # -------------------------------------------------

    _render_leaderboard_slot(
        supabase=supabase,
        navigate_to=navigate_to
    )

    # -------------------------------------------------
    # 4. GUEST VIEW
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

                _go_to_page(
                    navigate_to,
                    "Register"
                )

        with col2:

            if st.button(
                "Log In",
                key="ecopulse_guest_login",
                use_container_width=True
            ):

                _go_to_page(
                    navigate_to,
                    "Login"
                )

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
    # 5. WELCOME BACK
    # -------------------------------------------------

    profile = st.session_state.get("profile") or {}

    user = st.session_state.get("user")

    metadata = getattr(
        user,
        "user_metadata",
        None
    ) or {}

    display_name = (
        profile.get("full_name")
        or metadata.get("full_name")
        or "EcoLoop Member"
    )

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
    # 6. LOAD CONTRIBUTIONS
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
    # 7. USER POINTS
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
    # 8. ECOLOOP OVERVIEW — BLUE PANEL
    # -------------------------------------------------

    with st.container(key="ecopulse_overview_panel"):

        st.markdown(
            '<h3 style="color:#FFFFFF !important; font-size:27px; '
            'font-weight:900; margin:0 0 7px 0;">'
            'EcoLoop Overview</h3>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<p style="color:#FFFFFF !important; font-size:14px; '
            'font-weight:600; margin:0 0 20px 0;">'
            'A snapshot of your environmental contributions and progress.'
            '</p>',
            unsafe_allow_html=True
        )

        overview_columns = st.columns(4)

        with overview_columns[0]:

            st.metric(
                "Total Contributions",
                len(contributions)
            )

        with overview_columns[1]:

            st.metric(
                "Verified Waste",
                f"{verified_weight:.1f} kg"
            )

        with overview_columns[2]:

            st.metric(
                "Pending Contributions",
                pending_count
            )

        with overview_columns[3]:

            st.metric(
                "Universal Points",
                f"{int(total_points or 0):,}"
            )

    # -------------------------------------------------
    # 9. RECENT CONTRIBUTIONS — PURPLE PANEL
    # -------------------------------------------------

    with st.container(key="ecopulse_recent_panel"):

        st.markdown(
            '<h3 style="color:#FFFFFF; font-size:25px; '
            'font-weight:900; margin:0 0 7px 0;">'
            'Recent Contributions</h3>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<p style="color:#FFFFFF; font-size:14px; '
            'font-weight:600; margin:0 0 17px 0;">'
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
    # 10. QUICK ACTIONS
    # -------------------------------------------------

    st.markdown(
        '<h3 class="eco-section-heading">Quick Actions</h3>',
        unsafe_allow_html=True
    )

    action_columns = st.columns(3)

    with action_columns[0]:

        with st.container(key="ecopulse_action_record"):

            if st.button(
                "♻️ Record Waste",
                key="ecopulse_quick_record_waste",
                use_container_width=True
            ):

                _go_to_home_destination(
                    navigate_to,
                    "Record Waste"
                )

    with action_columns[1]:

        with st.container(key="ecopulse_action_impact"):

            if st.button(
                "📊 View Impact",
                key="ecopulse_quick_view_impact",
                use_container_width=True
            ):

                _go_to_home_destination(
                    navigate_to,
                    "Environmental Impact"
                )

    with action_columns[2]:

        with st.container(key="ecopulse_action_leaderboard"):

            if st.button(
                "🏆 Leaderboard",
                key="ecopulse_quick_leaderboard",
                use_container_width=True
            ):

                _go_to_home_destination(
                    navigate_to,
                    "Leaderboard"
                )

    # -------------------------------------------------
    # 11. ECOLOOP ASSISTANT SHORTCUT
    # -------------------------------------------------

    with st.container(key="ecopulse_assistant_shortcut"):

        st.markdown(
            '<h3 style="color:#FFFFFF !important; font-size:23px; '
            'font-weight:900; margin:0 0 7px 0;">'
            '🤖 EcoLoop Assistant</h3>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<p style="color:#FFFFFF !important; font-size:14px; '
            'font-weight:600; margin:0 0 15px 0;">'
            'Get help exploring EcoLoop and understanding environmental action.'
            '</p>',
            unsafe_allow_html=True
        )

        if st.button(
            "Open EcoLoop Assistant →",
            key="ecopulse_open_assistant",
            use_container_width=True
        ):

            _go_to_home_destination(
                navigate_to,
                "EcoLoop Assistant"
            )

    # -------------------------------------------------
    # 12. EVERY CONTRIBUTION COUNTS — GREEN PANEL
    # -------------------------------------------------

    st.markdown("""
    <div class="eco-every-contribution">
        <div class="eco-every-contribution-icon">🌱</div>

        <h3>Every contribution counts</h3>

        <p>
            Your verified environmental actions contribute
            to a wider community effort towards responsible
            waste management and environmental protection.
        </p>
    </div>
    """, unsafe_allow_html=True)
