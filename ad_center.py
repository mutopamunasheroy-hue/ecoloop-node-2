
"""
ECOLOOP NODE — CENTRAL ADVERTISING API
======================================

Purpose:
    Central advertising engine for EcoLoop.

Responsibilities:
    1. Advertisement creation and management.
    2. Image and video uploads.
    3. Advertisement approval and moderation.
    4. Placement management.
    5. User-specific advertisement rotation.
    6. Impression and click tracking.
    7. Advertisement reporting.
    8. Automatic report-threshold pausing.
    9. Advertiser enquiries.
    10. Advertising rates and subscription records.
    11. Home placement fallback.

Database tables and Storage bucket will be created
in Supabase after this Python module is completed.

No advertisement categories.
No compulsory descriptions.
No social-media-style status posts.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse
from hashlib import sha256
from typing import Optional
import mimetypes
import random
import uuid
import re


# ============================================================
# 1. CONFIGURATION
# ============================================================

TABLE_ADVERTISEMENTS = "advertisements"
TABLE_IMPRESSIONS = "advertisement_impressions"
TABLE_CLICKS = "advertisement_clicks"
TABLE_REPORTS = "advertisement_reports"
TABLE_ENQUIRIES = "advertiser_enquiries"
TABLE_RATES = "advertising_rates"
TABLE_SUBSCRIPTIONS = "advertising_subscriptions"
TABLE_PROFILES = "profiles"

STORAGE_BUCKET = "advertisement-media"

ROLE_SUPER_ADMIN = "super_admin"
ROLE_SUPER_USER = "super_user"
ROLE_ADMIN = "admin"
ROLE_USER = "user"

PROMOTION_LABELS = {
    "SPONSORED",
    "ADVERTISEMENT",
    "CAMPAIGN",
}

CREATIVE_FORMATS = {
    "image",
    "video",
}

PLACEMENTS = {
    "home",
    "ecoloop",
    "community",
    "learn_grow",
    "ecoloop_market",
}

DESTINATION_TYPES = {
    "website",
    "whatsapp",
    "telephone",
    "tiktok",
    "youtube",
    "x",
    "other",
    "group_invite",
    "app_download",
}

AD_STATUSES = {
    "pending",
    "active",
    "paused",
    "rejected",
    "archived",
    "expired",
}

APPROVAL_STATUSES = {
    "pending",
    "approved",
    "rejected",
}

MAX_PLACEMENTS = 3

MIN_VIDEO_SECONDS = 30
MAX_VIDEO_SECONDS = 60
VIDEO_SKIP_AFTER_SECONDS = 10

IMAGE_DISPLAY_SECONDS = 5

DEFAULT_REPORT_THRESHOLD = 5
DEFAULT_FREQUENCY_CAP_HOURS = 24

MAX_MEDIA_SIZE_MB = 100

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
}

ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/webm",
    "video/quicktime",
}

REPORT_REASONS = {
    "inappropriate",
    "misleading",
    "broken_destination",
    "copyright_concern",
    "spam",
    "other",
}

HOME_FALLBACK = {
    "type": "advertise_with_ecoloop",
    "label": "ADVERTISE WITH ECOLOOP",
    "headline": "Have something worth sharing?",
    "message": (
        "Promote your business, music, creative work, "
        "product, event or campaign through EcoLoop."
    ),
    "action_label": "Ask EcoLoop Assistant",
    "action": "open_ecoloop_assistant",
}


# ============================================================
# 2. GENERAL HELPERS
# ============================================================

class AdCenterError(Exception):
    """Central Ad Center exception."""


def utc_now():
    return datetime.now(timezone.utc)


def iso_now():
    return utc_now().isoformat()


def parse_datetime(value):
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )
        except (ValueError, TypeError):
            raise AdCenterError("Invalid date or time.")

    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)

    return result.astimezone(timezone.utc)


def response_data(response):
    return getattr(response, "data", None) or []


def require_actor(actor):
    if not isinstance(actor, dict):
        raise AdCenterError("A signed-in user is required.")

    user_id = actor.get("id")
    role = actor.get("role")

    if not user_id or not role:
        raise AdCenterError("User identity or role is missing.")

    return str(user_id), str(role)


def is_super_admin(actor):
    return require_actor(actor)[1] == ROLE_SUPER_ADMIN


def is_ad_creator(actor):
    _, role = require_actor(actor)

    return role in {
        ROLE_SUPER_ADMIN,
        ROLE_SUPER_USER,
    }


def can_manage_ad(actor, advertisement):
    user_id, role = require_actor(actor)

    if role == ROLE_SUPER_ADMIN:
        return True

    if role == ROLE_SUPER_USER:
        return str(advertisement.get("submitted_by")) == user_id

    return False


def require_super_admin(actor):
    if not is_super_admin(actor):
        raise AdCenterError(
            "Only the primary super_admin can perform this action."
        )


def safe_count(client, table, advertisement_id):
    result = (
        client.table(table)
        .select("id")
        .eq("advertisement_id", advertisement_id)
        .execute()
    )

    return len(response_data(result))


# ============================================================
# 3. DESTINATION VALIDATION
# ============================================================

def validate_destination(destination_type, destination_url):

    if not destination_url:
        return None, None

    destination_type = str(
        destination_type or "website"
    ).lower().strip()

    destination_url = str(destination_url).strip()

    if destination_type not in DESTINATION_TYPES:
        raise AdCenterError("Unsupported destination type.")

    if destination_type == "telephone":

        if not re.fullmatch(r"tel:\+?[0-9]{6,20}", destination_url):
            raise AdCenterError(
                "Enter a valid telephone destination."
            )

        return destination_type, destination_url

    parsed = urlparse(destination_url)

    if parsed.scheme != "https" or not parsed.netloc:
        raise AdCenterError(
            "External destinations must use a valid HTTPS link."
        )

    if destination_type == "whatsapp":
        if parsed.netloc.lower() not in {
            "wa.me",
            "api.whatsapp.com",
        }:
            raise AdCenterError("Invalid WhatsApp destination.")

    if destination_type == "tiktok":
        if parsed.netloc.lower() not in {
            "tiktok.com",
            "www.tiktok.com",
        }:
            raise AdCenterError("Invalid TikTok destination.")

    if destination_type == "youtube":
        if parsed.netloc.lower() not in {
            "youtube.com",
            "www.youtube.com",
            "youtu.be",
        }:
            raise AdCenterError("Invalid YouTube destination.")

    if destination_type == "x":
        if parsed.netloc.lower() not in {
            "x.com",
            "www.x.com",
            "twitter.com",
            "www.twitter.com",
        }:
            raise AdCenterError("Invalid X destination.")

    return destination_type, destination_url


# ============================================================
# 4. ADVERTISEMENT VALIDATION
# ============================================================

def validate_advertisement(payload):

    if not isinstance(payload, dict):
        raise AdCenterError("Advertisement information is required.")

    label = str(
        payload.get("promotion_label", "")
    ).upper().strip()

    if label not in PROMOTION_LABELS:
        raise AdCenterError(
            "Choose SPONSORED, ADVERTISEMENT or CAMPAIGN."
        )

    creative_format = str(
        payload.get("creative_format", "")
    ).lower().strip()

    if creative_format not in CREATIVE_FORMATS:
        raise AdCenterError(
            "Choose an image or video advertisement."
        )

    media_url = str(
        payload.get("media_url", "")
    ).strip()

    if not media_url:
        raise AdCenterError(
            "An advertisement image or video is required."
        )

    media_parsed = urlparse(media_url)

    if (
        media_parsed.scheme != "https"
        or not media_parsed.netloc
    ):
        raise AdCenterError("Invalid advertisement media URL.")

    placements = payload.get("placements")

    if not isinstance(placements, (list, tuple, set)):
        raise AdCenterError("Select advertisement placements.")

    placements = list(dict.fromkeys(placements))

    if not placements:
        raise AdCenterError(
            "Select at least one advertisement placement."
        )

    if len(placements) > MAX_PLACEMENTS:
        raise AdCenterError(
            "An advertisement can use a maximum of three placements."
        )

    invalid = set(placements) - PLACEMENTS

    if invalid:
        raise AdCenterError(
            "One or more selected placements are invalid."
        )

    video_duration = None

    if creative_format == "video":

        try:
            video_duration = int(
                payload.get("video_duration_seconds")
            )
        except (TypeError, ValueError):
            raise AdCenterError(
                "A valid video duration is required."
            )

        if not MIN_VIDEO_SECONDS <= video_duration <= MAX_VIDEO_SECONDS:
            raise AdCenterError(
                "Videos must be between 30 and 60 seconds."
            )

    destination_type, destination_url = validate_destination(
        payload.get("destination_type"),
        payload.get("destination_url"),
    )

    starts_at = parse_datetime(payload.get("starts_at"))
    ends_at = parse_datetime(payload.get("ends_at"))

    if ends_at <= starts_at:
        raise AdCenterError(
            "The end date must be after the start date."
        )

    return {
        "promotion_label": label,
        "creative_format": creative_format,
        "media_url": media_url,
        "video_duration_seconds": video_duration,
        "placements": placements,
        "destination_type": destination_type,
        "destination_url": destination_url,
        "starts_at": starts_at.isoformat(),
        "ends_at": ends_at.isoformat(),
    }


# ============================================================
# 5. MEDIA UPLOAD
# ============================================================

def upload_ad_media(
    client,
    actor,
    file_bytes,
    filename,
    content_type,
):
    """
    Uploads an image or video into the Ad Center storage bucket.

    Storage bucket will be configured in Supabase later.
    """

    if not is_ad_creator(actor):
        raise AdCenterError(
            "You cannot upload advertisement media."
        )

    if not file_bytes:
        raise AdCenterError("No media file was supplied.")

    if not isinstance(file_bytes, bytes):
        raise AdCenterError("Media must be supplied as bytes.")

    size_mb = len(file_bytes) / (1024 * 1024)

    if size_mb > MAX_MEDIA_SIZE_MB:
        raise AdCenterError(
            f"Media cannot exceed {MAX_MEDIA_SIZE_MB} MB."
        )

    content_type = str(content_type).lower().strip()

    if content_type not in (
        ALLOWED_IMAGE_TYPES | ALLOWED_VIDEO_TYPES
    ):
        raise AdCenterError(
            "Unsupported image or video format."
        )

    extension = Path(filename or "").suffix.lower()

    allowed_extensions = {
        ".jpg", ".jpeg", ".png", ".webp", ".gif",
        ".mp4", ".webm", ".mov",
    }

    if extension not in allowed_extensions:
        raise AdCenterError("Unsupported media file extension.")

    if (
        content_type in ALLOWED_IMAGE_TYPES
        and extension not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    ):
        raise AdCenterError("Image extension does not match its type.")

    if (
        content_type in ALLOWED_VIDEO_TYPES
        and extension not in {".mp4", ".webm", ".mov"}
    ):
        raise AdCenterError("Video extension does not match its type.")

    user_id, _ = require_actor(actor)

    storage_path = (
        f"{user_id}/{uuid.uuid4().hex}{extension}"
    )

    try:
        client.storage.from_(STORAGE_BUCKET).upload(
            storage_path,
            file_bytes,
            file_options={
                "content-type": content_type,
                "upsert": "false",
            },
        )

        public_result = (
            client.storage
            .from_(STORAGE_BUCKET)
            .get_public_url(storage_path)
        )

        if isinstance(public_result, dict):
            media_url = public_result.get("publicUrl")
        else:
            media_url = str(public_result)

        if not media_url:
            raise AdCenterError(
                "The uploaded media URL could not be retrieved."
            )

        return {
            "storage_path": storage_path,
            "media_url": media_url,
            "content_type": content_type,
            "size_bytes": len(file_bytes),
        }

    except AdCenterError:
        raise

    except Exception as exc:
        raise AdCenterError(
            f"Advertisement media upload failed: {exc}"
        )


# ============================================================
# 6. CREATE ADVERTISEMENT
# ============================================================

def create_advertisement(client, actor, payload):

    user_id, _ = require_actor(actor)

    if not is_ad_creator(actor):
        raise AdCenterError(
            "You do not have permission to create advertisements."
        )

    validated = validate_advertisement(payload)

    record = {
        **validated,
        "submitted_by": user_id,
        "approval_status": "pending",
        "status": "pending",
        "created_at": iso_now(),
        "updated_at": iso_now(),
    }

    try:
        result = (
            client.table(TABLE_ADVERTISEMENTS)
            .insert(record)
            .execute()
        )

        records = response_data(result)

        if not records:
            raise AdCenterError(
                "Advertisement submission was unsuccessful."
            )

        return records[0]

    except AdCenterError:
        raise

    except Exception as exc:
        raise AdCenterError(
            f"Could not create advertisement: {exc}"
        )


# ============================================================
# 7. RETRIEVE ADVERTISEMENTS
# ============================================================

def get_advertisement(client, advertisement_id):

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .select("*")
        .eq("id", advertisement_id)
        .limit(1)
        .execute()
    )

    records = response_data(result)

    return records[0] if records else None


def list_advertisements(
    client,
    actor,
    approval_status=None,
    ad_status=None,
):

    user_id, role = require_actor(actor)

    if role not in {
        ROLE_SUPER_ADMIN,
        ROLE_SUPER_USER,
    }:
        raise AdCenterError(
            "You cannot access advertisement management."
        )

    query = (
        client.table(TABLE_ADVERTISEMENTS)
        .select("*")
    )

    if role != ROLE_SUPER_ADMIN:
        query = query.eq("submitted_by", user_id)

    if approval_status:
        if approval_status not in APPROVAL_STATUSES:
            raise AdCenterError("Invalid approval status.")

        query = query.eq(
            "approval_status",
            approval_status,
        )

    if ad_status:
        if ad_status not in AD_STATUSES:
            raise AdCenterError("Invalid advertisement status.")

        query = query.eq("status", ad_status)

    result = query.order(
        "created_at",
        desc=True,
    ).execute()

    return response_data(result)


# ============================================================
# 8. EDIT ADVERTISEMENT
# ============================================================

def update_advertisement(
    client,
    actor,
    advertisement_id,
    changes,
):
    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if not can_manage_ad(actor, advertisement):
        raise AdCenterError(
            "You cannot edit this advertisement."
        )

    if advertisement.get("status") == "archived":
        raise AdCenterError(
            "Archived advertisements cannot be edited."
        )

    editable_fields = {
        "promotion_label",
        "creative_format",
        "media_url",
        "video_duration_seconds",
        "placements",
        "destination_type",
        "destination_url",
        "starts_at",
        "ends_at",
    }

    if not isinstance(changes, dict):
        raise AdCenterError("Invalid advertisement changes.")

    unknown_fields = set(changes) - editable_fields

    if unknown_fields:
        raise AdCenterError(
            "One or more submitted fields cannot be edited."
        )

    updated_data = {
        key: advertisement.get(key)
        for key in editable_fields
    }

    updated_data.update(changes)

    validated = validate_advertisement(updated_data)

    # Any material edit returns the advertisement for approval.
    record = {
        **validated,
        "approval_status": "pending",
        "status": "pending",
        "updated_at": iso_now(),
    }

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update(record)
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement could not be updated."
        )

    return records[0]


# ============================================================
# 9. APPROVAL AND REJECTION
# ============================================================

def approve_advertisement(
    client,
    actor,
    advertisement_id,
):

    require_super_admin(actor)

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if advertisement.get("approval_status") != "pending":
        raise AdCenterError(
            "Only pending advertisements can be approved."
        )

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "approval_status": "approved",
            "status": "active",
            "approved_by": require_actor(actor)[0],
            "approved_at": iso_now(),
            "updated_at": iso_now(),
        })
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError("Advertisement approval failed.")

    return records[0]


def reject_advertisement(
    client,
    actor,
    advertisement_id,
    reason=None,
):

    require_super_admin(actor)

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "approval_status": "rejected",
            "status": "rejected",
            "rejection_reason": reason,
            "updated_at": iso_now(),
        })
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError("Advertisement rejection failed.")

    return records[0]


# ============================================================
# 10. PAUSE, RESUME AND ARCHIVE
# ============================================================

def pause_advertisement(
    client,
    actor,
    advertisement_id,
    reason=None,
):

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if not can_manage_ad(actor, advertisement):
        raise AdCenterError(
            "You cannot pause this advertisement."
        )

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "status": "paused",
            "pause_reason": reason,
            "updated_at": iso_now(),
        })
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError("Advertisement could not be paused.")

    return records[0]


def resume_advertisement(
    client,
    actor,
    advertisement_id,
):

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if not can_manage_ad(actor, advertisement):
        raise AdCenterError(
            "You cannot resume this advertisement."
        )

    if advertisement.get("approval_status") != "approved":
        raise AdCenterError(
            "The advertisement must be approved before resuming."
        )

    now = utc_now()

    starts_at = parse_datetime(advertisement["starts_at"])
    ends_at = parse_datetime(advertisement["ends_at"])

    if not starts_at <= now <= ends_at:
        raise AdCenterError(
            "The advertisement is outside its scheduled period."
        )

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "status": "active",
            "pause_reason": None,
            "updated_at": iso_now(),
        })
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement could not be resumed."
        )

    return records[0]


def archive_advertisement(
    client,
    actor,
    advertisement_id,
):

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if not can_manage_ad(actor, advertisement):
        raise AdCenterError(
            "You cannot archive this advertisement."
        )

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "status": "archived",
            "updated_at": iso_now(),
        })
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement could not be archived."
        )

    return records[0]


# ============================================================
# 11. EXPIRE ADVERTISEMENTS
# ============================================================

def expire_advertisements(client):

    now = iso_now()

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "status": "expired",
            "updated_at": now,
        })
        .eq("approval_status", "approved")
        .eq("status", "active")
        .lt("ends_at", now)
        .execute()
    )

    return response_data(result)


# ============================================================
# 12. USER-SPECIFIC ADVERTISEMENT ROTATION
# ============================================================

def get_advertisement_for_user(
    client,
    user_id,
    placement,
    frequency_hours=DEFAULT_FREQUENCY_CAP_HOURS,
):
    """
    Retrieves an eligible advertisement for a placement.

    Different users can receive different advertisements.

    A user will not receive an advertisement again within
    the frequency window when other adverts are available.

    Selection does not use sensitive personal information.
    """

    if placement not in PLACEMENTS:
        raise AdCenterError("Invalid advertisement placement.")

    now = utc_now()
    now_iso = now.isoformat()

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .select("*")
        .eq("approval_status", "approved")
        .eq("status", "active")
        .contains("placements", [placement])
        .lte("starts_at", now_iso)
        .gte("ends_at", now_iso)
        .execute()
    )

    eligible = response_data(result)

    if not eligible:
        return None

    if user_id:

        cutoff = (
            now - timedelta(hours=frequency_hours)
        ).isoformat()

        history_result = (
            client.table(TABLE_IMPRESSIONS)
            .select("advertisement_id")
            .eq("user_id", str(user_id))
            .eq("placement", placement)
            .gte("created_at", cutoff)
            .execute()
        )

        recently_seen = {
            str(item["advertisement_id"])
            for item in response_data(history_result)
            if item.get("advertisement_id")
        }

        unseen = [
            ad for ad in eligible
            if str(ad["id"]) not in recently_seen
        ]

        # Do not repeatedly show the same ad when the user
        # has already seen every currently available advert.
        if not unseen:
            return None

        eligible = unseen

        # Stable user-specific ordering for this rotation window.
        # Different users receive different selection seeds.
        rotation_window = int(
            now.timestamp() // (frequency_hours * 3600)
        )

        seed = sha256(
            f"{user_id}:{placement}:{rotation_window}".encode()
        ).hexdigest()

        generator = random.Random(seed)

        return generator.choice(eligible)

    return random.choice(eligible)


# ============================================================
# 13. HOME ADVERTISEMENT OR FALLBACK
# ============================================================

def get_home_advertisement(
    client,
    user_id=None,
):
    """
    Returns a real eligible Home advertisement.

    If none is available, returns the Advertise with EcoLoop
    promotional fallback instead of an empty ad box.
    """

    advertisement = get_advertisement_for_user(
        client,
        user_id,
        "home",
    )

    if advertisement:
        return {
            "type": "advertisement",
            "advertisement": advertisement,
        }

    return HOME_FALLBACK.copy()


# ============================================================
# 14. IMPRESSION TRACKING
# ============================================================

def record_ad_impression(
    client,
    advertisement_id,
    user_id,
    placement,
):

    if placement not in PLACEMENTS:
        raise AdCenterError("Invalid placement.")

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if advertisement.get("approval_status") != "approved":
        raise AdCenterError(
            "This advertisement is not approved."
        )

    record = {
        "advertisement_id": advertisement_id,
        "user_id": str(user_id) if user_id else None,
        "placement": placement,
        "created_at": iso_now(),
    }

    result = (
        client.table(TABLE_IMPRESSIONS)
        .insert(record)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement impression could not be recorded."
        )

    return records[0]


# ============================================================
# 15. CLICK TRACKING
# ============================================================

def record_ad_click(
    client,
    advertisement_id,
    user_id,
    placement,
):

    if placement not in PLACEMENTS:
        raise AdCenterError("Invalid placement.")

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if advertisement.get("approval_status") != "approved":
        raise AdCenterError(
            "This advertisement is not approved."
        )

    if not advertisement.get("destination_url"):
        raise AdCenterError(
            "This advertisement has no external destination."
        )

    record = {
        "advertisement_id": advertisement_id,
        "user_id": str(user_id) if user_id else None,
        "placement": placement,
        "created_at": iso_now(),
    }

    result = (
        client.table(TABLE_CLICKS)
        .insert(record)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement click could not be recorded."
        )

    return {
        "record": records[0],
        "destination_url": advertisement["destination_url"],
        "destination_type": advertisement["destination_type"],
    }


# ============================================================
# 16. ADVERTISEMENT REPORTING
# ============================================================

def report_advertisement(
    client,
    user_id,
    advertisement_id,
    reason,
    report_threshold=DEFAULT_REPORT_THRESHOLD,
):

    if not user_id:
        raise AdCenterError(
            "Sign in before reporting an advertisement."
        )

    if reason not in REPORT_REASONS:
        raise AdCenterError("Invalid report reason.")

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    existing = (
        client.table(TABLE_REPORTS)
        .select("id")
        .eq("advertisement_id", advertisement_id)
        .eq("user_id", str(user_id))
        .limit(1)
        .execute()
    )

    if response_data(existing):
        raise AdCenterError(
            "You have already reported this advertisement."
        )

    record = {
        "advertisement_id": advertisement_id,
        "user_id": str(user_id),
        "reason": reason,
        "created_at": iso_now(),
    }

    result = (
        client.table(TABLE_REPORTS)
        .insert(record)
        .execute()
    )

    if not response_data(result):
        raise AdCenterError("Report submission failed.")

    report_count = safe_count(
        client,
        TABLE_REPORTS,
        advertisement_id,
    )

    automatically_paused = report_count >= report_threshold

    if automatically_paused:

        client.table(TABLE_ADVERTISEMENTS).update({
            "status": "paused",
            "pause_reason": "report_threshold_reached",
            "updated_at": iso_now(),
        }).eq(
            "id",
            advertisement_id,
        ).execute()

    return {
        "success": True,
        "report_count": report_count,
        "automatically_paused": automatically_paused,
    }


# ============================================================
# 17. REVIEW REPORTS
# ============================================================

def list_advertisement_reports(
    client,
    actor,
    advertisement_id=None,
):

    require_super_admin(actor)

    query = (
        client.table(TABLE_REPORTS)
        .select("*")
    )

    if advertisement_id:
        query = query.eq(
            "advertisement_id",
            advertisement_id,
        )

    result = query.order(
        "created_at",
        desc=True,
    ).execute()

    return response_data(result)


def resolve_advertisement_reports(
    client,
    actor,
    advertisement_id,
    resolution,
):

    require_super_admin(actor)

    allowed = {
        "reinstated",
        "removed",
        "dismissed",
    }

    if resolution not in allowed:
        raise AdCenterError("Invalid report resolution.")

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if resolution == "reinstated":

        if advertisement.get("approval_status") != "approved":
            raise AdCenterError(
                "Only previously approved advertisements can be reinstated."
            )

        now = utc_now()
        starts = parse_datetime(advertisement["starts_at"])
        ends = parse_datetime(advertisement["ends_at"])

        if not starts <= now <= ends:
            raise AdCenterError(
                "The campaign is outside its scheduled period."
            )

        new_status = "active"

    elif resolution == "removed":
        new_status = "archived"

    else:
        new_status = "paused"

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "status": new_status,
            "pause_reason": None,
            "report_resolution": resolution,
            "updated_at": iso_now(),
        })
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement report resolution failed."
        )

    return records[0]


# ============================================================
# 18. ADVERTISEMENT ANALYTICS
# ============================================================

def get_advertisement_analytics(
    client,
    actor,
    advertisement_id,
):

    require_super_admin(actor)

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    impressions = safe_count(
        client,
        TABLE_IMPRESSIONS,
        advertisement_id,
    )

    clicks = safe_count(
        client,
        TABLE_CLICKS,
        advertisement_id,
    )

    reports = safe_count(
        client,
        TABLE_REPORTS,
        advertisement_id,
    )

    click_rate = (
        round((clicks / impressions) * 100, 2)
        if impressions else 0
    )

    return {
        "advertisement_id": advertisement_id,
        "impressions": impressions,
        "clicks": clicks,
        "reports": reports,
        "click_through_rate": click_rate,
    }


def get_ad_center_overview(client, actor):

    require_super_admin(actor)

    ads = response_data(
        client.table(TABLE_ADVERTISEMENTS)
        .select("id,status,approval_status")
        .execute()
    )

    pending = sum(
        1 for ad in ads
        if ad.get("approval_status") == "pending"
    )

    active = sum(
        1 for ad in ads
        if ad.get("status") == "active"
    )

    paused = sum(
        1 for ad in ads
        if ad.get("status") == "paused"
    )

    archived = sum(
        1 for ad in ads
        if ad.get("status") == "archived"
    )

    return {
        "total_advertisements": len(ads),
        "pending_approvals": pending,
        "active_advertisements": active,
        "paused_advertisements": paused,
        "archived_advertisements": archived,
    }


# ============================================================
# 19. ADVERTISER ENQUIRIES
# ============================================================

def submit_advertiser_enquiry(
    client,
    enquiry,
):
    """
    Public enquiry submission.

    Does not create or publish an advertisement.
    """

    if not isinstance(enquiry, dict):
        raise AdCenterError("Enquiry information is required.")

    name = str(enquiry.get("name", "")).strip()
    email = str(enquiry.get("email", "")).strip()
    contact = str(enquiry.get("contact", "")).strip()
    organisation = str(
        enquiry.get("organisation", "")
    ).strip()

    message = str(
        enquiry.get("message", "")
    ).strip()

    if not name:
        raise AdCenterError("Your name is required.")

    if not email or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email,
    ):
        raise AdCenterError("Enter a valid email address.")

    if not message:
        raise AdCenterError(
            "Please provide a brief advertising enquiry."
        )

    record = {
        "name": name,
        "email": email,
        "contact": contact or None,
        "organisation": organisation or None,
        "message": message,
        "status": "new",
        "created_at": iso_now(),
    }

    result = (
        client.table(TABLE_ENQUIRIES)
        .insert(record)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Your advertiser enquiry could not be submitted."
        )

    return records[0]


def list_advertiser_enquiries(
    client,
    actor,
    status=None,
):

    require_super_admin(actor)

    query = (
        client.table(TABLE_ENQUIRIES)
        .select("*")
    )

    if status:
        query = query.eq("status", status)

    result = query.order(
        "created_at",
        desc=True,
    ).execute()

    return response_data(result)


def update_advertiser_enquiry(
    client,
    actor,
    enquiry_id,
    status,
    internal_note=None,
):

    require_super_admin(actor)

    allowed_statuses = {
        "new",
        "contacted",
        "negotiating",
        "accepted",
        "declined",
        "closed",
    }

    if status not in allowed_statuses:
        raise AdCenterError("Invalid enquiry status.")

    result = (
        client.table(TABLE_ENQUIRIES)
        .update({
            "status": status,
            "internal_note": internal_note,
            "updated_at": iso_now(),
        })
        .eq("id", enquiry_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertiser enquiry could not be updated."
        )

    return records[0]


# ============================================================
# 20. ADVERTISING RATES
# ============================================================

def get_advertising_rates(client):

    result = (
        client.table(TABLE_RATES)
        .select("*")
        .eq("is_active", True)
        .order("created_at", desc=True)
        .execute()
    )

    return response_data(result)


def update_advertising_rate(
    client,
    actor,
    rate_id,
    changes,
):

    require_super_admin(actor)

    allowed_fields = {
        "plan_name",
        "plan_type",
        "price",
        "currency",
        "billing_period",
        "is_active",
        "plan_features",
    }

    if not isinstance(changes, dict):
        raise AdCenterError("Invalid rate information.")

    if set(changes) - allowed_fields:
        raise AdCenterError(
            "One or more rate fields cannot be updated."
        )

    if "price" in changes and float(changes["price"]) < 0:
        raise AdCenterError("Price cannot be negative.")

    result = (
        client.table(TABLE_RATES)
        .update({
            **changes,
            "updated_at": iso_now(),
        })
        .eq("id", rate_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError("Advertising rate update failed.")

    return records[0]


def create_advertising_rate(
    client,
    actor,
    plan_name,
    plan_type,
    price,
    currency,
    plan_features=None,
):

    require_super_admin(actor)

    if plan_type not in {
        "individual_creator",
        "business_organisation",
    }:
        raise AdCenterError("Invalid advertising plan type.")

    try:
        price = float(price)
    except (TypeError, ValueError):
        raise AdCenterError("Enter a valid plan price.")

    if price < 0:
        raise AdCenterError("Plan price cannot be negative.")

    record = {
        "plan_name": str(plan_name).strip(),
        "plan_type": plan_type,
        "price": price,
        "currency": str(currency).strip().upper(),
        "billing_period": "monthly",
        "plan_features": plan_features or {},
        "is_active": True,
        "created_at": iso_now(),
        "updated_at": iso_now(),
    }

    result = (
        client.table(TABLE_RATES)
        .insert(record)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError("Advertising plan could not be created.")

    return records[0]


# ============================================================
# 21. ADVERTISING SUBSCRIPTION RECORDS
# ============================================================

def create_advertising_subscription(
    client,
    actor,
    advertiser_name,
    advertiser_email,
    plan_id,
    amount,
    currency,
    payment_reference=None,
):

    require_super_admin(actor)

    if not advertiser_name or not advertiser_email:
        raise AdCenterError(
            "Advertiser name and email are required."
        )

    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise AdCenterError("Invalid subscription amount.")

    if amount < 0:
        raise AdCenterError("Invalid subscription amount.")

    record = {
        "advertiser_name": advertiser_name.strip(),
        "advertiser_email": advertiser_email.strip(),
        "plan_id": plan_id,
        "amount": amount,
        "currency": currency.upper(),
        "billing_period": "monthly",
        "payment_status": "pending",
        "subscription_status": "pending",
        "payment_reference": payment_reference,
        "created_at": iso_now(),
        "updated_at": iso_now(),
    }

    result = (
        client.table(TABLE_SUBSCRIPTIONS)
        .insert(record)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Subscription record could not be created."
        )

    return records[0]


def update_subscription_payment(
    client,
    actor,
    subscription_id,
    payment_status,
):

    require_super_admin(actor)

    if payment_status not in {
        "pending",
        "paid",
        "failed",
        "refunded",
    }:
        raise AdCenterError("Invalid payment status.")

    subscription_status = (
        "active" if payment_status == "paid" else "pending"
    )

    result = (
        client.table(TABLE_SUBSCRIPTIONS)
        .update({
            "payment_status": payment_status,
            "subscription_status": subscription_status,
            "updated_at": iso_now(),
        })
        .eq("id", subscription_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Subscription payment status could not be updated."
        )

    return records[0]


def list_advertising_subscriptions(client, actor):

    require_super_admin(actor)

    result = (
        client.table(TABLE_SUBSCRIPTIONS)
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )

    return response_data(result)


# ============================================================
# 22. PLACEMENT INFORMATION
# ============================================================

def get_available_placements():
    """
    Returns placement identifiers and their display names.
    """

    return [
        {
            "id": "home",
            "name": "Home",
        },
        {
            "id": "ecoloop",
            "name": "EcoLoop",
        },
        {
            "id": "community",
            "name": "Community",
        },
        {
            "id": "learn_grow",
            "name": "Learn & Grow",
        },
        {
            "id": "ecoloop_market",
            "name": "EcoLoop Market",
        },
    ]


def validate_placements(placements):

    if not isinstance(placements, (list, tuple, set)):
        raise AdCenterError("Invalid placement selection.")

    placements = list(dict.fromkeys(placements))

    if not placements or len(placements) > MAX_PLACEMENTS:
        raise AdCenterError(
            "Select between one and three placements."
        )

    if set(placements) - PLACEMENTS:
        raise AdCenterError("Unknown advertisement placement.")

    return placements


# ============================================================
# 23. ADVERTISEMENT DISPLAY SETTINGS
# ============================================================

def get_ad_display_settings(creative_format):

    if creative_format == "video":
        return {
            "autoplay": True,
            "muted": True,
            "allow_sound": True,
            "skip_after_seconds": VIDEO_SKIP_AFTER_SECONDS,
            "minimum_duration_seconds": MIN_VIDEO_SECONDS,
            "maximum_duration_seconds": MAX_VIDEO_SECONDS,
            "show_duration": True,
            "dismissible": True,
        }

    if creative_format == "image":
        return {
            "display_seconds": IMAGE_DISPLAY_SECONDS,
            "dismissible": True,
        }

    raise AdCenterError("Unsupported advertisement format.")


# ============================================================
# 24. ADVERTISEMENT DELIVERY CHECK
# ============================================================

def is_advertisement_deliverable(advertisement, placement):

    if not advertisement:
        return False

    if advertisement.get("approval_status") != "approved":
        return False

    if advertisement.get("status") != "active":
        return False

    if placement not in advertisement.get("placements", []):
        return False

    now = utc_now()

    try:
        starts = parse_datetime(advertisement["starts_at"])
        ends = parse_datetime(advertisement["ends_at"])
    except (KeyError, AdCenterError):
        return False

    return starts <= now <= ends


# ============================================================
# 25. STORAGE CLEANUP
# ============================================================

def delete_ad_media(
    client,
    actor,
    storage_path,
):

    require_super_admin(actor)

    if not storage_path:
        raise AdCenterError("Storage path is required.")

    try:
        client.storage.from_(STORAGE_BUCKET).remove([
            storage_path
        ])

        return True

    except Exception as exc:
        raise AdCenterError(
            f"Media could not be deleted: {exc}"
        )


# ============================================================
# END OF ECOLOOP AD CENTER API
# ============================================================

