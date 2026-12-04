
import streamlit as st
from datetime import datetime


# =====================================================
# ECOLOOP NOTIFICATIONS
# =====================================================

NOTIFICATION_TABLE = "notifications"
READ_TABLE = "notification_reads"


# =====================================================
# DATE FORMATTING
# =====================================================

def _format_date(value):

    if not value:
        return "Date unavailable"

    try:
        date_value = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        return date_value.strftime("%d %b %Y, %H:%M")

    except Exception:
        return str(value)


# =====================================================
# NOTIFICATION ICON
# =====================================================

def _notification_icon(item):

    if item.get("is_announcement"):
        return "📢"

    category = item.get("category", "General")

    if category == "EcoLoop Activity":
        return "♻️"

    if category == "Community":
        return "👥"

    return "🔔"


# =====================================================
# FETCH NOTIFICATIONS
# =====================================================

def _fetch_notifications(supabase, user_id):

    personal_response = (
        supabase.table(NOTIFICATION_TABLE)
        .select("*")
        .eq("user_id", user_id)
        .eq("is_announcement", False)
        .order("created_at", desc=True)
        .limit(100)
        .execute()
    )

    announcement_response = (
        supabase.table(NOTIFICATION_TABLE)
        .select("*")
        .is_("user_id", "null")
        .eq("is_announcement", True)
        .order("created_at", desc=True)
        .limit(100)
        .execute()
    )

    items = (
        personal_response.data or []
    ) + (
        announcement_response.data or []
    )

    items.sort(
        key=lambda item: str(
            item.get("created_at") or ""
        ),
        reverse=True
    )

    return items


# =====================================================
# FETCH READ STATUS
# =====================================================

def _fetch_read_ids(supabase, user_id):

    response = (
        supabase.table(READ_TABLE)
        .select("notification_id")
        .eq("user_id", user_id)
        .execute()
    )

    return {
        str(item.get("notification_id"))
        for item in (response.data or [])
    }


# =====================================================
# UNREAD NOTIFICATION COUNT
# =====================================================

def get_unread_notification_count(
    supabase,
    user_id
):

    if not user_id:
        return 0

    try:

        items = _fetch_notifications(
            supabase,
            user_id
        )

        read_ids = _fetch_read_ids(
            supabase,
            user_id
        )

        return sum(
            1
            for item in items
            if str(item.get("id")) not in read_ids
        )

    except Exception:
        return 0


# =====================================================
# PENDING ACTION COUNT
# =====================================================

def get_pending_action_count(
    supabase,
    user_id
):

    if not user_id:
        return 0

    pending_count = 0

    # ---------------------------------------------
    # PENDING WASTE CONTRIBUTIONS
    # ---------------------------------------------

    try:

        response = (
            supabase.table("waste_contributions")
            .select("verification_status")
            .eq("user_id", user_id)
            .execute()
        )

        contributions = response.data or []

        pending_count += sum(
            1
            for item in contributions
            if str(
                item.get("verification_status", "pending")
            ).strip().lower() not in (
                "verified",
                "rejected"
            )
        )

    except Exception:
        pass

    # ---------------------------------------------
    # PENDING COMMUNITY GROUP REQUESTS
    # ---------------------------------------------

    try:

        response = (
            supabase.table("group_memberships")
            .select("status")
            .eq("user_id", user_id)
            .execute()
        )

        memberships = response.data or []

        pending_count += sum(
            1
            for item in memberships
            if str(
                item.get("status", "pending")
            ).strip().lower() not in (
                "approved",
                "rejected"
            )
        )

    except Exception:
        pass

    return pending_count


# =====================================================
# MARK NOTIFICATIONS AS READ
# =====================================================

def _mark_as_read(
    supabase,
    notification_id,
    user_id
):

    supabase.table(READ_TABLE).upsert(
        {
            "notification_id": notification_id,
            "user_id": user_id
        },
        on_conflict="notification_id,user_id"
    ).execute()


def _mark_all_as_read(
    supabase,
    notifications,
    read_ids,
    user_id
):

    for item in notifications:

        notification_id = str(
            item.get("id")
        )

        if notification_id not in read_ids:

            _mark_as_read(
                supabase,
                item.get("id"),
                user_id
            )


# =====================================================
# DELETE ANNOUNCEMENT
# =====================================================

def _delete_announcement(
    supabase,
    notification_id
):

    (
        supabase.table(NOTIFICATION_TABLE)
        .delete()
        .eq("id", notification_id)
        .is_("user_id", "null")
        .eq("is_announcement", True)
        .execute()
    )


# =====================================================
# EXISTING ECOLOOP ACTIVITY UPDATES
# =====================================================

def _get_activity_updates(
    supabase,
    user_id
):

    activity_items = []

    # ---------------------------------------------
    # WASTE CONTRIBUTION UPDATES
    # ---------------------------------------------

    try:

        response = (
            supabase.table("waste_contributions")
            .select("*")
            .eq("user_id", user_id)
            .order("submitted_at", desc=True)
            .limit(20)
            .execute()
        )

        contributions = response.data or []

        for item in contributions:

            status = str(
                item.get(
                    "verification_status",
                    "pending"
                )
            ).lower()

            material = item.get(
                "material_type",
                "Waste"
            )

            weight = item.get("weight", 0)

            if status == "verified":

                message = (
                    f"Your {material} contribution "
                    f"of {weight} kg has been verified."
                )

                icon = "✅"

            elif status == "rejected":

                message = (
                    f"Your {material} contribution "
                    f"of {weight} kg was not approved."
                )

                icon = "⚠️"

            else:

                message = (
                    f"Your {material} contribution "
                    f"of {weight} kg is awaiting verification."
                )

                icon = "⏳"

            activity_items.append({
                "date": item.get("submitted_at"),
                "icon": icon,
                "message": message,
                "category": "EcoLoop Activity"
            })

    except Exception:
        pass

    # ---------------------------------------------
    # COMMUNITY GROUP UPDATES
    # ---------------------------------------------

    try:

        response = (
            supabase.table("group_memberships")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(20)
            .execute()
        )

        memberships = response.data or []

        for item in memberships:

            status = str(
                item.get(
                    "status",
                    "pending"
                )
            ).lower()

            if status == "approved":

                message = (
                    "Your community group membership "
                    "has been approved."
                )

                icon = "🎉"

            elif status == "rejected":

                message = (
                    "Your community group membership "
                    "was not approved."
                )

                icon = "⚠️"

            else:

                message = (
                    "Your community group membership "
                    "request is pending."
                )

                icon = "⏳"

            activity_items.append({
                "date": item.get("created_at"),
                "icon": icon,
                "message": message,
                "category": "Community"
            })

    except Exception:
        pass

    activity_items.sort(
        key=lambda item: str(
            item.get("date") or ""
        ),
        reverse=True
    )

    return activity_items


# =====================================================
# SUPER ADMIN ANNOUNCEMENT STUDIO
# =====================================================

def _render_announcement_studio(
    supabase,
    user_id,
    is_primary_super_admin
):

    if not is_primary_super_admin:
        return

    st.divider()

    st.subheader(
        "📢 Super Admin Announcement Studio"
    )

    st.caption(
        "Create and publish official EcoLoop "
        "announcements to members across the platform."
    )

    with st.expander(
        "Create a new announcement",
        expanded=False
    ):

        with st.form(
            "ecoloop_create_announcement",
            clear_on_submit=True
        ):

            title = st.text_input(
                "Announcement title",
                max_chars=150,
                placeholder="Enter announcement title"
            )

            category = st.selectbox(
                "Announcement category",
                [
                    "Platform Announcement",
                    "Important Update",
                    "Maintenance Notice",
                    "New Feature",
                    "Community News",
                    "Environmental Campaign"
                ]
            )

            message = st.text_area(
                "Announcement message",
                height=160,
                max_chars=5000,
                placeholder="Write your announcement here..."
            )

            publish = st.form_submit_button(
                "📢 Publish Announcement",
                use_container_width=True
            )

            if publish:

                if not title.strip():

                    st.error(
                        "Please enter an announcement title."
                    )

                elif not message.strip():

                    st.error(
                        "Please enter an announcement message."
                    )

                else:

                    try:

                        supabase.table(
                            NOTIFICATION_TABLE
                        ).insert({

                            "user_id": None,
                            "title": title.strip(),
                            "message": message.strip(),
                            "category": category,
                            "is_announcement": True,
                            "created_by": user_id

                        }).execute()

                        st.success(
                            "Your announcement has been published."
                        )

                        st.rerun()

                    except Exception as e:

                        st.error(
                            "Announcement could not be published."
                        )

                        st.caption(str(e))


# =====================================================
# MAIN NOTIFICATIONS PAGE
# =====================================================

def render_notifications(
    supabase,
    user_id,
    is_primary_super_admin=False
):

    st.title("🔔 Notifications")

    st.caption(
        "Your EcoLoop activity, updates and announcements."
    )

    if not user_id:

        st.warning(
            "Please log in to view your notifications."
        )

        return

    # ---------------------------------------------
    # SUPER ADMIN ANNOUNCEMENT STUDIO
    # ---------------------------------------------

    _render_announcement_studio(
        supabase,
        user_id,
        is_primary_super_admin
    )

    # ---------------------------------------------
    # LOAD NOTIFICATIONS
    # ---------------------------------------------

    try:

        notification_items = _fetch_notifications(
            supabase,
            user_id
        )

        read_ids = _fetch_read_ids(
            supabase,
            user_id
        )

    except Exception as e:

        st.error(
            "Notifications could not be loaded."
        )

        st.caption(str(e))

        return

    unread_items = [
        item
        for item in notification_items
        if str(item.get("id")) not in read_ids
    ]

    read_items = [
        item
        for item in notification_items
        if str(item.get("id")) in read_ids
    ]

    # ---------------------------------------------
    # NOTIFICATION SUMMARY
    # ---------------------------------------------

    st.divider()

    total_col, unread_col, read_col = st.columns(3)

    total_col.metric(
        "Total",
        len(notification_items)
    )

    unread_col.metric(
        "Unread",
        len(unread_items)
    )

    read_col.metric(
        "Read",
        len(read_items)
    )

    # ---------------------------------------------
    # MARK ALL AS READ
    # ---------------------------------------------

    if unread_items:

        if st.button(
            "✓ Mark All as Read",
            key="ecoloop_mark_all_notifications_read",
            use_container_width=True
        ):

            try:

                _mark_all_as_read(
                    supabase,
                    notification_items,
                    read_ids,
                    user_id
                )

                st.success(
                    "All notifications marked as read."
                )

                st.rerun()

            except Exception as e:

                st.error(
                    "Could not update notifications."
                )

                st.caption(str(e))

    # ---------------------------------------------
    # NOTIFICATION FILTERS
    # ---------------------------------------------

    filter_choice = st.radio(
        "View notifications",
        [
            "All",
            "Unread",
            "Read"
        ],
        horizontal=True,
        key="ecoloop_notification_filter"
    )

    if filter_choice == "Unread":

        displayed_items = unread_items

    elif filter_choice == "Read":

        displayed_items = read_items

    else:

        displayed_items = notification_items

    # ---------------------------------------------
    # DISPLAY NOTIFICATIONS
    # ---------------------------------------------

    st.subheader("Your Inbox")

    if not displayed_items:

        st.info(
            "You have no notifications in this category."
        )

    else:

        for item in displayed_items:

            notification_id = item.get("id")
            notification_key = str(notification_id)

            is_read = notification_key in read_ids

            is_announcement = bool(
                item.get("is_announcement", False)
            )

            category = item.get(
                "category",
                "General"
            )

            icon = _notification_icon(item)

            title = item.get(
                "title",
                "Notification"
            )

            with st.container(border=True):

                # Click the heading to mark as read.
                button_label = (
                    f"{icon}  {title}  ·  "
                    f"{'✓ READ' if is_read else '● UNREAD — Tap to mark as read'}"
                )

                if st.button(
                    button_label,
                    key=f"ecoloop_notification_card_{notification_key}",
                    use_container_width=True,
                    disabled=is_read
                ):

                    try:

                        _mark_as_read(
                            supabase,
                            notification_id,
                            user_id
                        )

                        st.rerun()

                    except Exception as e:

                        st.error(
                            "Could not mark notification as read."
                        )

                        st.caption(str(e))

                st.write(
                    item.get("message", "")
                )

                st.caption(
                    f"{category} · "
                    f"{_format_date(item.get('created_at'))}"
                )

                if is_announcement:

                    st.caption(
                        "Official EcoLoop announcement"
                    )

                    # Only the Primary Super Admin
                    # can delete a published announcement.
                    if is_primary_super_admin:

                        confirmation_key = (
                            f"ecoloop_confirm_delete_announcement_{notification_key}"
                        )

                        if st.button(
                            "🗑️ Delete Announcement",
                            key=f"ecoloop_delete_announcement_{notification_key}",
                            use_container_width=True
                        ):

                            st.session_state[
                                confirmation_key
                            ] = True

                        if st.session_state.get(
                            confirmation_key,
                            False
                        ):

                            st.warning(
                                "Are you sure you want to permanently "
                                "delete this announcement?"
                            )

                            confirm_col, cancel_col = st.columns(2)

                            with confirm_col:

                                if st.button(
                                    "Yes, Delete",
                                    key=f"ecoloop_confirm_yes_{notification_key}",
                                    type="primary",
                                    use_container_width=True
                                ):

                                    try:

                                        _delete_announcement(
                                            supabase,
                                            notification_id
                                        )

                                        st.session_state.pop(
                                            confirmation_key,
                                            None
                                        )

                                        st.success(
                                            "Announcement deleted."
                                        )

                                        st.rerun()

                                    except Exception as e:

                                        st.error(
                                            "Announcement could not be deleted."
                                        )

                                        st.caption(str(e))

                            with cancel_col:

                                if st.button(
                                    "Cancel",
                                    key=f"ecoloop_confirm_cancel_{notification_key}",
                                    use_container_width=True
                                ):

                                    st.session_state.pop(
                                        confirmation_key,
                                        None
                                    )

                                    st.rerun()

                else:

                    # Personal notifications can be
                    # deleted by their own account.
                    if st.button(
                        "Delete",
                        key=f"ecoloop_delete_{notification_key}"
                    ):

                        try:

                            (
                                supabase.table(NOTIFICATION_TABLE)
                                .delete()
                                .eq("id", notification_id)
                                .eq("user_id", user_id)
                                .execute()
                            )

                            st.rerun()

                        except Exception as e:

                            st.error(
                                "Could not delete notification."
                            )

                            st.caption(str(e))

    # ---------------------------------------------
    # RECENT ECOLOOP ACTIVITY
    # ---------------------------------------------

    st.divider()

    st.subheader(
        "♻️ Recent EcoLoop Activity"
    )

    st.caption(
        "Contribution verification and community "
        "membership updates from your account."
    )

    activity_items = _get_activity_updates(
        supabase,
        user_id
    )

    if activity_items:

        for item in activity_items:

            with st.container(border=True):

                st.markdown(
                    f"**{item['icon']} {item['message']}**"
                )

                st.caption(
                    f"{item['category']} · "
                    f"{_format_date(item['date'])}"
                )

    else:

        st.info(
            "No recent EcoLoop activity updates."
        )

    # ---------------------------------------------
    # FOOTER INFORMATION
    # ---------------------------------------------

    st.divider()

    st.caption(
        "Your notifications are linked to your EcoLoop account. "
        "New notifications and announcements will appear here."
    )
