# ============================================================
# ECOLOOP NODE — ACTION GALLERY 2.1
# Next Gen Impact Hub (NGIH)
# ============================================================

ACTION_GALLERY_BUILD = "DEC02_V2"

import streamlit as st
import uuid
import mimetypes
import re
import os
import html
import json

from datetime import datetime, timezone
from urllib.parse import quote

BUCKET = "action-gallery"

PUBLIC_APP_URL = (
    "https://ecoloop-node-2-g2jtmgyszhvgynvmnzuo7d.streamlit.app"
)

CATEGORIES = [
    "Clean-up",
    "Recycling",
    "Tree Planting",
    "Conservation",
    "Climate Action",
    "Environmental Innovation",
    "Community Initiative",
    "Other",
]

REACTIONS = {
    "like": "👍",
    "love": "❤️",
    "laugh": "😂",
    "wow": "😮",
    "clap": "👏",
    "green": "🌱",
}

EXTRA_REACTIONS = [
    "🔥", "💚", "🌍", "♻️", "💯", "🙌", "😍",
    "🤔", "😢", "🌳", "🌿", "💪", "✨",
]

ALL_REACTIONS = list(REACTIONS.values()) + EXTRA_REACTIONS

IMAGE_TYPES = ["jpg", "jpeg", "png", "webp"]
VIDEO_TYPES = ["mp4", "mov", "webm"]

MAX_PHOTOS = 8
MAX_VIDEO_MB = 200
MAX_IMAGE_MB = 15

MODERATOR_ROLES = ("coordinator", "admin", "super_admin")


# ============================================================
# DESIGN
# ============================================================

def _inject_gallery_styles():
    st.markdown("""
    <style>
    .gallery-intro {
        opacity:.78;
        font-size:.94rem;
        margin-top:-8px;
        margin-bottom:12px;
    }
    .gallery-brand {
        font-size:.76rem;
        opacity:.65;
        letter-spacing:.5px;
        margin-bottom:14px;
    }
    .gallery-author {
        font-size:1rem;
        font-weight:700;
        margin-bottom:2px;
    }
    .gallery-meta {
        font-size:.78rem;
        opacity:.65;
        margin-bottom:9px;
    }
    .gallery-caption {
        font-size:.96rem;
        line-height:1.6;
        margin:8px 0 12px;
        overflow-wrap:anywhere;
    }
    .gallery-reaction-summary {
        display:flex;
        flex-wrap:wrap;
        gap:7px;
        align-items:center;
        margin:7px 0 8px;
        font-size:.82rem;
        opacity:.82;
    }
    .gallery-comment {
        padding:9px 0;
        border-bottom:1px solid rgba(128,128,128,.16);
    }
    .gallery-comment-author {
        font-size:.88rem;
        font-weight:700;
    }
    .gallery-comment-time {
        font-size:.72rem;
        opacity:.60;
    }
    .gallery-comment-text {
        font-size:.9rem;
        line-height:1.5;
        overflow-wrap:anywhere;
        margin-top:3px;
    }
    .gallery-reply {
        margin-left:22px;
        padding-left:12px;
        border-left:2px solid rgba(128,128,128,.25);
    }
    .gallery-section-label {
        font-size:.95rem;
        font-weight:700;
        margin:12px 0 4px;
    }
    .gallery-location {
        border:1px solid rgba(128,128,128,.22);
        border-radius:12px;
        padding:10px 12px;
        margin-bottom:8px;
    }
    div[data-testid="stPopover"] button {
        border-radius:18px;
    }
    div[data-testid="stExpander"] {
        border-radius:12px;
    }
    div[data-testid="stFileUploader"] {
        border-radius:12px;
    }
    </style>
    """, unsafe_allow_html=True)


# ============================================================
# GENERAL HELPERS
# ============================================================

def _data(response):
    return getattr(response, "data", response)


def _rows(response):
    result = _data(response)

    if isinstance(result, list):
        return result

    if isinstance(result, dict):
        return [result]

    return []


def _safe_text(value, fallback=""):
    if value is None:
        return fallback

    return str(value).strip()


def _profile_names(supabase, user_ids):
    user_ids = list(set(str(uid) for uid in user_ids if uid))

    if not user_ids:
        return {}

    try:
        result = (
            supabase.table("profiles")
            .select("id, full_name")
            .in_("id", user_ids)
            .execute()
        )

        return {
            str(row["id"]): (
                row.get("full_name") or "EcoLoop Member"
            )
            for row in _rows(result)
        }

    except Exception:
        return {}


# ============================================================
# REGISTERED MEMBER LOCATION
# ============================================================

def _normalise_location(location, country=None):
    """
    Combines registered location and country without duplicating
    a country already included in the location field.
    """

    location = _safe_text(location)
    country = _safe_text(country)

    if not location:
        return country or None

    if not country:
        return location

    if country.lower() in location.lower():
        return location

    return f"{location}, {country}"


def _profile_location(supabase, user_id):
    """
    Correct source:
    member_profiles.location
    member_profiles.country

    profiles does not contain these fields.
    """

    if not user_id:
        return None

    try:
        result = (
            supabase.table("member_profiles")
            .select("location, country")
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        rows = _rows(result)

        if not rows:
            return None

        profile = rows[0]

        return _normalise_location(
            profile.get("location"),
            profile.get("country"),
        )

    except Exception:
        return None


def _registered_locations(supabase, user_ids):
    """
    Bulk lookup for older posts that do not yet have a saved
    location. Uses member_profiles, not profiles.
    """

    user_ids = list(set(str(uid) for uid in user_ids if uid))

    if not user_ids:
        return {}

    try:
        result = (
            supabase.table("member_profiles")
            .select("user_id, location, country")
            .in_("user_id", user_ids)
            .execute()
        )

        locations = {}

        for row in _rows(result):
            user_id = str(row.get("user_id") or "")

            location = _normalise_location(
                row.get("location"),
                row.get("country"),
            )

            if user_id and location:
                locations[user_id] = location

        return locations

    except Exception:
        return {}


def _enrich_post_locations(supabase, posts):
    """
    Keep a post's saved location where available.
    For older posts with no location, use the member's
    registered location.
    """

    missing_ids = [
        post.get("user_id")
        for post in posts
        if not post.get("location")
    ]

    registered = _registered_locations(
        supabase,
        missing_ids,
    )

    for post in posts:
        if not post.get("location"):
            user_id = str(post.get("user_id") or "")
            post["location"] = registered.get(user_id)

    return posts


# ============================================================
# TIME AND ROLE HELPERS
# ============================================================

def _format_timestamp(value):
    if not value:
        return ""

    try:
        parsed = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc).strftime(
            "%d %b %Y, %H:%M UTC"
        )

    except Exception:
        return str(value)


def _is_moderator(user_role):
    return (
        str(user_role or "").lower()
        in MODERATOR_ROLES
    )


# ============================================================
# STORAGE AND MEDIA HELPERS
# ============================================================

def _signed_media_url(supabase, path):
    if not path:
        return None

    try:
        result = (
            supabase.storage
            .from_(BUCKET)
            .create_signed_url(path, 3600)
        )

        result = _data(result)

        if isinstance(result, dict):
            return (
                result.get("signedURL")
                or result.get("signedUrl")
                or result.get("signed_url")
            )

    except Exception:
        return None

    return None


def _media_items(post):
    """
    Supports:
    - New multi-photo media_items JSONB
    - Legacy image_path/media_type posts
    """

    raw = post.get("media_items")

    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            raw = None

    items = []

    if isinstance(raw, list):
        for item in raw:

            if isinstance(item, str):
                items.append({
                    "path": item,
                    "type": "image",
                })

            elif isinstance(item, dict) and item.get("path"):
                items.append({
                    "path": item["path"],
                    "type": item.get("type", "image"),
                })

    if items:
        return items

    legacy_path = post.get("image_path")

    if legacy_path:
        return [{
            "path": legacy_path,
            "type": post.get("media_type") or "image",
        }]

    return []


def _validate_uploads(files):
    if not files:
        return False, "Please add at least one photo or one video."

    if len(files) > MAX_PHOTOS:
        return False, f"You can upload up to {MAX_PHOTOS} photos."

    media_types = []

    for file in files:
        if not file.name or "." not in file.name:
            return False, "One of the selected files has no valid extension."

        extension = file.name.rsplit(".", 1)[-1].lower()

        if extension in IMAGE_TYPES:
            media_types.append("image")

        elif extension in VIDEO_TYPES:
            media_types.append("video")

        else:
            return False, f"Unsupported file format: {file.name}"

    if "video" in media_types and len(files) > 1:
        return False, "A post can contain one video OR up to eight photos."

    for file, media_type in zip(files, media_types):
        size_mb = len(file.getvalue()) / (1024 * 1024)

        if media_type == "image" and size_mb > MAX_IMAGE_MB:
            return False, (
                f"{file.name} exceeds the "
                f"{MAX_IMAGE_MB} MB image limit."
            )

        if media_type == "video" and size_mb > MAX_VIDEO_MB:
            return False, (
                f"{file.name} exceeds the "
                f"{MAX_VIDEO_MB} MB video limit."
            )

    return True, ""


def _cleanup_uploaded_files(supabase, media_items):
    paths = [
        item.get("path")
        for item in media_items
        if item.get("path")
    ]

    if not paths:
        return

    try:
        supabase.storage.from_(BUCKET).remove(paths)
    except Exception:
        pass


def _upload_files(supabase, user_id, files):
    """
    Uploads media to the member's own UUID folder.

    If an upload fails partway through, already uploaded files
    are cleaned up before the error is returned.
    """

    uploaded = []

    try:
        for file in files:
            extension = file.name.rsplit(".", 1)[-1].lower()

            mime_type = (
                file.type
                or mimetypes.guess_type(file.name)[0]
                or "application/octet-stream"
            )

            path = f"{user_id}/{uuid.uuid4().hex}.{extension}"

            supabase.storage.from_(BUCKET).upload(
                path,
                file.getvalue(),
                file_options={
                    "content-type": mime_type,
                    "upsert": "false",
                },
            )

            uploaded.append({
                "path": path,
                "type": (
                    "video"
                    if extension in VIDEO_TYPES
                    else "image"
                ),
            })

        return uploaded

    except Exception:
        _cleanup_uploaded_files(supabase, uploaded)
        raise


# ============================================================
# CREATE POSTS
# ============================================================

def _create_post(
    supabase,
    user_id,
    caption,
    category,
    files,
):
    caption = _safe_text(caption)

    if not caption:
        st.error("Please write something about your action.")
        return False

    valid, message = _validate_uploads(files)

    if not valid:
        st.error(message)
        return False

    location = _profile_location(supabase, user_id)
    uploaded = []

    progress = None

    try:
        progress = st.progress(
            0,
            text="Preparing your action...",
        )

        uploaded = _upload_files(
            supabase,
            user_id,
            files,
        )

        progress.progress(
            65,
            text="Media uploaded. Publishing your action...",
        )

        first_item = uploaded[0]

        post_data = {
            "user_id": user_id,
            "group_id": None,
            "author_type": "individual",
            "caption": caption,
            "category": category,
            "image_path": first_item["path"],
            "media_type": first_item["type"],
            "location": location,
            "social_handles": {},
            "status": "published",
            "public_preview": False,
            "media_items": uploaded,
        }

        try:
            result = (
                supabase.table("action_posts")
                .insert(post_data)
                .select("id")
                .execute()
            )

        except Exception as error:
            error_text = str(error).lower()

            if "media_items" not in error_text:
                raise

            post_data.pop("media_items", None)

            if len(uploaded) > 1:
                raise RuntimeError(
                    "The database media_items column is missing. "
                    "Multi-photo publishing cannot continue."
                )

            result = (
                supabase.table("action_posts")
                .insert(post_data)
                .select("id")
                .execute()
            )

        if not _rows(result):
            raise RuntimeError(
                "The database did not return a saved post. "
                "The post could not be confirmed."
            )

        progress.progress(
            100,
            text="Your action has been published.",
        )

        st.session_state["gallery_publish_success"] = True

        st.session_state.pop(
            "gallery_new_caption",
            None,
        )

        st.session_state.pop(
            "gallery_new_media",
            None,
        )

        st.rerun()
        return True

    except Exception as error:
        _cleanup_uploaded_files(
            supabase,
            uploaded,
        )

        st.error(
            f"Could not publish your action: {error}"
        )

        return False


def _post_creation_form(supabase, user_id):
    with st.container(border=True):

        st.markdown("### ➕ Share a community action")

        st.caption(
            "Show the community what you've been working on."
        )

        caption = st.text_area(
            "Your Story",
            placeholder=(
                "Tell us about your environmental action, "
                "community initiative or achievement..."
            ),
            key="gallery_new_caption",
        )

        category = st.selectbox(
            "Action Category",
            CATEGORIES,
            key="gallery_new_category",
        )

        files = st.file_uploader(
            "Add Photos or Video",
            type=IMAGE_TYPES + VIDEO_TYPES,
            accept_multiple_files=True,
            key="gallery_new_media",
            help=(
                "Choose up to 8 photos, or one video. "
                "Photos and videos cannot be mixed."
            ),
        )

        if files:
            valid, message = _validate_uploads(files)

            if not valid:
                st.warning(message)

            else:
                st.markdown("**Selected media preview**")

                is_video = (
                    len(files) == 1
                    and files[0].name.rsplit(".", 1)[-1].lower()
                    in VIDEO_TYPES
                )

                if is_video:
                    st.video(files[0])

                else:
                    preview_cols = st.columns(2)

                    for index, file in enumerate(files):
                        with preview_cols[index % 2]:
                            st.image(
                                file,
                                caption=file.name,
                                use_container_width=True,
                            )

                st.caption(
                    f"{len(files)} file(s) selected. "
                    "You can change or remove files using the uploader."
                )

        if st.button(
            "🌱 Share Action",
            type="primary",
            use_container_width=True,
            key="gallery_publish_button",
            disabled=not files,
        ):

            if not caption.strip():
                st.error(
                    "Please write something about your action."
                )

            else:
                _create_post(
                    supabase,
                    user_id,
                    caption,
                    category,
                    files,
                )


# ============================================================
# VIEWS
# ============================================================

def _record_view(supabase, post_id, user_id):
    try:
        existing = (
            supabase.table("action_post_views")
            .select("id")
            .eq("post_id", post_id)
            .eq("viewer_id", user_id)
            .limit(1)
            .execute()
        )

        if not _rows(existing):
            supabase.table("action_post_views").insert({
                "post_id": post_id,
                "viewer_id": user_id,
            }).execute()

    except Exception:
        pass


# ============================================================
# ENGAGEMENT
# ============================================================

def _reaction_counts(supabase, post_id):
    try:
        result = (
            supabase.table("action_post_reactions")
            .select("reaction")
            .eq("post_id", post_id)
            .execute()
        )

        counts = {}

        for row in _rows(result):
            reaction = row.get("reaction")

            if reaction:
                counts[reaction] = (
                    counts.get(reaction, 0) + 1
                )

        return counts

    except Exception:
        return {}


def _get_my_reaction(supabase, post_id, user_id):
    try:
        result = (
            supabase.table("action_post_reactions")
            .select("reaction")
            .eq("post_id", post_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        rows = _rows(result)

        return (
            rows[0].get("reaction")
            if rows
            else None
        )

    except Exception:
        return None


def _set_reaction(
    supabase,
    post_id,
    user_id,
    reaction,
):
    try:
        existing = (
            supabase.table("action_post_reactions")
            .select("id, reaction")
            .eq("post_id", post_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        rows = _rows(existing)

        if rows:
            old = rows[0]

            if old.get("reaction") == reaction:
                query = (
                    supabase.table("action_post_reactions")
                    .delete()
                    .eq("id", old["id"])
                )

            else:
                query = (
                    supabase.table("action_post_reactions")
                    .update({"reaction": reaction})
                    .eq("id", old["id"])
                )

            query.execute()

        else:
            supabase.table("action_post_reactions").insert({
                "post_id": post_id,
                "user_id": user_id,
                "reaction": reaction,
            }).execute()

        st.rerun()

    except Exception as error:
        st.error(f"Could not save reaction: {error}")


def _show_reactions(supabase, post_id, user_id):
    counts = _reaction_counts(
        supabase,
        post_id,
    )

    current = _get_my_reaction(
        supabase,
        post_id,
        user_id,
    )

    total = sum(counts.values())

    with st.popover(
        f"{current} Reacted" if current else "😊 React"
    ):

        st.caption("Choose a reaction")

        cols = st.columns(5)

        for index, emoji in enumerate(ALL_REACTIONS):
            with cols[index % 5]:

                count = counts.get(emoji, 0)

                if st.button(
                    f"{emoji} {count}",
                    key=f"reaction_{post_id}_{index}",
                    type=(
                        "primary"
                        if current == emoji
                        else "secondary"
                    ),
                    use_container_width=True,
                ):

                    _set_reaction(
                        supabase,
                        post_id,
                        user_id,
                        emoji,
                    )

    active = [
        (emoji, count)
        for emoji, count in counts.items()
        if count > 0
    ]

    if active:
        summary = "  ".join(
            f"{emoji} {count}"
            for emoji, count in active
        )

        st.markdown(
            f'<div class="gallery-reaction-summary">'
            f'{summary} · {total} reactions</div>',
            unsafe_allow_html=True,
        )

    else:
        st.caption("Be the first to react.")


# ============================================================
# SHARING
# ============================================================

def _share_post(supabase, post, user_id):
    post_id = post["id"]

    public_url = os.environ.get(
        "ECLOOP_PUBLIC_URL",
        PUBLIC_APP_URL,
    ).strip()

    share_url = (
        f"{public_url.rstrip('/')}/?post={post_id}"
    )

    caption = _safe_text(post.get("caption"))

    share_text = (
        f"{caption}\n\n"
        "Shared from EcoLoop Node — NGIH\n\n"
        f"Community Action ID: {post_id}\n\n"
        "Open EcoLoop Node:\n"
        f"{share_url}"
    )

    encoded_url = quote(share_url, safe="")
    encoded_text = quote(share_text, safe="")
    encoded_caption = quote(caption, safe="")

    st.markdown("### ↗ Share this community action")

    st.caption(
        "Choose a platform or copy the EcoLoop link."
    )

    links = [
        (
            "🟢 WhatsApp",
            f"https://wa.me/?text={encoded_text}",
        ),
        (
            "🔵 Facebook",
            "https://www.facebook.com/sharer/sharer.php"
            f"?u={encoded_url}",
        ),
        (
            "✈️ Telegram",
            f"https://t.me/share/url?url={encoded_url}"
            f"&text={encoded_caption}",
        ),
        (
            "𝕏 Share on X",
            "https://twitter.com/intent/tweet"
            f"?text={encoded_caption}&url={encoded_url}",
        ),
        (
            "✉️ Email",
            f"mailto:?subject={quote('EcoLoop Node Community Action')}"
            f"&body={encoded_text}",
        ),
        (
            "🌍 Open EcoLoop",
            share_url,
        ),
    ]

    for start in range(0, len(links), 2):
        cols = st.columns(2)

        for offset, (label, url) in enumerate(
            links[start:start + 2]
        ):
            with cols[offset]:
                st.link_button(
                    label,
                    url,
                    use_container_width=True,
                )

    st.divider()

    st.markdown("**Direct link to this action**")

    st.code(share_url, language=None)

    st.caption(f"Community Action ID: {post_id}")

    if st.button(
        "Record share",
        key=f"record_share_{post_id}",
        use_container_width=True,
    ):

        try:
            supabase.table("action_post_shares").insert({
                "post_id": post_id,
                "user_id": user_id,
            }).execute()

            st.success("Share recorded.")

        except Exception as error:
            st.error(
                f"Could not record share: {error}"
            )


# ============================================================
# REPOSTING
# ============================================================

def _has_reposted(supabase, post_id, user_id):
    try:
        result = (
            supabase.table("action_posts")
            .select("id")
            .eq("user_id", user_id)
            .eq("original_post_id", post_id)
            .limit(1)
            .execute()
        )

        return bool(_rows(result))

    except Exception:
        return False


def _repost_post(
    supabase,
    post,
    user_id,
    user_name,
):
    post_id = post.get("id")

    if not post_id:
        st.error("This action could not be identified.")
        return

    if post.get("is_repost"):
        st.info(
            "You cannot repost an action that is already a repost."
        )
        return

    try:
        if _has_reposted(
            supabase,
            post_id,
            user_id,
        ):
            st.info(
                "You have already reposted this action."
            )
            return

        names = _profile_names(
            supabase,
            [post.get("user_id")],
        )

        handles = {
            "original_author_name": names.get(
                str(post.get("user_id")),
                "EcoLoop Member",
            ),
            "reposted_by": user_name,
        }

        media_items = _media_items(post)

        first_item = (
            media_items[0]
            if media_items
            else {}
        )

        data = {
            "user_id": user_id,
            "group_id": None,
            "author_type": "individual",
            "caption": post.get("caption", ""),
            "category": post.get("category", "Other"),
            "image_path": first_item.get("path"),
            "media_type": first_item.get("type", "image"),
            "location": post.get("location"),
            "social_handles": handles,
            "status": "published",
            "public_preview": False,
            "is_repost": True,
            "original_post_id": post_id,
            "media_items": media_items,
        }

        try:
            result = (
                supabase.table("action_posts")
                .insert(data)
                .select("id")
                .execute()
            )

        except Exception as error:
            if "media_items" not in str(error).lower():
                raise

            data.pop("media_items", None)

            if len(media_items) > 1:
                st.error(
                    "Multi-photo reposting requires the "
                    "media_items database column."
                )
                return

            result = (
                supabase.table("action_posts")
                .insert(data)
                .select("id")
                .execute()
            )

        if not _rows(result):
            st.error(
                "The repost could not be confirmed."
            )
            return

        st.success(
            "Successfully reposted to your feed!"
        )

        st.rerun()

    except Exception as error:
        st.error(f"Could not repost: {error}")


# ============================================================
# REPORTING
# ============================================================

def _report_item(
    supabase,
    user_id,
    reason,
    post_id=None,
    comment_id=None,
    details="",
):
    try:
        supabase.table("action_gallery_reports").insert({
            "reporter_id": user_id,
            "post_id": post_id,
            "comment_id": comment_id,
            "reason": reason,
            "details": details.strip() or None,
            "status": "pending",
        }).execute()

        st.success(
            "Report submitted for moderator review."
        )

    except Exception as error:
        message = str(error).lower()

        if "duplicate" in message or "unique" in message:
            st.info(
                "You have already reported this item."
            )

        else:
            st.error(
                f"Could not submit report: {error}"
            )


def _report_form(
    supabase,
    user_id,
    post_id=None,
    comment_id=None,
    key="report",
):
    reason = st.selectbox(
        "Reason for reporting",
        [
            "Spam",
            "Harassment or bullying",
            "Inappropriate content",
            "False or misleading information",
            "Hate or harmful language",
            "Other",
        ],
        key=f"{key}_reason",
    )

    details = st.text_area(
        "Additional details (optional)",
        key=f"{key}_details",
    )

    if st.button(
        "Submit report",
        key=f"{key}_submit",
        use_container_width=True,
    ):

        _report_item(
            supabase,
            user_id,
            reason,
            post_id,
            comment_id,
            details,
        )


# ============================================================
# COMMENT HIDING
# ============================================================

def _hidden_comment_ids(supabase, user_id):
    try:
        result = (
            supabase.table("action_hidden_comments")
            .select("comment_id")
            .eq("user_id", user_id)
            .execute()
        )

        return {
            str(row["comment_id"])
            for row in _rows(result)
        }

    except Exception:
        return set()


def _hide_comment(
    supabase,
    comment_id,
    user_id,
):
    try:
        supabase.table("action_hidden_comments").insert({
            "comment_id": comment_id,
            "user_id": user_id,
        }).execute()

        st.rerun()

    except Exception as error:
        st.error(
            f"Could not hide comment: {error}"
        )


def _unhide_comment(
    supabase,
    comment_id,
    user_id,
):
    try:
        (
            supabase.table("action_hidden_comments")
            .delete()
            .eq("comment_id", comment_id)
            .eq("user_id", user_id)
            .execute()
        )

        st.rerun()

    except Exception as error:
        st.error(
            f"Could not restore comment: {error}"
        )


# ============================================================
# COMMENTS AND REPLIES
# ============================================================

def _spam_reason(text, recent_comments):
    content = text.strip()

    if len(content) > 2000:
        return "Unusually long comment"

    if len(
        re.findall(
            r"https?://|www\.",
            content.lower(),
        )
    ) >= 3:
        return "Multiple links detected"

    if re.search(r"(.)\1{9,}", content):
        return "Repeated characters detected"

    for row in recent_comments:
        if (
            row.get("comment", "").strip().lower()
            == content.lower()
        ):
            return "Repeated comment detected"

    return None


def _submit_comment(
    supabase,
    post_id,
    user_id,
    comment,
    parent_comment_id=None,
):
    comment = comment.strip()

    if not comment:
        st.warning(
            "Please write a comment first."
        )
        return

    if len(comment) > 2000:
        st.warning(
            "Your comment is too long."
        )
        return

    try:
        recent = (
            supabase.table("action_post_comments")
            .select("comment")
            .eq("post_id", post_id)
            .order("created_at", desc=True)
            .limit(5)
            .execute()
        )

        reason = _spam_reason(
            comment,
            _rows(recent),
        )

        supabase.table("action_post_comments").insert({
            "post_id": post_id,
            "user_id": user_id,
            "comment": comment,
            "parent_comment_id": parent_comment_id,
            "is_flagged": bool(reason),
            "flag_reason": reason,
            "moderation_status": "visible",
        }).execute()

        if reason:
            st.info(
                "Your comment was submitted and flagged "
                "for moderator review."
            )

        else:
            st.success("Comment added.")

        st.rerun()

    except Exception as error:
        st.error(
            f"Could not add comment: {error}"
        )


def _delete_own_comment(
    supabase,
    comment_id,
    user_id,
):
    try:
        (
            supabase.table("action_post_comments")
            .delete()
            .eq("id", comment_id)
            .eq("user_id", user_id)
            .execute()
        )

        st.rerun()

    except Exception as error:
        st.error(
            f"Could not delete comment: {error}"
        )


def _moderator_remove_comment(
    supabase,
    comment_id,
):
    try:
        (
            supabase.table("action_post_comments")
            .update({"moderation_status": "removed"})
            .eq("id", comment_id)
            .execute()
        )

        st.success("Comment removed.")
        st.rerun()

    except Exception as error:
        st.error(
            f"Could not remove comment: {error}"
        )


def _comment_options(
    supabase,
    comment,
    user_id,
    user_role,
):
    comment_id = comment["id"]
    author_id = comment.get("user_id")

    with st.popover("⋯"):
        st.caption("Comment options")

        if str(author_id) == str(user_id):

            if st.button(
                "🗑️ Delete comment",
                key=f"delete_comment_{comment_id}",
                use_container_width=True,
            ):
                _delete_own_comment(
                    supabase,
                    comment_id,
                    user_id,
                )

        else:

            if st.button(
                "Hide comment",
                key=f"hide_comment_{comment_id}",
                use_container_width=True,
            ):
                _hide_comment(
                    supabase,
                    comment_id,
                    user_id,
                )

        st.divider()

        st.markdown("**Report comment**")

        _report_form(
            supabase,
            user_id,
            comment_id=comment_id,
            key=f"comment_report_{comment_id}",
        )

        if _is_moderator(user_role):
            st.divider()

            if st.button(
                "🛡️ Moderator: remove comment",
                key=f"moderator_remove_{comment_id}",
                use_container_width=True,
            ):
                _moderator_remove_comment(
                    supabase,
                    comment_id,
                )


def _show_one_comment(
    supabase,
    comment,
    replies,
    names,
    user_id,
    user_role,
    hidden_ids,
):
    comment_id = comment["id"]
    comment_key = str(comment_id)

    author_id = str(comment.get("user_id") or "")

    if comment_key in hidden_ids:
        st.caption(
            "You have hidden this comment."
        )

        if st.button(
            "Show comment",
            key=f"unhide_{comment_id}",
        ):
            _unhide_comment(
                supabase,
                comment_id,
                user_id,
            )

        return

    if comment.get("moderation_status") != "visible":
        return

    author_col, menu_col = st.columns([.88, .12])

    with author_col:
        st.markdown(
            f'<div class="gallery-comment-author">'
            f'{html.escape(names.get(author_id, "EcoLoop Member"))}'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="gallery-comment-time">'
            f'{_format_timestamp(comment.get("created_at"))}'
            f'</div>',
            unsafe_allow_html=True,
        )

    with menu_col:
        _comment_options(
            supabase,
            comment,
            user_id,
            user_role,
        )

    st.markdown(
        '<div class="gallery-comment-text">',
        unsafe_allow_html=True,
    )

    st.write(comment.get("comment", ""))

    st.markdown(
        "</div>",
        unsafe_allow_html=True,
    )

    visible_replies = [
        reply for reply in replies
        if (
            str(reply.get("id")) not in hidden_ids
            and reply.get("moderation_status") == "visible"
        )
    ]

    if visible_replies:
        st.caption(
            f"↳ {len(visible_replies)} replies"
        )

        for reply in visible_replies:
            reply_author = str(
                reply.get("user_id") or ""
            )

            with st.container():
                st.markdown(
                    '<div class="gallery-reply">',
                    unsafe_allow_html=True,
                )

                cols = st.columns([.88, .12])

                with cols[0]:
                    st.markdown(
                        f"**{html.escape(names.get(reply_author, 'EcoLoop Member'))}**"
                    )

                    st.caption(
                        _format_timestamp(
                            reply.get("created_at")
                        )
                    )

                with cols[1]:
                    _comment_options(
                        supabase,
                        reply,
                        user_id,
                        user_role,
                    )

                st.write(
                    reply.get("comment", "")
                )

                st.markdown(
                    "</div>",
                    unsafe_allow_html=True,
                )

    with st.expander("↩ Reply"):
        reply_text = st.text_area(
            "Write a reply",
            key=f"reply_text_{comment_id}",
            label_visibility="collapsed",
            placeholder="Write your reply...",
        )

        if st.button(
            "Send reply",
            key=f"send_reply_{comment_id}",
            type="primary",
        ):
            _submit_comment(
                supabase,
                comment.get("post_id"),
                user_id,
                reply_text,
                parent_comment_id=comment_id,
            )


def _show_comments(
    supabase,
    post_id,
    user_id,
    user_role,
):
    st.markdown(
        '<div class="gallery-section-label">'
        '💬 Comments</div>',
        unsafe_allow_html=True,
    )

    try:
        result = (
            supabase.table("action_post_comments")
            .select("*")
            .eq("post_id", post_id)
            .order("created_at", desc=False)
            .execute()
        )

        comments = _rows(result)

    except Exception as error:
        st.error(
            f"Could not load comments: {error}"
        )
        comments = []

    roots = [
        row for row in comments
        if (
            not row.get("parent_comment_id")
            and row.get("moderation_status") == "visible"
        )
    ]

    replies_by_parent = {}

    for row in comments:
        parent = row.get("parent_comment_id")

        if parent:
            replies_by_parent.setdefault(
                str(parent),
                [],
            ).append(row)

    names = _profile_names(
        supabase,
        [row.get("user_id") for row in comments],
    )

    hidden_ids = _hidden_comment_ids(
        supabase,
        user_id,
    )

    if not roots:
        st.caption(
            "No comments yet. Start the conversation."
        )

    else:
        for comment in roots[:2]:
            _show_one_comment(
                supabase,
                comment,
                replies_by_parent.get(
                    str(comment["id"]),
                    [],
                ),
                names,
                user_id,
                user_role,
                hidden_ids,
            )

        if len(roots) > 2:
            with st.expander(
                f"View all {len(roots)} comments"
            ):
                for comment in roots[2:]:
                    _show_one_comment(
                        supabase,
                        comment,
                        replies_by_parent.get(
                            str(comment["id"]),
                            [],
                        ),
                        names,
                        user_id,
                        user_role,
                        hidden_ids,
                    )

    with st.form(
        f"new_comment_form_{post_id}",
        clear_on_submit=True,
    ):
        new_comment = st.text_input(
            "Add a comment",
            placeholder="Write a comment...",
        )

        submitted = st.form_submit_button(
            "Post comment",
            use_container_width=True,
        )

        if submitted:
            _submit_comment(
                supabase,
                post_id,
                user_id,
                new_comment,
            )


# ============================================================
# POST DELETION
# ============================================================

def _media_path_is_referenced(
    supabase,
    path,
):
    """
    Protect media used by reposts or other posts.

    If a reference check fails, return True so the file is
    retained rather than accidentally deleting shared media.
    """

    try:
        legacy_refs = (
            supabase.table("action_posts")
            .select("id")
            .eq("image_path", path)
            .limit(1)
            .execute()
        )

        if _rows(legacy_refs):
            return True

    except Exception:
        return True

    try:
        json_refs = (
            supabase.table("action_posts")
            .select("id")
            .contains(
                "media_items",
                [{"path": path}],
            )
            .limit(1)
            .execute()
        )

        if _rows(json_refs):
            return True

    except Exception:
        # If JSON reference checking is unavailable,
        # keep the storage object for safety.
        return True

    return False


def _delete_post(
    supabase,
    post,
    user_id,
):
    post_id = post["id"]

    try:
        paths = list({
            item["path"]
            for item in _media_items(post)
            if item.get("path")
        })

        (
            supabase.table("action_posts")
            .delete()
            .eq("id", post_id)
            .execute()
        )

        safe_to_remove = []

        for path in paths:
            if not _media_path_is_referenced(
                supabase,
                path,
            ):
                safe_to_remove.append(path)

        if safe_to_remove:
            try:
                supabase.storage.from_(BUCKET).remove(
                    safe_to_remove
                )
            except Exception:
                pass

        st.success("Post deleted.")
        st.rerun()

    except Exception as error:
        st.error(
            f"Could not delete post: {error}"
        )


# ============================================================
# POST OPTIONS
# ============================================================

def _post_tools(
    supabase,
    post,
    user_id,
    user_role,
):
    post_id = post["id"]

    owner = (
        str(post.get("user_id"))
        == str(user_id)
    )

    moderator = _is_moderator(user_role)

    with st.popover("⋯ Post options"):
        st.caption("Post options")

        st.markdown("**Report this post**")

        _report_form(
            supabase,
            user_id,
            post_id=post_id,
            key=f"post_report_{post_id}",
        )

        if owner:
            st.divider()

            st.markdown("**Edit your post**")

            new_caption = st.text_area(
                "Edit caption",
                value=post.get("caption", ""),
                key=f"edit_caption_{post_id}",
            )

            if st.button(
                "Save caption",
                key=f"save_caption_{post_id}",
                use_container_width=True,
            ):

                if not new_caption.strip():
                    st.warning(
                        "A post caption cannot be empty."
                    )

                else:
                    try:
                        (
                            supabase.table("action_posts")
                            .update({
                                "caption": new_caption.strip()
                            })
                            .eq("id", post_id)
                            .eq("user_id", user_id)
                            .execute()
                        )

                        st.success("Caption updated.")
                        st.rerun()

                    except Exception as error:
                        st.error(
                            f"Could not update caption: {error}"
                        )

            st.divider()

            public_preview = st.checkbox(
                "Allow public preview",
                value=bool(post.get("public_preview")),
                key=f"preview_{post_id}",
            )

            if st.button(
                "Save preview setting",
                key=f"save_preview_{post_id}",
                use_container_width=True,
            ):
                try:
                    (
                        supabase.table("action_posts")
                        .update({
                            "public_preview": public_preview
                        })
                        .eq("id", post_id)
                        .eq("user_id", user_id)
                        .execute()
                    )

                    st.success(
                        "Preview setting updated."
                    )

                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Could not update setting: {error}"
                    )

        if moderator:
            st.divider()

            if st.button(
                "🛡️ Remove post from public feed",
                key=f"remove_post_{post_id}",
                use_container_width=True,
            ):
                try:
                    (
                        supabase.table("action_posts")
                        .update({"status": "removed"})
                        .eq("id", post_id)
                        .execute()
                    )

                    st.success("Post removed.")
                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Could not remove post: {error}"
                    )

        if owner or moderator:
            st.divider()

            st.markdown("**Delete post**")

            st.caption(
                "This permanently deletes the post."
            )

            confirm_delete = st.checkbox(
                "Confirm permanent deletion",
                key=f"confirm_delete_{post_id}",
            )

            if st.button(
                "🗑️ Delete post",
                key=f"delete_post_{post_id}",
                disabled=not confirm_delete,
                use_container_width=True,
            ):
                _delete_post(
                    supabase,
                    post,
                    user_id,
                )


# ============================================================
# MODERATOR REPORT QUEUE
# ============================================================

def _moderator_report_queue(
    supabase,
    user_role,
    user_id,
):
    if not _is_moderator(user_role):
        return

    with st.expander(
        "🛡️ Community moderation reports"
    ):

        try:
            result = (
                supabase.table("action_gallery_reports")
                .select("*")
                .eq("status", "pending")
                .order("created_at", desc=True)
                .execute()
            )

            reports = _rows(result)

        except Exception as error:
            st.error(
                f"Could not load reports: {error}"
            )
            return

        if not reports:
            st.success(
                "There are no pending reports."
            )
            return

        for report in reports:
            with st.container(border=True):

                st.markdown(
                    f"**Report reason:** {report.get('reason')}"
                )

                st.write(
                    report.get("details")
                    or "No extra details."
                )

                st.caption(
                    _format_timestamp(
                        report.get("created_at")
                    )
                )

                if report.get("post_id"):
                    st.caption(
                        f"Reported post: {report['post_id']}"
                    )

                if report.get("comment_id"):
                    st.caption(
                        f"Reported comment: {report['comment_id']}"
                    )

                review_data = {
                    "reviewed_by": user_id,
                    "reviewed_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                }

                cols = st.columns(2)

                with cols[0]:
                    if st.button(
                        "Mark reviewed",
                        key=f"review_report_{report['id']}",
                        use_container_width=True,
                    ):
                        try:
                            (
                                supabase.table("action_gallery_reports")
                                .update({
                                    **review_data,
                                    "status": "reviewed",
                                })
                                .eq("id", report["id"])
                                .execute()
                            )

                            st.rerun()

                        except Exception as error:
                            st.error(str(error))

                with cols[1]:
                    if st.button(
                        "Dismiss",
                        key=f"dismiss_report_{report['id']}",
                        use_container_width=True,
                    ):
                        try:
                            (
                                supabase.table("action_gallery_reports")
                                .update({
                                    **review_data,
                                    "status": "dismissed",
                                })
                                .eq("id", report["id"])
                                .execute()
                            )

                            st.rerun()

                        except Exception as error:
                            st.error(str(error))

                if report.get("post_id"):
                    if st.button(
                        "Remove reported post",
                        key=f"remove_reported_post_{report['id']}",
                        use_container_width=True,
                    ):
                        try:
                            (
                                supabase.table("action_posts")
                                .update({"status": "removed"})
                                .eq("id", report["post_id"])
                                .execute()
                            )

                            (
                                supabase.table("action_gallery_reports")
                                .update({
                                    **review_data,
                                    "status": "action_taken",
                                })
                                .eq("id", report["id"])
                                .execute()
                            )

                            st.success("Post removed.")
                            st.rerun()

                        except Exception as error:
                            st.error(str(error))

                if report.get("comment_id"):
                    if st.button(
                        "Remove reported comment",
                        key=f"remove_reported_comment_{report['id']}",
                        use_container_width=True,
                    ):
                        try:
                            (
                                supabase.table("action_post_comments")
                                .update({
                                    "moderation_status": "removed"
                                })
                                .eq("id", report["comment_id"])
                                .execute()
                            )

                            (
                                supabase.table("action_gallery_reports")
                                .update({
                                    **review_data,
                                    "status": "action_taken",
                                })
                                .eq("id", report["id"])
                                .execute()
                            )

                            st.success("Comment removed.")
                            st.rerun()

                        except Exception as error:
                            st.error(str(error))


# ============================================================
# DISPLAY MEDIA
# ============================================================

def _display_media(supabase, post):
    items = _media_items(post)

    if not items:
        return

    if len(items) == 1:
        item = items[0]

        url = _signed_media_url(
            supabase,
            item["path"],
        )

        if not url:
            st.caption(
                "Media is currently unavailable."
            )
            return

        if item.get("type") == "video":
            st.video(url)

        else:
            st.image(
                url,
                use_container_width=True,
            )

        return

    for start in range(0, len(items), 2):
        cols = st.columns(2)

        for offset, item in enumerate(
            items[start:start + 2]
        ):
            with cols[offset]:

                url = _signed_media_url(
                    supabase,
                    item.get("path"),
                )

                if not url:
                    st.caption(
                        "This photo is unavailable."
                    )
                    continue

                if item.get("type") == "video":
                    st.video(url)

                else:
                    st.image(
                        url,
                        use_container_width=True,
                    )


# ============================================================
# POST DISPLAY
# ============================================================

def _display_post(
    supabase,
    post,
    user_id,
    user_name,
    user_role,
    names,
    group_names=None,
):
    post_id = post["id"]

    author_id = str(
        post.get("user_id") or ""
    )

    author_name = names.get(
        author_id,
        "EcoLoop Member",
    )

    if post.get("author_type") == "group":
        author_name = (
            (group_names or {}).get(
                post.get("group_id"),
                author_name,
            )
        )

    is_repost = bool(
        post.get("is_repost")
    )

    already_reposted = (
        _has_reposted(
            supabase,
            post_id,
            user_id,
        )
        if not is_repost
        else False
    )

    # POST HEADER
    header_cols = st.columns([.84, .16])

    with header_cols[0]:
        st.markdown(
            f'<div class="gallery-author">'
            f'🌿 {html.escape(author_name)}'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="gallery-meta">'
            f'{html.escape(post.get("category", "Community action"))}'
            f' · {_format_timestamp(post.get("created_at"))}'
            f'</div>',
            unsafe_allow_html=True,
        )

    with header_cols[1]:
        _post_tools(
            supabase,
            post,
            user_id,
            user_role,
        )

    if is_repost:
        original_author = (
            (post.get("social_handles") or {})
            .get(
                "original_author_name",
                "EcoLoop Member",
            )
        )

        st.caption(
            f"🔁 Reposted from {original_author}"
        )

    if post.get("location"):
        st.caption(
            f"📍 {post['location']}"
        )

    # CAPTION
    st.markdown(
        f'<div class="gallery-caption">'
        f'{html.escape(post.get("caption", ""))}'
        f'</div>',
        unsafe_allow_html=True,
    )

    # MEDIA
    _display_media(
        supabase,
        post,
    )

    # RECORD VIEW
    _record_view(
        supabase,
        post_id,
        user_id,
    )

    # REACTIONS
    _show_reactions(
        supabase,
        post_id,
        user_id,
    )

    counts = _reaction_counts(
        supabase,
        post_id,
    )

    total_reactions = sum(counts.values())

    # SOCIAL ACTIONS
    action_cols = st.columns([1.2, 1, 1])

    with action_cols[0]:

        if is_repost:
            st.button(
                "Repost unavailable",
                key=f"repost_{post_id}",
                disabled=True,
                use_container_width=True,
            )

        elif already_reposted:
            st.button(
                "✓ Reposted",
                key=f"repost_{post_id}",
                disabled=True,
                use_container_width=True,
            )

        elif st.button(
            "🔁 Repost",
            key=f"repost_{post_id}",
            use_container_width=True,
        ):
            _repost_post(
                supabase,
                post,
                user_id,
                user_name,
            )

    with action_cols[1]:
        with st.popover(
            "↗ Share",
            use_container_width=True,
        ):
            _share_post(
                supabase,
                post,
                user_id,
            )

    with action_cols[2]:
        st.caption(
            f"💬 {total_reactions} reactions"
        )

    # COMMENTS
    _show_comments(
        supabase,
        post_id,
        user_id,
        user_role,
    )

    st.divider()


# ============================================================
# LOCATION DISCOVERY
# ============================================================

def _location_options(posts):
    locations = set()

    for post in posts:
        location = _safe_text(
            post.get("location")
        )

        if location:
            locations.add(location)

    return sorted(
        locations,
        key=str.lower,
    )


def _filter_posts_by_location(
    posts,
    selected_location,
):
    if selected_location == "All locations":
        return posts

    return [
        post for post in posts
        if (
            _safe_text(post.get("location"))
            == selected_location
        )
    ]


def _show_location_discovery(posts):
    locations = _location_options(posts)

    if not locations:
        st.caption(
            "Location discovery will appear as members "
            "publish actions using their registered location."
        )
        return

    st.markdown("### 📍 Explore by Location")

    location_counts = {}

    for post in posts:
        location = _safe_text(
            post.get("location")
        )

        if location:
            location_counts[location] = (
                location_counts.get(location, 0) + 1
            )

    cols = st.columns(2)

    for index, location in enumerate(locations):
        with cols[index % 2]:

            st.markdown(
                f'<div class="gallery-location">'
                f'<strong>📍 {html.escape(location)}</strong><br>'
                f'<span style="opacity:.7;font-size:.82rem">'
                f'{location_counts.get(location, 0)} actions'
                f'</span></div>',
                unsafe_allow_html=True,
            )


# ============================================================
# FEED DISCOVERY
# ============================================================

def _engagement_score(
    supabase,
    post_id,
):
    """
    Top Actions ranks community engagement.
    It does not claim to measure verified environmental impact.
    """

    reactions = 0
    comments = 0

    try:
        result = (
            supabase.table("action_post_reactions")
            .select("id")
            .eq("post_id", post_id)
            .execute()
        )

        reactions = len(_rows(result))

    except Exception:
        pass

    try:
        result = (
            supabase.table("action_post_comments")
            .select("id")
            .eq("post_id", post_id)
            .eq("moderation_status", "visible")
            .execute()
        )

        comments = len(_rows(result))

    except Exception:
        pass

    return reactions + comments


def _sort_posts(
    posts,
    feed_mode,
    supabase,
):
    if feed_mode == "Top Actions":

        scored = [
            (
                _engagement_score(
                    supabase,
                    post["id"],
                ),
                index,
                post,
            )
            for index, post in enumerate(posts)
        ]

        scored.sort(
            key=lambda item: (
                item[0],
                item[1],
            ),
            reverse=True,
        )

        return [
            item[2]
            for item in scored
        ]

    return sorted(
        posts,
        key=lambda post: (
            post.get("created_at") or ""
        ),
        reverse=True,
    )


# ============================================================
# MAIN ACTION GALLERY
# ============================================================

def render_action_gallery(
    supabase,
    user_id,
    user_name="EcoLoop Member",
    user_role="member",
):
    _inject_gallery_styles()

    st.title("🌍 Action Gallery")

    st.markdown(
        '<div class="gallery-intro">'
        'Discover community environmental action, '
        'share your work and celebrate positive change.'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="gallery-brand">'
        'Powered by Next Gen Impact Hub (NGIH)'
        '</div>',
        unsafe_allow_html=True,
    )

    if st.session_state.pop(
        "gallery_publish_success",
        False,
    ):
        st.success(
            "Your action has been published successfully!"
        )

    st.divider()

    # SIMPLIFIED COMPOSER
    _post_creation_form(
        supabase,
        user_id,
    )

    st.divider()

    # LOAD POSTS
    try:
        result = (
            supabase.table("action_posts")
            .select("*")
            .eq("status", "published")
            .order("created_at", desc=True)
            .execute()
        )

        all_posts = _rows(result)

    except Exception as error:
        st.error(
            f"Could not load the Action Gallery: {error}"
        )
        return

    if not all_posts:
        st.info(
            "No community actions have been published yet. "
            "Be the first to share one!"
        )

        if _is_moderator(user_role):
            _moderator_report_queue(
                supabase,
                user_role,
                user_id,
            )

        return

    # REGISTERED LOCATION FALLBACK FOR OLDER POSTS
    all_posts = _enrich_post_locations(
        supabase,
        all_posts,
    )

    # DISCOVERY AREAS
    _show_location_discovery(
        all_posts,
    )

    st.divider()

    st.markdown(
        "### 🌱 Discover Community Actions"
    )

    filter_cols = st.columns(2)

    with filter_cols[0]:
        selected_category = st.selectbox(
            "Action Category",
            ["All categories"] + CATEGORIES,
            key="gallery_category_filter",
        )

    with filter_cols[1]:
        feed_mode = st.selectbox(
            "Explore",
            [
                "Latest Actions",
                "Top Actions",
            ],
            key="gallery_feed_mode",
        )

    locations = (
        ["All locations"]
        + _location_options(all_posts)
    )

    selected_location = st.selectbox(
        "Explore by city or location",
        locations,
        key="gallery_location_filter",
    )

    # FILTER POSTS
    posts = list(all_posts)

    if selected_category != "All categories":
        posts = [
            post for post in posts
            if (
                post.get("category")
                == selected_category
            )
        ]

    posts = _filter_posts_by_location(
        posts,
        selected_location,
    )

    # Keep legacy group posts visible.
    # New group publishing is not offered here.
    posts = _sort_posts(
        posts,
        feed_mode,
        supabase,
    )

    st.caption(
        f"{len(posts)} community action(s) · {feed_mode}"
    )

    if feed_mode == "Top Actions":
        st.caption(
            "Ranked by community engagement "
            "(reactions and comments), not independently "
            "measured environmental impact."
        )

    if not posts:
        st.info(
            "No actions match these filters. "
            "Try another category or location."
        )

    else:
        names = _profile_names(
            supabase,
            [
                post.get("user_id")
                for post in posts
            ],
        )

        for post in posts:
            _display_post(
                supabase,
                post,
                user_id,
                user_name,
                user_role,
                names,
                {},
            )

    # MODERATOR TOOLS
    if _is_moderator(user_role):
        st.divider()

        _moderator_report_queue(
            supabase,
            user_role,
            user_id,
        )

    st.divider()

    st.caption(
        "EcoLoop Node • Next Gen Impact Hub (NGIH)"
    )
