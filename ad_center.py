"""
ECOLOOP — CENTRAL ADVERTISING API
Supabase-compatible replacement.

Existing database tables are preserved.
"""

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from hashlib import sha256
import random
import re
import uuid


# ============================================================
# CONFIGURATION
# ============================================================

TABLE_ADVERTISEMENTS = "advertisements"
TABLE_IMPRESSIONS = "advertisement_impressions"
TABLE_CLICKS = "advertisement_clicks"
TABLE_REPORTS = "advertisement_reports"
TABLE_ENQUIRIES = "advertiser_enquiries"
TABLE_RATES = "advertising_rates"
TABLE_SUBSCRIPTIONS = "advertising_subscriptions"

STORAGE_BUCKET = "advertisement-media"

ROLE_SUPER_ADMIN = "super_admin"
ROLE_SUPER_USER = "super_user"

PROMOTION_LABELS = {
    "SPONSORED",
    "ADVERTISEMENT",
    "CAMPAIGN",
}

CREATIVE_FORMATS = {"image", "video"}

# EcoLoop is the application name, not a separate ad placement.
PLACEMENTS = {
    "home",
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

REPORT_REASONS = {
    "inappropriate",
    "misleading",
    "broken_destination",
    "copyright_concern",
    "spam",
    "other",
}

MAX_PLACEMENTS = 3
MIN_VIDEO_SECONDS = 30
MAX_VIDEO_SECONDS = 60
VIDEO_SKIP_AFTER_SECONDS = 10
IMAGE_DISPLAY_SECONDS = 5

DEFAULT_REPORT_THRESHOLD = 5
DEFAULT_FREQUENCY_CAP_HOURS = 0  # No frequency cap; retained for API compatibility.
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
# GENERAL HELPERS
# ============================================================

class AdCenterError(Exception):
    """Ad Center application error."""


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
        raise AdCenterError(
            "User identity or role is missing."
        )

    return str(user_id), str(role)


def is_super_admin(actor):
    return require_actor(actor)[1] == ROLE_SUPER_ADMIN


def is_ad_creator(actor):
    return require_actor(actor)[1] in {
        ROLE_SUPER_ADMIN,
        ROLE_SUPER_USER,
    }


def require_super_admin(actor):
    if not is_super_admin(actor):
        raise AdCenterError(
            "Only the primary super_admin can perform this action."
        )


def can_manage_ad(actor, advertisement):
    user_id, role = require_actor(actor)

    if role == ROLE_SUPER_ADMIN:
        return True

    if role == ROLE_SUPER_USER:
        return str(advertisement.get("submitted_by")) == user_id

    return False


# ============================================================
# DATABASE FIELD MAPPING
# ============================================================

# Python-facing names are retained for compatibility with the UI.
# These are the actual Supabase column names.
AD_FIELD_MAP = {
    "promotion_label": "label",
    "creative_format": "format",
    "submitted_by": "created_by",
}


def ad_to_api(record):
    """Convert a Supabase advertisement row to API field names."""
    if not record:
        return record

    result = dict(record)

    for api_name, db_name in AD_FIELD_MAP.items():
        if db_name in result:
            result[api_name] = result.pop(db_name)

    return result


def ad_to_database(record):
    """Convert API advertisement fields to actual DB columns."""
    result = dict(record)

    for api_name, db_name in AD_FIELD_MAP.items():
        if api_name in result:
            result[db_name] = result.pop(api_name)

    return result


def get_advertisement(client, advertisement_id):
    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .select("*")
        .eq("id", advertisement_id)
        .limit(1)
        .execute()
    )

    records = response_data(result)
    return ad_to_api(records[0]) if records else None


def safe_count(client, table, advertisement_id):
    result = (
        client.table(table)
        .select("id")
        .eq("advertisement_id", advertisement_id)
        .execute()
    )

    return len(response_data(result))


# ============================================================
# DESTINATION VALIDATION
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
        if not re.fullmatch(
            r"tel:\+?[0-9]{6,20}",
            destination_url,
        ):
            raise AdCenterError(
                "Enter a valid telephone destination."
            )

        return destination_type, destination_url

    parsed = urlparse(destination_url)

    if parsed.scheme != "https" or not parsed.netloc:
        raise AdCenterError(
            "External destinations must use a valid HTTPS link."
        )

    host = parsed.netloc.lower().split(":")[0]

    allowed_hosts = {
        "whatsapp": {"wa.me", "api.whatsapp.com"},
        "tiktok": {"tiktok.com", "www.tiktok.com"},
        "youtube": {
            "youtube.com",
            "www.youtube.com",
            "youtu.be",
        },
        "x": {
            "x.com",
            "www.x.com",
            "twitter.com",
            "www.twitter.com",
        },
    }

    if destination_type in allowed_hosts:
        if host not in allowed_hosts[destination_type]:
            raise AdCenterError(
                f"Invalid {destination_type.title()} destination."
            )

    return destination_type, destination_url


# ============================================================
# ADVERTISEMENT VALIDATION
# ============================================================

def validate_placements(placements):
    if not isinstance(placements, (list, tuple, set)):
        raise AdCenterError("Invalid placement selection.")

    placements = list(dict.fromkeys(placements))

    if not placements or len(placements) > MAX_PLACEMENTS:
        raise AdCenterError(
            "Select between one and three placements."
        )

    if set(placements) - PLACEMENTS:
        raise AdCenterError(
            "One or more advertisement placements are invalid."
        )

    return placements


def validate_advertisement(payload):
    if not isinstance(payload, dict):
        raise AdCenterError(
            "Advertisement information is required."
        )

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

    parsed_media = urlparse(media_url)

    if (
        not media_url
        or parsed_media.scheme != "https"
        or not parsed_media.netloc
    ):
        raise AdCenterError(
            "A valid advertisement media URL is required."
        )

    placements = validate_placements(
        payload.get("placements")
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

        if not (
            MIN_VIDEO_SECONDS
            <= video_duration
            <= MAX_VIDEO_SECONDS
        ):
            raise AdCenterError(
                "Videos must be between 30 and 60 seconds."
            )

    destination_type, destination_url = validate_destination(
        payload.get("destination_type"),
        payload.get("destination_url"),
    )

    starts_value = payload.get("starts_at") or iso_now()
    starts_at = parse_datetime(starts_value)

    # Advertisements run until an authorised manager pauses or archives them.
    # Keep ends_at populated for compatibility with existing NOT NULL database
    # schemas, but do not use it as an automatic delivery or expiry condition.
    # A legacy UI may still submit an end date; it is intentionally ignored.
    # The far-future value also keeps compatibility with schemas where
    # advertisements.ends_at is NOT NULL and with older SELECT policies.
    ends_at = datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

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
# MEDIA UPLOAD
# ============================================================

def upload_ad_media(
    client,
    actor,
    file_bytes,
    filename,
    content_type,
):
    if not is_ad_creator(actor):
        raise AdCenterError(
            "You cannot upload advertisement media."
        )

    if not isinstance(file_bytes, bytes) or not file_bytes:
        raise AdCenterError("No valid media file was supplied.")

    if len(file_bytes) > MAX_MEDIA_SIZE_MB * 1024 * 1024:
        raise AdCenterError(
            f"Media cannot exceed {MAX_MEDIA_SIZE_MB} MB."
        )

    content_type = str(content_type or "").lower().strip()

    if content_type not in (
        ALLOWED_IMAGE_TYPES | ALLOWED_VIDEO_TYPES
    ):
        raise AdCenterError(
            "Unsupported image or video format."
        )

    extension = Path(filename or "").suffix.lower()

    extension_types = {
        ".jpg": ALLOWED_IMAGE_TYPES,
        ".jpeg": ALLOWED_IMAGE_TYPES,
        ".png": ALLOWED_IMAGE_TYPES,
        ".webp": ALLOWED_IMAGE_TYPES,
        ".gif": ALLOWED_IMAGE_TYPES,
        ".mp4": {"video/mp4"},
        ".webm": {"video/webm"},
        ".mov": {"video/quicktime"},
    }

    if extension not in extension_types:
        raise AdCenterError(
            "Unsupported media file extension."
        )

    if content_type not in extension_types[extension]:
        raise AdCenterError(
            "The file extension does not match its media type."
        )

    user_id, _ = require_actor(actor)
    storage_path = f"{user_id}/{uuid.uuid4().hex}{extension}"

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
            media_url = (
                public_result.get("publicUrl")
                or public_result.get("publicURL")
            )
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
# CREATE ADVERTISEMENT
# ============================================================

def create_advertisement(client, actor, payload):
    user_id, role = require_actor(actor)

    if role not in {ROLE_SUPER_ADMIN, ROLE_SUPER_USER}:
        raise AdCenterError(
            "You do not have permission to create advertisements."
        )

    validated = validate_advertisement(payload)

    record = {
        **validated,
        "submitted_by": user_id,
        "approval_status": "approved" if role == ROLE_SUPER_ADMIN else "pending",
        "status": "active" if role == ROLE_SUPER_ADMIN else "pending",
        "created_at": iso_now(),
        "updated_at": iso_now(),
    }

    # Map API names to the real Supabase column names.
    database_record = ad_to_database(record)

    try:
        result = (
            client.table(TABLE_ADVERTISEMENTS)
            .insert(database_record)
            .execute()
        )

        records = response_data(result)

        if not records:
            raise AdCenterError(
                "Advertisement submission was unsuccessful."
            )

        return ad_to_api(records[0])

    except AdCenterError:
        raise

    except Exception as exc:
        raise AdCenterError(
            f"Could not create advertisement: {exc}"
        )


# ============================================================
# LIST ADVERTISEMENTS
# ============================================================

def list_advertisements(
    client,
    actor,
    approval_status=None,
    ad_status=None,
):
    user_id, role = require_actor(actor)

    if role not in {ROLE_SUPER_ADMIN, ROLE_SUPER_USER}:
        raise AdCenterError(
            "You cannot access advertisement management."
        )

    query = (
        client.table(TABLE_ADVERTISEMENTS)
        .select("*")
    )

    if role != ROLE_SUPER_ADMIN:
        query = query.eq("created_by", user_id)

    if approval_status:
        if approval_status not in APPROVAL_STATUSES:
            raise AdCenterError("Invalid approval status.")

        query = query.eq(
            "approval_status",
            approval_status,
        )

    if ad_status:
        if ad_status not in AD_STATUSES:
            raise AdCenterError(
                "Invalid advertisement status."
            )

        query = query.eq("status", ad_status)

    result = query.order(
        "created_at",
        desc=True,
    ).execute()

    return [
        ad_to_api(record)
        for record in response_data(result)
    ]


# ============================================================
# EDIT ADVERTISEMENT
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

    if not isinstance(changes, dict):
        raise AdCenterError(
            "Invalid advertisement changes."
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

    if set(changes) - editable_fields:
        raise AdCenterError(
            "One or more submitted fields cannot be edited."
        )

    _, role = require_actor(actor)

    # The approval trigger protects approval fields.
    # A super_user may edit only their own pending advertisement.
    if (
        role == ROLE_SUPER_USER
        and advertisement.get("approval_status") != "pending"
    ):
        raise AdCenterError(
            "Only pending advertisements can be edited by a super_user. "
            "Submit a revised advertisement for approval."
        )

    updated_data = {
        key: advertisement.get(key)
        for key in editable_fields
    }

    updated_data.update(changes)
    validated = validate_advertisement(updated_data)

    record = {
        **validated,
        "updated_at": iso_now(),
    }

    # Super-admin edits to approved ads require renewed approval.
    if role == ROLE_SUPER_ADMIN:
        record["approval_status"] = "pending"
        record["status"] = "pending"

    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update(ad_to_database(record))
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement could not be updated."
        )

    return ad_to_api(records[0])


# ============================================================
# APPROVAL AND REJECTION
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
        raise AdCenterError(
            "Advertisement approval failed."
        )

    return ad_to_api(records[0])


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
            "rejected_by": require_actor(actor)[0],
            "rejection_reason": reason,
            "updated_at": iso_now(),
        })
        .eq("id", advertisement_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertisement rejection failed."
        )

    return ad_to_api(records[0])


# ============================================================
# PAUSE, RESUME AND ARCHIVE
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
        raise AdCenterError(
            "Advertisement could not be paused."
        )

    return ad_to_api(records[0])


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

    if now < starts_at:
        raise AdCenterError(
            "The advertisement's scheduled start time has not arrived yet."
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

    return ad_to_api(records[0])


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

    return ad_to_api(records[0])


def delete_advertisement(
    client,
    actor,
    advertisement_id,
):
    """Permanently delete an advertisement owned by the actor.

    The primary super_admin may delete any advertisement. A super_user may
    delete only advertisements they submitted. This is a real row deletion,
    not an archive operation. Database foreign keys should use ON DELETE
    CASCADE for impression, click and report history if that history is to be
    removed with the advertisement.
    """
    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if not can_manage_ad(actor, advertisement):
        raise AdCenterError(
            "You cannot delete this advertisement."
        )

    try:
        (
            client.table(TABLE_ADVERTISEMENTS)
            .delete()
            .eq("id", advertisement_id)
            .execute()
        )
    except Exception as exc:
        raise AdCenterError(
            "Advertisement deletion failed. Check the advertisements "
            f"table DELETE permission: {exc}"
        )

    # Remove the uploaded object when its public URL identifies a path in
    # this bucket. Media cleanup is best-effort after the row is deleted.
    media_url = str(advertisement.get("media_url") or "")
    bucket_marker = f"/object/public/{STORAGE_BUCKET}/"
    storage_path = None
    if bucket_marker in media_url:
        storage_path = media_url.split(bucket_marker, 1)[1].split("?", 1)[0]

    if storage_path and is_super_admin(actor):
        try:
            client.storage.from_(STORAGE_BUCKET).remove([storage_path])
        except Exception:
            # The advertisement is already deleted. Do not report a failed
            # deletion merely because storage cleanup needs separate access.
            pass

    return {
        "success": True,
        "advertisement_id": advertisement_id,
        "deleted": True,
    }


# ============================================================
# EXPIRE ADVERTISEMENTS
# ============================================================

def expire_advertisements(client):
    """Legacy compatibility function; ads no longer expire automatically.

    Advertisements remain active until an authorised manager pauses or
    archives them. The function intentionally performs no database update.
    """
    return []


# ============================================================
# USER-SPECIFIC ADVERTISEMENT ROTATION
# ============================================================

def get_advertisement_for_user(
    client,
    user_id,
    placement,
    frequency_hours=None,
):
    """Return an approved, active ad without frequency-based blanking.

    ``frequency_hours`` remains in the signature for compatibility with
    existing integrations, but it is deliberately ignored. A user who has
    already seen every eligible advertisement must still receive an ad.
    Selection is stable for each user, placement and UTC day to prevent
    Streamlit reruns from constantly changing the displayed creative.
    """
    if placement not in PLACEMENTS:
        raise AdCenterError(
            "Invalid advertisement placement."
        )

    now = utc_now()
    now_iso = now.isoformat()

    # Do not filter by ends_at. Campaign end dates no longer stop delivery.
    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .select("*")
        .eq("approval_status", "approved")
        .eq("status", "active")
        .contains("placements", [placement])
        .lte("starts_at", now_iso)
        .execute()
    )

    eligible = [
        ad_to_api(ad)
        for ad in response_data(result)
        if is_advertisement_deliverable(ad_to_api(ad), placement)
    ]

    if not eligible:
        return None

    if user_id:
        rotation_key = (
            f"{user_id}:{placement}:{now.strftime('%Y-%m-%d')}"
        )
    else:
        rotation_key = f"public:{placement}:{now.strftime('%Y-%m-%d')}"

    seed = sha256(rotation_key.encode("utf-8")).hexdigest()
    generator = random.Random(seed)
    return generator.choice(eligible)


# ============================================================
# HOME ADVERTISEMENT OR FALLBACK
# ============================================================

def get_home_advertisement(client, user_id=None):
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
# PROMOTION LABEL / VISIBLE BANNER
# ============================================================

def get_advertisement_banner(advertisement):
    """Return the approved visible label for an advertisement banner."""
    if not advertisement:
        return "SPONSORED"

    label = str(
        advertisement.get("promotion_label")
        or advertisement.get("label")
        or "SPONSORED"
    ).upper().strip()

    return label if label in PROMOTION_LABELS else "SPONSORED"


# ============================================================
# IMPRESSION TRACKING
# ============================================================

def record_ad_impression(
    client,
    advertisement_id,
    user_id,
    placement,
):
    if placement not in PLACEMENTS:
        raise AdCenterError("Invalid placement.")

    if not user_id:
        raise AdCenterError(
            "A signed-in user is required to record an impression."
        )

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if not is_advertisement_deliverable(
        advertisement,
        placement,
    ):
        raise AdCenterError(
            "This advertisement is not currently deliverable."
        )

    record = {
        "advertisement_id": advertisement_id,
        "user_id": str(user_id),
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
# CLICK TRACKING
# ============================================================

def record_ad_click(
    client,
    advertisement_id,
    user_id,
    placement,
):
    if placement not in PLACEMENTS:
        raise AdCenterError("Invalid placement.")

    if not user_id:
        raise AdCenterError(
            "A signed-in user is required to record a click."
        )

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if not is_advertisement_deliverable(
        advertisement,
        placement,
    ):
        raise AdCenterError(
            "This advertisement is not currently deliverable."
        )

    if not advertisement.get("destination_url"):
        raise AdCenterError(
            "This advertisement has no external destination."
        )

    record = {
        "advertisement_id": advertisement_id,
        "user_id": str(user_id),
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
# ADVERTISEMENT REPORTING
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
        "status": "pending",
        "created_at": iso_now(),
        "updated_at": iso_now(),
    }

    result = (
        client.table(TABLE_REPORTS)
        .insert(record)
        .execute()
    )

    if not response_data(result):
        raise AdCenterError(
            "Report submission failed."
        )

    report_count = safe_count(
        client,
        TABLE_REPORTS,
        advertisement_id,
    )

    try:
        report_threshold = max(1, int(report_threshold))
    except (TypeError, ValueError):
        report_threshold = DEFAULT_REPORT_THRESHOLD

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
# REVIEW REPORTS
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
        raise AdCenterError(
            "Invalid report resolution."
        )

    advertisement = get_advertisement(
        client,
        advertisement_id,
    )

    if not advertisement:
        raise AdCenterError("Advertisement not found.")

    if resolution == "reinstated":
        if advertisement.get("approval_status") != "approved":
            raise AdCenterError(
                "Only approved advertisements can be reinstated."
            )

        now = utc_now()
        starts = parse_datetime(advertisement["starts_at"])

        if now < starts:
            raise AdCenterError(
                "The advertisement's scheduled start time has not arrived yet."
            )

        new_status = "active"

    elif resolution == "removed":
        new_status = "archived"

    else:
        new_status = "paused"

    # Resolve report records in the REPORTS table.
    # The resolution column already exists there.
    client.table(TABLE_REPORTS).update({
        "status": "resolved",
        "resolution": resolution,
        "reviewed_by": require_actor(actor)[0],
        "reviewed_at": iso_now(),
        "updated_at": iso_now(),
    }).eq(
        "advertisement_id",
        advertisement_id,
    ).eq(
        "status",
        "pending",
    ).execute()

    # Update advertisement status separately.
    result = (
        client.table(TABLE_ADVERTISEMENTS)
        .update({
            "status": new_status,
            "pause_reason": None,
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

    return ad_to_api(records[0])


# ============================================================
# ANALYTICS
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

    return {
        "total_advertisements": len(ads),
        "pending_approvals": sum(
            1 for ad in ads
            if ad.get("approval_status") == "pending"
        ),
        "active_advertisements": sum(
            1 for ad in ads
            if ad.get("status") == "active"
        ),
        "paused_advertisements": sum(
            1 for ad in ads
            if ad.get("status") == "paused"
        ),
        "archived_advertisements": sum(
            1 for ad in ads
            if ad.get("status") == "archived"
        ),
    }


# ============================================================
# ADVERTISER ENQUIRIES
# ============================================================

def submit_advertiser_enquiry(client, enquiry):
    if not isinstance(enquiry, dict):
        raise AdCenterError(
            "Enquiry information is required."
        )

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

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email,
    ):
        raise AdCenterError(
            "Enter a valid email address."
        )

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
        "updated_at": iso_now(),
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
        raise AdCenterError(
            "Invalid enquiry status."
        )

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


def get_advertising_rates(client):
    result = (
        client.table(TABLE_RATES)
        .select("*")
        .eq("is_active", True)
        .order("created_at", desc=True)
        .execute()
    )

    rates = response_data(result)

    for rate in rates:
        rate["price"] = rate.get("monthly_price", 0)

    return rates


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
        raise AdCenterError(
            "Invalid rate information."
        )

    if set(changes) - allowed_fields:
        raise AdCenterError(
            "One or more rate fields cannot be updated."
        )

    database_changes = dict(changes)

    if "price" in database_changes:
        try:
            price = float(database_changes.pop("price"))
        except (TypeError, ValueError):
            raise AdCenterError("Enter a valid price.")

        if price < 0:
            raise AdCenterError(
                "Price cannot be negative."
            )

        database_changes["monthly_price"] = price

    database_changes["updated_at"] = iso_now()

    result = (
        client.table(TABLE_RATES)
        .update(database_changes)
        .eq("id", rate_id)
        .execute()
    )

    records = response_data(result)

    if not records:
        raise AdCenterError(
            "Advertising rate update failed."
        )

    record = records[0]
    record["price"] = record.get("monthly_price", 0)

    return record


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
        raise AdCenterError(
            "Invalid advertising plan type."
        )

    try:
        price = float(price)
    except (TypeError, ValueError):
        raise AdCenterError(
            "Enter a valid plan price."
        )

    if price < 0:
        raise AdCenterError(
            "Plan price cannot be negative."
        )

    if not str(plan_name).strip():
        raise AdCenterError(
            "A plan name is required."
        )

    if not str(currency).strip():
        raise AdCenterError(
            "A currency is required."
        )

    record = {
        "plan_name": str(plan_name).strip(),
        "plan_type": plan_type,
        "monthly_price": price,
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
        raise AdCenterError(
            "Advertising plan could not be created."
        )

    created = records[0]
    created["price"] = created.get("monthly_price", 0)

    return created


# ============================================================
# ADVERTISING SUBSCRIPTIONS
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
        raise AdCenterError(
            "Invalid subscription amount."
        )

    if amount < 0:
        raise AdCenterError(
            "Invalid subscription amount."
        )

    record = {
        "advertiser_name": str(advertiser_name).strip(),
        "advertiser_email": str(advertiser_email).strip(),
        "plan_id": plan_id,
        "amount": amount,
        "currency": str(currency).strip().upper(),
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
        raise AdCenterError(
            "Invalid payment status."
        )

    subscription_status = (
        "active"
        if payment_status == "paid"
        else "pending"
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
# PLACEMENT INFORMATION
# ============================================================

def get_available_placements():
    return [
        {"id": "home", "name": "Home"},
        {"id": "community", "name": "Community"},
        {"id": "learn_grow", "name": "Learn & Grow"},
        {"id": "ecoloop_market", "name": "EcoLoop Market"},
    ]


# ============================================================
# DISPLAY SETTINGS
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

    raise AdCenterError(
        "Unsupported advertisement format."
    )


# ============================================================
# DELIVERY CHECK
# ============================================================

def is_advertisement_deliverable(
    advertisement,
    placement,
):
    if not advertisement:
        return False

    if advertisement.get("approval_status") != "approved":
        return False

    if advertisement.get("status") != "active":
        return False

    if placement not in advertisement.get("placements", []):
        return False

    try:
        starts = parse_datetime(advertisement["starts_at"])
    except (KeyError, AdCenterError):
        return False

    # End dates are intentionally ignored. Active, approved ads continue
    # until manually paused or archived by an authorised manager.
    return utc_now() >= starts


# ============================================================
# STORAGE CLEANUP
# ============================================================

def delete_ad_media(
    client,
    actor,
    storage_path,
):
    require_super_admin(actor)

    if not storage_path:
        raise AdCenterError(
            "Storage path is required."
        )

    # Only allow paths inside the Ad Center bucket.
    if ".." in str(storage_path).split("/"):
        raise AdCenterError(
            "Invalid advertisement storage path."
        )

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
