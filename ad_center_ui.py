
# ============================================================
# ECOLOOP — AD CENTER USER INTERFACE
# File: ad_center_ui.py
# ============================================================

import streamlit as st
from datetime import date, datetime, time, timedelta, timezone

import ad_center as api


# ============================================================
# CONFIGURATION AND PERMISSIONS
# ============================================================

def _get_primary_admin_id():
    try:
        return str(
            st.secrets.get("PRIMARY_SUPER_ADMIN_ID", "")
        ).strip()
    except Exception:
        return ""


def _is_primary_admin(user_id, role):
    if role != api.ROLE_SUPER_ADMIN:
        return False

    primary_id = _get_primary_admin_id()
    return bool(primary_id and str(user_id) == primary_id)


def _actor(user_id, profile):
    profile = profile or {}

    return {
        "id": str(user_id or profile.get("id") or ""),
        "role": str(profile.get("role") or "").lower().strip(),
    }


def _show_error(message):
    st.error(str(message))


def _show_success(message):
    st.success(str(message))


def _safe_call(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)

    except api.AdCenterError as exc:
        _show_error(exc)
        return None

    except Exception as exc:
        _show_error(f"Something went wrong: {exc}")
        return None


def _format_date(value):
    if not value:
        return "Not specified"

    try:
        parsed = api.parse_datetime(value)
        return parsed.strftime("%d %b %Y, %H:%M UTC")
    except Exception:
        return str(value)


def _status_label(value):
    return str(value or "unknown").replace("_", " ").title()


# ============================================================
# ADVERTISEMENT DISPLAY
# ============================================================

def _display_advertisement(
    advertisement,
    show_controls=False,
    client=None,
    actor=None,
    primary_admin=False,
):

    ad_id = advertisement.get("id")
    label = advertisement.get(
        "promotion_label",
        "ADVERTISEMENT"
    )
    creative_format = advertisement.get(
        "creative_format",
        "image"
    )
    status = advertisement.get("status", "unknown")
    approval = advertisement.get(
        "approval_status",
        "unknown"
    )
    media_url = advertisement.get("media_url")
    placements = advertisement.get("placements") or []

    with st.expander(
        f"{label} · {_status_label(status)} · {str(ad_id)[:8]}",
        expanded=False
    ):

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Format**")
            st.write(_status_label(creative_format))

            st.write("**Approval**")
            st.write(_status_label(approval))

            st.write("**Status**")
            st.write(_status_label(status))

        with col2:
            st.write("**Placements**")
            st.write(
                ", ".join(
                    item.replace("_", " ").title()
                    for item in placements
                ) or "None"
            )

            st.write("**Starts**")
            st.write(_format_date(
                advertisement.get("starts_at")
            ))

            st.write("**Ends**")
            st.write(_format_date(
                advertisement.get("ends_at")
            ))

        if media_url:

            st.write("**Advertisement preview**")

            if creative_format == "video":
                st.video(media_url)
            else:
                st.image(
                    media_url,
                    use_container_width=True
                )

            st.markdown(f"[Open media]({media_url})")

        if advertisement.get("destination_url"):
            st.markdown(
                "[Open advertisement destination]"
                f"({advertisement['destination_url']})"
            )

        if advertisement.get("rejection_reason"):
            st.warning(
                f"Rejection reason: "
                f"{advertisement['rejection_reason']}"
            )

        if not (show_controls and client and actor):
            return

        st.divider()

        # PRIMARY ADMIN APPROVAL CONTROLS

        if primary_admin and approval == "pending":

            reason = st.text_input(
                "Rejection reason",
                key=f"reject_reason_{ad_id}"
            )

            col_a, col_b = st.columns(2)

            with col_a:

                if st.button(
                    "Approve advertisement",
                    key=f"approve_{ad_id}",
                    use_container_width=True
                ):

                    result = _safe_call(
                        api.approve_advertisement,
                        client,
                        actor,
                        ad_id
                    )

                    if result:
                        _show_success(
                            "Advertisement approved."
                        )
                        st.rerun()

            with col_b:

                if st.button(
                    "Reject advertisement",
                    key=f"reject_{ad_id}",
                    use_container_width=True
                ):

                    result = _safe_call(
                        api.reject_advertisement,
                        client,
                        actor,
                        ad_id,
                        reason or (
                            "Does not meet advertising requirements."
                        )
                    )

                    if result:
                        _show_success(
                            "Advertisement rejected."
                        )
                        st.rerun()

        # ARCHIVING

        if status != "archived":

            if st.button(
                "Archive advertisement",
                key=f"archive_{ad_id}",
                use_container_width=True
            ):

                result = _safe_call(
                    api.archive_advertisement,
                    client,
                    actor,
                    ad_id
                )

                if result:
                    _show_success(
                        "Advertisement archived."
                    )
                    st.rerun()

        # PERMANENT DELETION

        if primary_admin:

            st.divider()

            st.warning(
                "Permanent deletion cannot be undone."
            )

            confirm_delete = st.checkbox(
                "I confirm that I want to permanently delete this advertisement.",
                key=f"confirm_delete_{ad_id}"
            )

            if st.button(
                "Permanently delete advertisement",
                key=f"delete_{ad_id}",
                disabled=not confirm_delete,
                use_container_width=True
            ):

                result = _safe_call(
                    api.delete_advertisement,
                    client,
                    actor,
                    ad_id
                )

                if result:
                    _show_success(
                        "Advertisement permanently deleted."
                    )
                    st.rerun()

        # ANALYTICS

        if primary_admin:

            analytics = _safe_call(
                api.get_advertisement_analytics,
                client,
                actor,
                ad_id
            )

            if analytics:

                st.divider()
                st.write("**Advertisement performance**")

                m1, m2, m3, m4 = st.columns(4)

                m1.metric(
                    "Impressions",
                    analytics["impressions"]
                )

                m2.metric(
                    "Clicks",
                    analytics["clicks"]
                )

                m3.metric(
                    "Reports",
                    analytics["reports"]
                )

                m4.metric(
                    "Click rate",
                    f"{analytics['click_through_rate']}%"
                )


# ============================================================
# OVERVIEW
# ============================================================

def _render_overview(client, actor, primary_admin):

    st.subheader("Advertising overview")

    if primary_admin:

        overview = _safe_call(
            api.get_ad_center_overview,
            client,
            actor
        )

        if overview:

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Total advertisements",
                overview["total_advertisements"]
            )

            c2.metric(
                "Pending approvals",
                overview["pending_approvals"]
            )

            c3.metric(
                "Active advertisements",
                overview["active_advertisements"]
            )

            c4, c5 = st.columns(2)

            c4.metric(
                "Paused advertisements",
                overview["paused_advertisements"]
            )

            c5.metric(
                "Archived advertisements",
                overview["archived_advertisements"]
            )

    else:

        advertisements = _safe_call(
            api.list_advertisements,
            client,
            actor
        )

        if advertisements is not None:

            total = len(advertisements)

            pending = sum(
                1 for ad in advertisements
                if ad.get("approval_status") == "pending"
            )

            active = sum(
                1 for ad in advertisements
                if ad.get("status") == "active"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric("Your advertisements", total)
            c2.metric("Awaiting approval", pending)
            c3.metric("Active", active)

    st.divider()

    st.write("### Available advertising placements")

    placements = api.get_available_placements()

    cols = st.columns(2)

    for index, placement in enumerate(placements):

        with cols[index % 2]:
            st.info(placement["name"])

    st.caption(
        "Advertisements can be assigned to available placements."
    )


# ============================================================
# CREATE ADVERTISEMENT
# ============================================================

def _render_create_advertisement(client, actor):

    st.subheader("Create an advertisement")

    st.write(
        "Submit an image or video advertisement for placement "
        "across selected EcoLoop sections."
    )

    placement_labels = {
        "home": "Home",
        "community": "Community",
        "learn_grow": "Learn & Grow",
        "ecoloop_market": "EcoLoop Market"
    }

    with st.form("create_advertisement_form"):

        promotion_label = st.selectbox(
            "Advertisement label",
            [
                "SPONSORED",
                "ADVERTISEMENT",
                "CAMPAIGN"
            ]
        )

        uploaded_file = st.file_uploader(
            "Upload advertisement image or video",
            type=[
                "jpg",
                "jpeg",
                "png",
                "webp",
                "gif",
                "mp4",
                "webm",
                "mov"
            ]
        )

        selected_placements = st.multiselect(
            "Where should this advertisement appear?",
            options=list(placement_labels.keys()),
            format_func=lambda value: placement_labels.get(
                value,
                value
            ),
            max_selections=3
        )

        st.divider()

        st.write("### Advertisement destination")

        destination_type = st.selectbox(
            "Destination type",
            [
                "website",
                "whatsapp",
                "telephone",
                "tiktok",
                "youtube",
                "x",
                "other",
                "group_invite",
                "app_download"
            ],
            format_func=lambda value: value.replace(
                "_",
                " "
            ).title()
        )

        destination_url = st.text_input(
            "Destination link or telephone number",
            placeholder="https://..."
        )

        st.divider()

        st.write("### Campaign period")

        start_col, end_col = st.columns(2)

        with start_col:

            start_date = st.date_input(
                "Start date",
                value=date.today()
            )

            start_time = st.time_input(
                "Start time (UTC)",
                value=time(9, 0)
            )

        with end_col:

            end_date = st.date_input(
                "End date",
                value=date.today() + timedelta(days=7)
            )

            end_time = st.time_input(
                "End time (UTC)",
                value=time(17, 0)
            )

        video_duration = None

        if uploaded_file and uploaded_file.type.startswith("video/"):

            video_duration = st.number_input(
                "Video duration in seconds",
                min_value=1,
                max_value=30,
                value=15,
                step=1
            )

            st.caption(
                "Video advertisements can be up to 30 seconds long. "
                "Shorter videos are allowed."
            )

        submitted = st.form_submit_button(
            "Submit advertisement",
            use_container_width=True
        )

    if not submitted:
        return

    if not uploaded_file:
        st.error(
            "Please upload an advertisement image or video."
        )
        return

    if not selected_placements:
        st.error("Select at least one placement.")
        return

    starts_at = datetime.combine(
        start_date,
        start_time,
        tzinfo=timezone.utc
    )

    ends_at = datetime.combine(
        end_date,
        end_time,
        tzinfo=timezone.utc
    )

    if ends_at <= starts_at:
        st.error(
            "The campaign end must be after its start."
        )
        return

    creative_format = (
        "video"
        if uploaded_file.type.startswith("video/")
        else "image"
    )

    if creative_format == "video":
        if not video_duration or not 1 <= int(video_duration) <= 30:
            st.error(
                "Video advertisements must be between 1 and 30 seconds."
            )
            return

    with st.spinner("Uploading advertisement media..."):

        upload = _safe_call(
            api.upload_ad_media,
            client,
            actor,
            uploaded_file.getvalue(),
            uploaded_file.name,
            uploaded_file.type
        )

    if not upload:
        return

    payload = {
        "promotion_label": promotion_label,
        "creative_format": creative_format,
        "media_url": upload["media_url"],
        "placements": selected_placements,
        "video_duration_seconds": video_duration,
        "destination_type": destination_type,
        "destination_url": destination_url.strip() or None,
        "starts_at": starts_at.isoformat(),
        "ends_at": ends_at.isoformat()
    }

    with st.spinner("Submitting advertisement..."):

        created = _safe_call(
            api.create_advertisement,
            client,
            actor,
            payload
        )

    if not created:

        st.warning(
            "The media was uploaded, but the advertisement "
            "was not created. The uploaded file may need "
            "administrative cleanup."
        )
        return

    try:

        client.table(
            api.TABLE_ADVERTISEMENTS
        ).update({
            "media_path": upload["storage_path"]
        }).eq(
            "id",
            created["id"]
        ).execute()

    except Exception:

        st.warning(
            "The advertisement was created, but its storage "
            "path could not be saved."
        )

    if actor["role"] == api.ROLE_SUPER_ADMIN:

        _show_success(
            "Your advertisement has been created."
        )

    else:

        _show_success(
            "Your advertisement has been submitted for approval."
        )

    st.rerun()


# ============================================================
# ADVERTISEMENT LIST
# ============================================================

def _render_advertisements(client, actor, primary_admin):

    st.subheader("Advertisements")

    status_filter = st.selectbox(
        "Filter by status",
        [
            "All",
            "pending",
            "active",
            "paused",
            "rejected",
            "archived",
            "expired"
        ],
        format_func=lambda value: (
            "All advertisements"
            if value == "All"
            else _status_label(value)
        )
    )

    if status_filter == "All":

        advertisements = _safe_call(
            api.list_advertisements,
            client,
            actor
        )

    else:

        advertisements = _safe_call(
            api.list_advertisements,
            client,
            actor,
            ad_status=status_filter
        )

    if advertisements is None:
        return

    if not advertisements:
        st.info("No advertisements found.")
        return

    for advertisement in advertisements:

        _display_advertisement(
            advertisement,
            show_controls=True,
            client=client,
            actor=actor,
            primary_admin=primary_admin
        )


# ============================================================
# APPROVALS AND REPORTS
# ============================================================

def _render_approvals(client, actor, primary_admin):

    if not primary_admin:
        st.error(
            "You do not have permission to review advertisements."
        )
        return

    st.subheader("Pending approvals")

    pending = _safe_call(
        api.list_advertisements,
        client,
        actor,
        approval_status="pending"
    )

    if pending is None:
        return

    if not pending:
        st.success(
            "There are no advertisements awaiting approval."
        )

    else:

        for advertisement in pending:

            _display_advertisement(
                advertisement,
                show_controls=True,
                client=client,
                actor=actor,
                primary_admin=True
            )

    st.divider()

    st.subheader("Advertisement reports")

    reports = _safe_call(
        api.list_advertisement_reports,
        client,
        actor
    )

    if reports is None:
        return

    if not reports:
        st.info("There are no advertisement reports.")

    else:

        for report in reports:

            with st.expander(
                f"Report · {_status_label(report.get('status'))}"
            ):

                st.write(
                    "**Advertisement ID:**",
                    report.get("advertisement_id")
                )

                st.write(
                    "**Reason:**",
                    _status_label(report.get("reason"))
                )

                st.write(
                    "**Submitted:**",
                    _format_date(report.get("created_at"))
                )

                st.write(
                    "**Report status:**",
                    _status_label(report.get("status"))
                )

                if report.get("resolution"):
                    st.write(
                        "**Resolution:**",
                        _status_label(report.get("resolution"))
                    )

    st.caption(
        "Report review is displayed here. Automated pausing and "
        "report-resolution actions require the corresponding "
        "database fields and policies to be confirmed."
    )


# ============================================================
# ADVERTISER ENQUIRIES
# ============================================================

def _render_enquiries(client, actor, primary_admin):

    if not primary_admin:
        st.error(
            "You do not have permission to manage enquiries."
        )
        return

    st.subheader("Advertiser enquiries")

    enquiries = _safe_call(
        api.list_advertiser_enquiries,
        client,
        actor
    )

    if enquiries is None:
        return

    if not enquiries:
        st.info("There are no advertiser enquiries yet.")
        return

    for enquiry in enquiries:

        enquiry_id = enquiry.get("id")

        with st.expander(
            f"{enquiry.get('name', 'Advertiser')} · "
            f"{_status_label(enquiry.get('status'))}"
        ):

            st.write("**Email:**", enquiry.get("email"))

            st.write(
                "**Contact:**",
                enquiry.get("contact") or "Not supplied"
            )

            st.write(
                "**Organisation:**",
                enquiry.get("organisation") or "Not supplied"
            )

            st.write("**Message:**")
            st.write(enquiry.get("message", ""))

            st.caption(
                f"Received: {_format_date(enquiry.get('created_at'))}"
            )

            current_status = enquiry.get("status") or "new"

            allowed_statuses = [
                "new",
                "contacted",
                "negotiating",
                "accepted",
                "declined",
                "closed"
            ]

            selected_status = st.selectbox(
                "Enquiry status",
                allowed_statuses,
                index=(
                    allowed_statuses.index(current_status)
                    if current_status in allowed_statuses
                    else 0
                ),
                format_func=_status_label,
                key=f"enquiry_status_{enquiry_id}"
            )

            internal_note = st.text_area(
                "Internal note",
                value=enquiry.get("internal_note") or "",
                key=f"enquiry_note_{enquiry_id}"
            )

            if st.button(
                "Update enquiry",
                key=f"update_enquiry_{enquiry_id}",
                use_container_width=True
            ):

                updated = _safe_call(
                    api.update_advertiser_enquiry,
                    client,
                    actor,
                    enquiry_id,
                    selected_status,
                    internal_note
                )

                if updated:
                    _show_success("Enquiry updated.")
                    st.rerun()


# ============================================================
# ADVERTISING RATES
# ============================================================

def _render_rates(client, actor, primary_admin):

    st.subheader("Advertising rates")

    rates = _safe_call(
        api.get_advertising_rates,
        client
    )

    if rates is None:
        return

    if not rates:
        st.info(
            "No advertising rates have been published yet."
        )

    else:

        for rate in rates:

            with st.container(border=True):

                st.write(
                    f"### {rate.get('plan_name', 'Advertising plan')}"
                )

                st.write(
                    rate.get("plan_type", "").replace(
                        "_", " "
                    ).title()
                )

                st.write(
                    f"{rate.get('currency', '')} "
                    f"{rate.get('price', '')} / "
                    f"{rate.get('billing_period', 'monthly')}"
                )

                features = rate.get("plan_features") or {}

                if isinstance(features, dict):

                    for key, value in features.items():

                        st.write(
                            f"**{str(key).replace('_', ' ').title()}:** "
                            f"{value}"
                        )

    if not primary_admin:
        return

    st.divider()

    st.subheader("Create an advertising plan")

    st.caption(
        "Set the actual rates approved by EcoLoop. "
        "No prices are pre-filled or assumed."
    )

    with st.form("create_advertising_rate_form"):

        plan_name = st.text_input(
            "Plan name",
            placeholder="Individual Creator"
        )

        plan_type = st.selectbox(
            "Plan type",
            [
                "individual_creator",
                "business_organisation"
            ],
            format_func=lambda value: value.replace(
                "_", " "
            ).title()
        )

        price = st.number_input(
            "Monthly price",
            min_value=0.0,
            value=0.0,
            step=1.0
        )

        currency = st.text_input(
            "Currency",
            value="USD"
        )

        features_text = st.text_area(
            "Plan features",
            placeholder="Describe what this plan includes."
        )

        create = st.form_submit_button(
            "Create advertising plan",
            use_container_width=True
        )

    if create:

        if not plan_name.strip():
            st.error("Enter a plan name.")

        else:

            features = (
                {"description": features_text.strip()}
                if features_text.strip()
                else {}
            )

            result = _safe_call(
                api.create_advertising_rate,
                client,
                actor,
                plan_name,
                plan_type,
                price,
                currency,
                features
            )

            if result:
                _show_success("Advertising plan created.")
                st.rerun()


# ============================================================
# SUBSCRIPTIONS
# ============================================================

def _render_subscriptions(client, actor, primary_admin):

    if not primary_admin:
        st.error(
            "You do not have permission to view subscriptions."
        )
        return

    st.subheader("Advertising subscriptions")

    subscriptions = _safe_call(
        api.list_advertising_subscriptions,
        client,
        actor
    )

    if subscriptions is None:
        return

    if not subscriptions:
        st.info(
            "No advertising subscriptions have been recorded."
        )
        return

    payment_options = [
        "pending",
        "paid",
        "failed",
        "refunded"
    ]

    for subscription in subscriptions:

        subscription_id = subscription.get("id")

        with st.expander(
            f"{subscription.get('advertiser_name', 'Advertiser')} · "
            f"{_status_label(subscription.get('payment_status'))}"
        ):

            st.write(
                "**Email:**",
                subscription.get("advertiser_email")
            )

            st.write(
                "**Amount:**",
                subscription.get("amount")
            )

            st.write(
                "**Currency:**",
                subscription.get("currency")
            )

            st.write(
                "**Payment status:**",
                _status_label(subscription.get("payment_status"))
            )

            st.write(
                "**Subscription status:**",
                _status_label(subscription.get("subscription_status"))
            )

            current_payment = subscription.get("payment_status")

            payment_status = st.selectbox(
                "Update payment status",
                payment_options,
                index=(
                    payment_options.index(current_payment)
                    if current_payment in payment_options
                    else 0
                ),
                key=f"payment_status_{subscription_id}"
            )

            if st.button(
                "Update payment",
                key=f"update_payment_{subscription_id}",
                use_container_width=True
            ):

                result = _safe_call(
                    api.update_subscription_payment,
                    client,
                    actor,
                    subscription_id,
                    payment_status
                )

                if result:
                    _show_success("Payment status updated.")
                    st.rerun()


# ============================================================
# PUBLIC ADVERTISING ENQUIRY
# ============================================================

def render_advertising_enquiry(client):

    st.subheader("Advertise with EcoLoop")

    st.write(
        "Interested in promoting your business, creative work, "
        "product, event or campaign through EcoLoop? "
        "Send us an enquiry."
    )

    with st.form("public_advertiser_enquiry_form"):

        name = st.text_input("Your name")
        email = st.text_input("Email address")
        contact = st.text_input("Phone or WhatsApp number")

        organisation = st.text_input(
            "Business or organisation (optional)"
        )

        message = st.text_area(
            "What would you like to advertise?"
        )

        submitted = st.form_submit_button(
            "Submit enquiry",
            use_container_width=True
        )

    if submitted:

        if not name.strip() or not email.strip() or not message.strip():
            st.error(
                "Please provide your name, email address "
                "and enquiry message."
            )
            return

        result = _safe_call(
            api.submit_advertiser_enquiry,
            client,
            {
                "name": name,
                "email": email,
                "contact": contact,
                "organisation": organisation,
                "message": message
            }
        )

        if result:
            _show_success(
                "Your enquiry has been received."
            )


# ============================================================
# MAIN AD CENTER INTERFACE
# ============================================================

def render_ad_center(supabase, current_user_id, profile):

    profile = profile or {}

    actor = _actor(
        current_user_id,
        profile
    )

    role = actor["role"]
    user_id = actor["id"]

    if not user_id:
        st.error("Please sign in to access Ad Center.")
        return

    if role not in {
        api.ROLE_SUPER_ADMIN,
        api.ROLE_SUPER_USER
    }:

        st.error(
            "Ad Center management is restricted to "
            "authorised advertising managers."
        )
        return

    primary_admin = _is_primary_admin(
        user_id,
        role
    )

    if role == api.ROLE_SUPER_ADMIN and not primary_admin:

        st.error(
            "This account is not recognised as the primary "
            "super_admin for Ad Center management. "
            "Check PRIMARY_SUPER_ADMIN_ID in your Streamlit secrets."
        )
        return

    st.title("Ad Center")

    st.caption(
        "Manage advertising, placements, approvals and enquiries "
        "across EcoLoop."
    )

    if primary_admin:

        st.info(
            "Primary super_admin access: full Ad Center management."
        )

        tabs = st.tabs([
            "Overview",
            "Create Advertisement",
            "Advertisements",
            "Approvals & Reports",
            "Enquiries",
            "Advertising Rates",
            "Subscriptions"
        ])

        with tabs[0]:
            _render_overview(
                supabase,
                actor,
                True
            )

        with tabs[1]:
            _render_create_advertisement(
                supabase,
                actor
            )

        with tabs[2]:
            _render_advertisements(
                supabase,
                actor,
                True
            )

        with tabs[3]:
            _render_approvals(
                supabase,
                actor,
                True
            )

        with tabs[4]:
            _render_enquiries(
                supabase,
                actor,
                True
            )

        with tabs[5]:
            _render_rates(
                supabase,
                actor,
                True
            )

        with tabs[6]:
            _render_subscriptions(
                supabase,
                actor,
                True
            )

    else:

        st.info(
            "You can create and manage your own advertisements. "
            "Advertisements require primary super_admin approval "
            "before they appear across EcoLoop."
        )

        tabs = st.tabs([
            "Overview",
            "Create Advertisement",
            "My Advertisements",
            "Advertising Rates"
        ])

        with tabs[0]:
            _render_overview(
                supabase,
                actor,
                False
            )

        with tabs[1]:
            _render_create_advertisement(
                supabase,
                actor
            )

        with tabs[2]:
            _render_advertisements(
                supabase,
                actor,
                False
            )

        with tabs[3]:
            _render_rates(
                supabase,
                actor,
                False
            )

    st.divider()

    st.caption(
        "EcoLoop Advertising · Next Gen Impact Hub"
    )


# ============================================================
# END OF AD CENTER UI
# ============================================================
