import streamlit as st
import uuid
import html

# ============================================================
# ECOLOOP MARKET
# Peer-to-peer circular economy marketplace
# ============================================================

BUCKET = "community-media"

CATEGORIES = [
    "Plastic", "Paper", "Metal",
    "Glass", "Organic", "Electronic"
]

UNITS = [
    "Pieces", "Kilograms (kg)", "Tonnes",
    "Bags", "Bottles", "Boxes",
    "Bundles", "Litres", "Other"
]

STATUSES = ["Available", "Reserved", "Sold", "Unavailable"]


def render_ecoloop_market(*args, **kwargs):

    supabase = (
        kwargs.get("supabase")
        or (args[0] if args else st.session_state.get("supabase_client"))
    )

    if not supabase:
        st.error("Supabase connection is unavailable.")
        return

    # --------------------------------------------------------
    # AUTHENTICATION
    # --------------------------------------------------------

    try:
        auth_user = supabase.auth.get_user().user
        uid = str(auth_user.id) if auth_user else None
    except Exception:
        uid = None

    if not uid:
        uid = (
            kwargs.get("user_id")
            or st.session_state.get("uid")
            or st.session_state.get("user_id")
        )

    if not uid:
        st.warning("Please log in to access EcoLoop Market.")
        return

    uid = str(uid)

    # --------------------------------------------------------
    # SESSION STATE
    # --------------------------------------------------------

    defaults = {
        "market_section": "Browse Market",
        "market_section_radio": "Browse Market",
        "market_section_pending": None,
        "market_selected_listing": None,
        "market_edit_listing": None,
        "market_confirm_delete_listing": None,
        "market_notice": None,
        "market_upload_version": 0,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    sections = [
        "Browse Market",
        "Create Listing",
        "My Listings",
        "Saved Listings",
        "Wanted Materials",
    ]

    pending_section = st.session_state.get("market_section_pending")

    if pending_section in sections:
        st.session_state["market_section"] = pending_section
        st.session_state["market_section_radio"] = pending_section
        st.session_state["market_section_pending"] = None

    if st.session_state["market_section"] not in sections:
        st.session_state["market_section"] = "Browse Market"
        st.session_state["market_section_radio"] = "Browse Market"

    def sync_market_section():
        st.session_state["market_section"] = (
            st.session_state["market_section_radio"]
        )

    # --------------------------------------------------------
    # DESIGN
    # --------------------------------------------------------

    st.markdown("""
    <style>
    .market-hero {
        background: linear-gradient(125deg, #064e3b, #087f5b, #10a078);
        color: white;
        padding: 27px 24px;
        border-radius: 20px;
        margin: 12px 0 20px 0;
    }

    .market-hero h1 {
        color: white !important;
        font-size: 30px;
        font-weight: 800;
        margin: 0;
    }

    .market-hero p {
        color: #d1fae5;
        margin: 7px 0 0 0;
        font-size: 14px;
    }

    .market-stat {
        background: rgba(128,128,128,.09);
        border: 1px solid rgba(128,128,128,.15);
        border-radius: 14px;
        padding: 13px;
        min-height: 78px;
    }

    .market-stat-number {
        font-size: 23px;
        font-weight: 800;
        margin: 0;
    }

    .market-stat-label {
        font-size: 12px;
        opacity: .72;
        margin-top: 3px;
    }

    .market-section-title {
        font-size: 23px;
        font-weight: 800;
        margin: 5px 0 2px 0;
    }

    .market-muted {
        font-size: 13px;
        opacity: .68;
        margin-bottom: 15px;
    }

    .market-price {
        font-size: 20px;
        font-weight: 800;
        color: #0d9668;
    }

    .market-tag {
        display: inline-block;
        border-radius: 20px;
        padding: 4px 9px;
        margin: 2px 4px 2px 0;
        font-size: 11px;
        font-weight: 650;
        background: rgba(16,185,129,.13);
        color: #0d9668;
    }

    .market-empty {
        text-align: center;
        padding: 30px 16px;
        border: 1px dashed rgba(128,128,128,.4);
        border-radius: 16px;
        margin: 15px 0;
    }

    div.stButton > button {
        border-radius: 10px;
        min-height: 40px;
    }

    div[data-testid="stFormSubmitButton"] button {
        border-radius: 10px;
        min-height: 43px;
    }
    </style>
    """, unsafe_allow_html=True)

    # --------------------------------------------------------
    # HELPERS
    # --------------------------------------------------------

    def esc(value):
        return html.escape(str(value or ""), quote=True)

    def get_my_profile():
        try:
            result = (
                supabase.table("member_profiles")
                .select("*")
                .eq("user_id", uid)
                .limit(1)
                .execute()
            )
            return result.data[0] if result.data else {}
        except Exception:
            return {}

    my_profile = get_my_profile()

    def get_profile(user_id):
        try:
            result = (
                supabase.table("member_profiles")
                .select("*")
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
            return result.data[0] if result.data else {}
        except Exception:
            return {}

    def profile_name(profile):
        username = (profile.get("username") or "").strip()
        if username:
            return "@" + username
        return profile.get("display_name") or "EcoLoop member"

    def storage_url(path):
        if not path:
            return ""

        if str(path).startswith("http"):
            return str(path)

        try:
            result = supabase.storage.from_(BUCKET).create_signed_url(
                str(path), 3600
            )

            if isinstance(result, dict):
                return (
                    result.get("signedURL")
                    or result.get("signedUrl")
                    or ""
                )

        except Exception:
            try:
                return supabase.storage.from_(BUCKET).get_public_url(
                    str(path)
                )
            except Exception:
                return ""

        return ""

    def upload_market_image(file):
        if not file:
            return None

        try:
            current_user = supabase.auth.get_user().user
            authenticated_uid = (
                str(current_user.id) if current_user else None
            )

            if not authenticated_uid or authenticated_uid != str(uid):
                st.error("Your login session could not be verified.")
                return None

            extension = (
                file.name.rsplit(".", 1)[-1].lower()
                if "." in file.name else "jpg"
            )

            path = (
                f"{authenticated_uid}/market/"
                f"{uuid.uuid4().hex}.{extension}"
            )

            supabase.storage.from_(BUCKET).upload(
                path,
                file.getvalue(),
                {
                    "content-type": file.type or "image/jpeg",
                    "upsert": "false",
                },
            )

            return path

        except Exception as error:
            st.error(f"Image upload failed: {error}")
            return None

    
    # --------------------------------------------------------
    # CENTRAL AD CENTER — MARKET PLACEMENT
    # --------------------------------------------------------

    def render_market_advertisement():
        try:
            import ad_center as ad_api

            advertisement = ad_api.get_advertisement_for_user(
                supabase,
                uid,
                "ecoloop_market",
            )

            if not advertisement:
                return

            ad_id = advertisement.get("id")

            if not ad_id:
                return

            dismissed_key = f"market_ad_dismissed_{ad_id}"

            if st.session_state.get(dismissed_key):
                return

            st.divider()

            st.caption(
                advertisement.get("promotion_label")
                or advertisement.get("label")
                or "SPONSORED"
            )

            headline = (
                advertisement.get("headline")
                or advertisement.get("title")
                or "Sponsored content"
            )

            description = (
                advertisement.get("description")
                or advertisement.get("message")
                or ""
            )

            st.markdown(f"#### {headline}")

            if description:
                st.write(description)

            media_url = advertisement.get("media_url")

            creative_format = str(
                advertisement.get("creative_format")
                or advertisement.get("format")
                or "image"
            ).lower()

            if media_url:
                if creative_format == "video":
                    st.video(media_url)
                else:
                    st.image(
                        media_url,
                        use_container_width=True,
                    )

            destination_url = advertisement.get("destination_url")

            if destination_url:
                st.link_button(
                    "Learn More",
                    destination_url,
                    use_container_width=True,
                )

            impression_key = f"market_ad_impression_{ad_id}"

            if not st.session_state.get(impression_key):
                try:
                    ad_api.record_ad_impression(
                        supabase,
                        ad_id,
                        uid,
                        "ecoloop_market",
                    )
                    st.session_state[impression_key] = True
                except Exception:
                    pass

            action_col, report_col = st.columns(2)

            with action_col:
                if st.button(
                    "Dismiss Advertisement",
                    key=f"market_dismiss_ad_{ad_id}",
                    use_container_width=True,
                ):
                    st.session_state[dismissed_key] = True
                    st.rerun()

            with report_col:
                with st.expander("Report advertisement"):
                    reason = st.selectbox(
                        "Why are you reporting this advertisement?",
                        [
                            "Misleading information",
                            "Inappropriate content",
                            "Spam",
                            "Suspicious link",
                            "Other",
                        ],
                        key=f"market_ad_report_reason_{ad_id}",
                    )

                    if st.button(
                        "Submit Report",
                        key=f"market_ad_report_submit_{ad_id}",
                    ):
                        try:
                            result = ad_api.report_advertisement(
                                supabase,
                                uid,
                                ad_id,
                                reason,
                            )

                            if result.get("success"):
                                st.success(
                                    "Your report has been submitted."
                                )

                                if result.get("automatically_paused"):
                                    st.info(
                                        "This advertisement has been "
                                        "paused pending review."
                                    )
                            else:
                                st.error(
                                    "Your report could not be submitted."
                                )

                        except Exception as error:
                            st.error(
                                f"Could not submit report: {error}"
                            )

            st.divider()

        except Exception:
            # Advertising errors must never prevent Market access.
            return




    # --------------------------------------------------------
    # GET MARKET LISTINGS
    # --------------------------------------------------------

    def get_listings(listing_type=None, owner_id=None):

        try:
            query = (
                supabase.table("market_listings")
                .select("*")
                .order("created_at", desc=True)
            )

            if listing_type:
                query = query.eq("listing_type", listing_type)

            if owner_id is not None:
                query = query.eq("seller_id", str(owner_id))

            result = query.execute()

            return result.data or []

        except Exception as error:
            st.error(
                f"EcoLoop Market database error: {str(error)}"
            )
            return []

    def get_all_visible_listings():
        """
        Fetch general market listings and the current user's listings
        separately, then combine them without duplicate records.
        """

        public_listings = get_listings()
        own_listings = get_listings(owner_id=uid)

        combined = {}
        listings_without_id = []

        for listing in public_listings + own_listings:
            listing_id = listing.get("id")

            if listing_id is None:
                listings_without_id.append(listing)
            else:
                combined[str(listing_id)] = listing

        merged = list(combined.values()) + listings_without_id

        merged.sort(
            key=lambda item: str(item.get("created_at") or ""),
            reverse=True,
        )

        return merged

    def get_saved_ids():
        try:
            result = (
                supabase.table("market_saved_listings")
                .select("listing_id")
                .eq("user_id", uid)
                .execute()
            )
            return {
                str(row.get("listing_id"))
                for row in (result.data or [])
            }
        except Exception as error:
            st.error(f"Could not load saved listings: {error}")
            return set()

    def is_saved(listing_id):
        return str(listing_id) in get_saved_ids()

    def toggle_saved(listing_id):
        try:
            existing = (
                supabase.table("market_saved_listings")
                .select("id")
                .eq("user_id", uid)
                .eq("listing_id", listing_id)
                .execute()
                .data or []
            )

            if existing:
                (
                    supabase.table("market_saved_listings")
                    .delete()
                    .eq("user_id", uid)
                    .eq("listing_id", listing_id)
                    .execute()
                )
                st.session_state["market_notice"] = (
                    "Listing removed from Saved Listings."
                )
            else:
                (
                    supabase.table("market_saved_listings")
                    .insert({
                        "user_id": uid,
                        "listing_id": listing_id,
                    })
                    .execute()
                )
                st.session_state["market_notice"] = (
                    "Listing saved successfully."
                )

            st.rerun()

        except Exception as error:
            st.error(f"Could not update saved listings: {error}")

    def location_rank(listing):
        my_city = (
            my_profile.get("location") or ""
        ).strip().lower()

        my_country = (
            my_profile.get("country")
            or my_profile.get("country_of_origin")
            or ""
        ).strip().lower()

        listing_city = (
            listing.get("location") or ""
        ).strip().lower()

        listing_country = (
            listing.get("country") or ""
        ).strip().lower()

        if my_city and listing_city == my_city:
            return 0

        if my_country and listing_country == my_country:
            return 1

        return 2

    def location_label(listing):
        city = listing.get("location") or "Location not specified"
        country = listing.get("country") or ""
        return f"{city}, {country}" if country else city

    def listing_price(listing):
        if listing.get("is_free"):
            return "FREE"

        amount = listing.get("price")
        currency = listing.get("currency") or "USD"

        if amount is None:
            return "Price negotiable"

        try:
            return f"{currency} {float(amount):,.2f}"
        except Exception:
            return str(amount)

    def get_listing(listing_id):
        try:
            result = (
                supabase.table("market_listings")
                .select("*")
                .eq("id", listing_id)
                .limit(1)
                .execute()
            )
            return result.data[0] if result.data else None
        except Exception as error:
            st.error(f"Could not load this listing: {error}")
            return None

    # --------------------------------------------------------
    # DELETE LISTING
    # --------------------------------------------------------

    def delete_own_listing(listing):
        """
        Delete only a listing owned by the authenticated user.
        Database permissions and RLS must also allow this operation.
        """

        listing_id = listing.get("id")

        if not listing_id:
            st.error("This listing does not have a valid ID.")
            return

        if str(listing.get("seller_id")) != str(uid):
            st.error("You can only delete your own listings.")
            return

        try:
            (
                supabase.table("market_listings")
                .delete()
                .eq("id", listing_id)
                .eq("seller_id", uid)
                .execute()
            )

            # Clear any saved references belonging to this user.
            # Other members' saved references are left to the database
            # relationship and its configured foreign-key behaviour.
            try:
                (
                    supabase.table("market_saved_listings")
                    .delete()
                    .eq("user_id", uid)
                    .eq("listing_id", listing_id)
                    .execute()
                )
            except Exception:
                pass

            st.session_state["market_notice"] = (
                "Your listing has been deleted."
            )
            st.session_state["market_edit_listing"] = None
            st.session_state["market_selected_listing"] = None
            st.session_state["market_confirm_delete_listing"] = None
            st.session_state["market_section_pending"] = "My Listings"
            st.rerun()

        except Exception as error:
            st.error(
                "The listing could not be deleted. "
                "Check that Supabase allows authenticated users to delete "
                "their own rows and that no database relationship is "
                f"blocking deletion. Database message: {error}"
            )

    # --------------------------------------------------------
    # EXISTING COMMUNITY CHAT INTEGRATION
    # --------------------------------------------------------

    def open_seller_chat(listing):
        seller_id = str(listing.get("seller_id") or "")

        if not seller_id or seller_id == str(uid):
            st.warning("You cannot contact yourself.")
            return

        try:
            existing = (
                supabase.table("direct_conversations")
                .select("*")
                .or_(
                    f"and(user_one_id.eq.{uid},user_two_id.eq.{seller_id}),"
                    f"and(user_one_id.eq.{seller_id},user_two_id.eq.{uid})"
                )
                .execute()
                .data or []
            )

            if existing:
                existing.sort(
                    key=lambda item: item.get("created_at") or "",
                    reverse=True,
                )
                conversation_id = existing[0]["id"]
            else:
                created = (
                    supabase.table("direct_conversations")
                    .insert({
                        "user_one_id": uid,
                        "user_two_id": seller_id,
                    })
                    .execute()
                )
                conversation_id = created.data[0]["id"]

            (
                supabase.table("hidden_conversations")
                .delete()
                .eq("user_id", uid)
                .eq("conversation_id", conversation_id)
                .execute()
            )

            st.session_state["eco_new_chat_id"] = conversation_id
            st.session_state["eco_new_chat_user"] = seller_id
            st.session_state["eco_new_profile"] = None

            st.session_state["eco_new_market_listing_context"] = {
                "id": listing.get("id"),
                "title": listing.get("title"),
                "category": listing.get("category"),
                "price": listing_price(listing),
                "location": location_label(listing),
            }

            st.session_state["market_selected_listing"] = None

            page_key = kwargs.get("dashboard_state_key", "page")
            st.session_state[page_key] = kwargs.get(
                "community_page", "Community"
            )

            st.rerun()

        except Exception as error:
            st.error(f"Could not open the seller's chat: {error}")

    # --------------------------------------------------------
    # NOTICE
    # --------------------------------------------------------

    if st.session_state.get("market_notice"):
        st.success(st.session_state["market_notice"])
        st.session_state["market_notice"] = None

    # --------------------------------------------------------
    # DASHBOARD RETURN
    # --------------------------------------------------------

    st.button(
        "← Back to Dashboard",
        key="market_back_dashboard",
        on_click=lambda: st.session_state.update({
            kwargs.get("dashboard_state_key", "page"):
                kwargs.get("dashboard_page", "Dashboard"),
            "market_selected_listing": None,
            "market_edit_listing": None,
            "market_confirm_delete_listing": None,
        }),
    )

    # --------------------------------------------------------
    # MARKET HEADER
    # --------------------------------------------------------

    st.markdown("""
    <div class="market-hero">
        <h1>♻️ EcoLoop Market</h1>
        <p>
            Give materials a second life.
            Discover resources, exchange recyclables and connect with others.
        </p>
    </div>
    """, unsafe_allow_html=True)

    all_listings = get_all_visible_listings()

    active_listings = [
        item for item in all_listings
        if item.get("status") == "Available"
    ]

    total_offers = sum(
        1 for item in active_listings
        if item.get("listing_type") == "Offer"
    )

    total_requests = sum(
        1 for item in active_listings
        if item.get("listing_type") == "Request"
    )

    stat1, stat2, stat3 = st.columns(3)

    with stat1:
        st.markdown(
            f'<div class="market-stat">'
            f'<div class="market-stat-number">{len(active_listings)}</div>'
            f'<div class="market-stat-label">Active listings</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with stat2:
        st.markdown(
            f'<div class="market-stat">'
            f'<div class="market-stat-number">{total_offers}</div>'
            f'<div class="market-stat-label">Materials offered</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with stat3:
        st.markdown(
            f'<div class="market-stat">'
            f'<div class="market-stat-number">{total_requests}</div>'
            f'<div class="market-stat-label">Materials wanted</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.write("")

    # --------------------------------------------------------
    # MARKET NAVIGATION
    # --------------------------------------------------------

    selected_section = st.radio(
        "Market sections",
        sections,
        horizontal=True,
        key="market_section_radio",
        on_change=sync_market_section,
        label_visibility="collapsed",
    )

    st.divider()

    # --------------------------------------------------------
    # CENTRAL AD CENTER — MARKET PLACEMENT
    # --------------------------------------------------------

    render_market_advertisement()

    

    # --------------------------------------------------------
    # LISTING CARD
    # --------------------------------------------------------

    def render_listing_card(listing, show_owner_actions=False):

        listing_id = listing.get("id")
        seller_id = str(listing.get("seller_id") or "")
        own_listing = seller_id == str(uid)

        seller_profile = get_profile(seller_id)

        image_paths = listing.get("image_paths") or []

        if isinstance(image_paths, str):
            image_paths = [image_paths]

        image_path = image_paths[0] if image_paths else None
        image = storage_url(image_path) if image_path else ""

        with st.container(border=True):

            if image:
                try:
                    st.image(image, use_container_width=True)
                except Exception:
                    st.caption("Listing image unavailable.")

            type_label = listing.get("listing_type") or "Offer"
            category = listing.get("category") or "Other"
            status = listing.get("status") or "Available"

            st.markdown(
                f'<span class="market-tag">{esc(type_label)}</span>'
                f'<span class="market-tag">{esc(category)}</span>'
                f'<span class="market-tag">{esc(status)}</span>',
                unsafe_allow_html=True,
            )

            if own_listing:
                st.caption("Your listing")

            st.markdown(
                f'<div class="market-section-title">'
                f'{esc(listing.get("title"))}</div>',
                unsafe_allow_html=True,
            )

            quantity = listing.get("quantity")
            unit = listing.get("unit") or ""

            if quantity is not None:
                st.write(f"**Quantity:** {quantity} {unit}")

            st.markdown(
                f'<div class="market-price">'
                f'{esc(listing_price(listing))}</div>',
                unsafe_allow_html=True,
            )

            st.caption(f"📍 {location_label(listing)}")

            if seller_profile:
                st.caption(f"Seller: {profile_name(seller_profile)}")

            description = listing.get("description") or ""

            if description:
                st.write(
                    description[:180] +
                    ("..." if len(description) > 180 else "")
                )

            col1, col2 = st.columns(2)

            with col1:
                if st.button(
                    "View Details",
                    key=f"market_details_{listing_id}",
                    use_container_width=True,
                ):
                    st.session_state["market_selected_listing"] = listing_id
                    st.rerun()

            with col2:
                if not own_listing:
                    saved = is_saved(listing_id)

                    if st.button(
                        "♥ Saved" if saved else "♡ Save",
                        key=f"market_save_{listing_id}",
                        use_container_width=True,
                    ):
                        toggle_saved(listing_id)

                elif show_owner_actions:
                    if st.button(
                        "Manage",
                        key=f"market_manage_{listing_id}",
                        use_container_width=True,
                    ):
                        st.session_state["market_edit_listing"] = listing_id
                        st.session_state["market_confirm_delete_listing"] = None
                        st.rerun()

    # --------------------------------------------------------
    # LISTING DETAILS
    # --------------------------------------------------------

    selected_listing_id = st.session_state.get(
        "market_selected_listing"
    )

    if selected_listing_id:

        listing = get_listing(selected_listing_id)

        st.button(
            "← Back to Market",
            key="market_detail_back",
            on_click=lambda: st.session_state.update({
                "market_selected_listing": None
            }),
        )

        if not listing:
            st.warning("This listing is no longer available.")
            st.session_state["market_selected_listing"] = None
            return

        seller_id = str(listing.get("seller_id") or "")
        own_listing = seller_id == str(uid)
        seller_profile = get_profile(seller_id)

        st.markdown(
            f'<div class="market-section-title">'
            f'{esc(listing.get("title"))}</div>',
            unsafe_allow_html=True,
        )

        st.caption(
            f"{listing.get('listing_type')} · "
            f"{listing.get('category')} · "
            f"{listing.get('status')}"
        )

        image_paths = listing.get("image_paths") or []

        if isinstance(image_paths, str):
            image_paths = [image_paths]

        for path in image_paths:
            url = storage_url(path)
            if url:
                try:
                    st.image(url, use_container_width=True)
                except Exception:
                    pass

        st.markdown(f"### {listing_price(listing)}")

        detail_col1, detail_col2 = st.columns(2)

        with detail_col1:
            st.write("**Quantity**")
            st.write(
                f"{listing.get('quantity') or 'Not specified'} "
                f"{listing.get('unit') or ''}"
            )

        with detail_col2:
            st.write("**Location**")
            st.write(location_label(listing))

        st.divider()
        st.markdown("### Description")
        st.write(
            listing.get("description")
            or "No additional description provided."
        )

        st.divider()
        st.markdown("### Seller")

        if seller_profile:
            st.write(profile_name(seller_profile))

            if seller_profile.get("bio"):
                st.caption(seller_profile["bio"])

        if own_listing:
            st.info("This is your listing.")

            if st.button(
                "Manage This Listing",
                key="market_detail_manage",
                use_container_width=True,
            ):
                st.session_state["market_edit_listing"] = selected_listing_id
                st.session_state["market_confirm_delete_listing"] = None
                st.rerun()

        else:
            if listing.get("status") == "Available":
                if st.button(
                    "💬 Contact Seller",
                    key="market_contact_seller",
                    type="primary",
                    use_container_width=True,
                ):
                    open_seller_chat(listing)

            else:
                st.warning("This listing is not currently available.")

            if st.button(
                "♡ Save Listing",
                key="market_detail_save",
                use_container_width=True,
            ):
                toggle_saved(selected_listing_id)

            with st.expander("Report this listing"):
                report_reason = st.selectbox(
                    "Reason",
                    [
                        "Incorrect information",
                        "Misleading listing",
                        "Inappropriate content",
                        "Suspicious activity",
                        "Other",
                    ],
                    key="market_detail_report_reason",
                )

                report_details = st.text_area(
                    "Additional information",
                    key="market_detail_report_details",
                )

                if st.button(
                    "Submit Report",
                    key="market_submit_report",
                ):
                    try:
                        supabase.table(
                            "market_listing_reports"
                        ).insert({
                            "listing_id": selected_listing_id,
                            "reporter_id": uid,
                            "reason": report_reason,
                            "details": report_details.strip(),
                        }).execute()

                        st.success(
                            "Thank you. Your report has been submitted."
                        )

                    except Exception as error:
                        st.error(f"Could not submit your report: {error}")

        return

    # --------------------------------------------------------
    # CREATE / EDIT LISTING FORM
    # --------------------------------------------------------

    def render_listing_form(existing=None):

        editing = existing is not None

        st.markdown(
            "### Edit Listing" if editing else "### Create a Listing"
        )

        st.caption(
            "Share materials you have available or tell the community "
            "what materials you are looking for."
        )

        existing_images = (
            existing.get("image_paths") or []
            if existing else []
        )

        if isinstance(existing_images, str):
            existing_images = [existing_images]

        with st.form("market_listing_form", clear_on_submit=False):

            listing_type = st.selectbox(
                "Listing type",
                ["Offer", "Request"],
                index=(
                    0 if not existing
                    or existing.get("listing_type") == "Offer"
                    else 1
                ),
            )

            title = st.text_input(
                "Listing title",
                value=existing.get("title", "") if existing else "",
                placeholder="e.g. 200 plastic bottles available",
                max_chars=100,
            )

            category = st.selectbox(
                "Material category",
                CATEGORIES,
                index=(
                    CATEGORIES.index(existing["category"])
                    if existing and existing.get("category") in CATEGORIES
                    else 0
                ),
            )

            description = st.text_area(
                "Description",
                value=existing.get("description", "") if existing else "",
                placeholder="Describe the material, condition or what you need...",
                height=120,
                max_chars=2000,
            )

            quantity_col, unit_col = st.columns(2)

            with quantity_col:
                quantity = st.number_input(
                    "Quantity",
                    min_value=0.0,
                    value=(
                        float(existing.get("quantity") or 0)
                        if existing else 0.0
                    ),
                    step=1.0,
                )

            with unit_col:
                unit = st.selectbox(
                    "Unit",
                    UNITS,
                    index=(
                        UNITS.index(existing["unit"])
                        if existing and existing.get("unit") in UNITS
                        else 0
                    ),
                )

            st.markdown("#### Pricing")

            free_item = st.checkbox(
                "This is free",
                value=bool(existing.get("is_free")) if existing else False,
            )

            price_col, currency_col = st.columns(2)

            with price_col:
                price = st.number_input(
                    "Asking price",
                    min_value=0.0,
                    value=(
                        float(existing.get("price") or 0)
                        if existing else 0.0
                    ),
                    step=1.0,
                    disabled=free_item,
                )

            with currency_col:
                currencies = ["USD", "ZIG", "ZAR", "BWP", "Other"]

                existing_currency = (
                    existing.get("currency", "USD")
                    if existing else "USD"
                )

                currency = st.selectbox(
                    "Currency",
                    currencies,
                    index=(
                        currencies.index(existing_currency)
                        if existing_currency in currencies else 0
                    ),
                    disabled=free_item,
                )

            st.markdown("#### Location")

            location_col, country_col = st.columns(2)

            with location_col:
                location = st.text_input(
                    "City / Town",
                    value=(
                        existing.get("location") or my_profile.get("location") or ""
                    ) if existing else (
                        my_profile.get("location") or ""
                    ),
                )

            with country_col:
                country = st.text_input(
                    "Country",
                    value=(
                        existing.get("country")
                        or my_profile.get("country")
                        or my_profile.get("country_of_origin")
                        or ""
                    ) if existing else (
                        my_profile.get("country")
                        or my_profile.get("country_of_origin")
                        or ""
                    ),
                )

            st.markdown("#### Listing Photos")

            if existing_images:
                st.caption(
                    f"{len(existing_images)} existing photo(s) attached."
                )

            photos = st.file_uploader(
                "Add photos",
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=True,
                key=f"market_photos_{st.session_state['market_upload_version']}",
                help="You can add up to 5 photos.",
            )

            status = "Available"

            if editing:
                status = st.selectbox(
                    "Listing status",
                    STATUSES,
                    index=(
                        STATUSES.index(existing.get("status"))
                        if existing.get("status") in STATUSES else 0
                    ),
                )

            submitted = st.form_submit_button(
                "Update Listing" if editing else "Publish Listing",
                use_container_width=True,
                type="primary",
            )

        if not submitted:
            return

        if not title.strip():
            st.error("Please enter a listing title.")
            return

        if not description.strip():
            st.error("Please add a description.")
            return

        if quantity <= 0:
            st.error("Please enter a quantity greater than zero.")
            return

        if not location.strip() or not country.strip():
            st.error("Please enter the city/town and country.")
            return

        if len(photos or []) + len(existing_images) > 5:
            st.error("A listing can have a maximum of 5 photos.")
            return

        uploaded_paths = list(existing_images)

        if photos:
            for photo in photos:
                uploaded = upload_market_image(photo)

                if not uploaded:
                    st.error(
                        "The listing was not saved because a photo "
                        "could not be uploaded."
                    )
                    return

                uploaded_paths.append(uploaded)

        listing_data = {
            "listing_type": listing_type,
            "title": title.strip(),
            "category": category,
            "description": description.strip(),
            "quantity": float(quantity),
            "unit": unit,
            "is_free": bool(free_item),
            "price": None if free_item else float(price),
            "currency": currency,
            "location": location.strip(),
            "country": country.strip(),
            "image_paths": uploaded_paths,
            "status": status,
        }

        try:
            if editing:
                (
                    supabase.table("market_listings")
                    .update(listing_data)
                    .eq("id", existing["id"])
                    .eq("seller_id", uid)
                    .execute()
                )

                st.session_state["market_notice"] = (
                    "Your listing has been updated."
                )

            else:
                listing_data["seller_id"] = uid

                (
                    supabase.table("market_listings")
                    .insert(listing_data)
                    .execute()
                )

                st.session_state["market_notice"] = (
                    "Your listing has been published."
                )

            st.session_state["market_upload_version"] += 1
            st.session_state["market_edit_listing"] = None
            st.session_state["market_confirm_delete_listing"] = None
            st.session_state["market_section_pending"] = "My Listings"
            st.rerun()

        except Exception as error:
            st.error(f"Could not save your listing: {error}")

    # --------------------------------------------------------
    # CREATE LISTING
    # --------------------------------------------------------

    if selected_section == "Create Listing":
        st.markdown(
            '<div class="market-section-title">Create a Listing</div>'
            '<div class="market-muted">'
            'Offer materials or request resources from the community.'
            '</div>',
            unsafe_allow_html=True,
        )

        render_listing_form()
        return

    # --------------------------------------------------------
    # EDIT AND MANAGE LISTING
    # --------------------------------------------------------

    edit_id = st.session_state.get("market_edit_listing")

    if edit_id:
        existing = get_listing(edit_id)

        if not existing or str(existing.get("seller_id")) != str(uid):
            st.error("You cannot manage this listing.")
            st.session_state["market_edit_listing"] = None
            st.session_state["market_confirm_delete_listing"] = None
            return

        st.button(
            "← Back to My Listings",
            key="market_edit_back",
            on_click=lambda: st.session_state.update({
                "market_edit_listing": None,
                "market_confirm_delete_listing": None,
            }),
        )

        render_listing_form(existing)

        st.divider()

        st.markdown("### Delete Listing")
        st.caption(
            "If you no longer want this listing to appear in EcoLoop Market, "
            "you can permanently delete it."
        )

        confirm_id = st.session_state.get(
            "market_confirm_delete_listing"
        )

        if str(confirm_id) == str(existing.get("id")):

            st.warning(
                "Are you sure you want to permanently delete "
                "this listing? This action cannot be undone."
            )

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:
                if st.button(
                    "Yes, Delete Listing",
                    key="market_confirm_delete_button",
                    type="primary",
                    use_container_width=True,
                ):
                    delete_own_listing(existing)

            with cancel_col:
                if st.button(
                    "Cancel",
                    key="market_cancel_delete_button",
                    use_container_width=True,
                ):
                    st.session_state["market_confirm_delete_listing"] = None
                    st.rerun()

        else:
            if st.button(
                "Delete This Listing",
                key="market_start_delete_button",
                use_container_width=True,
            ):
                st.session_state["market_confirm_delete_listing"] = str(
                    existing.get("id")
                )
                st.rerun()

        return

    # --------------------------------------------------------
    # BROWSE MARKET
    # --------------------------------------------------------

    if selected_section == "Browse Market":

        st.markdown(
            '<div class="market-section-title">Browse Market</div>'
            '<div class="market-muted">'
            'Discover materials and opportunities across the EcoLoop community.'
            '</div>',
            unsafe_allow_html=True,
        )

        search_col, category_col = st.columns([2, 1])

        with search_col:
            search = st.text_input(
                "Search Market",
                placeholder="Search materials, products or descriptions...",
                key="market_browse_search",
            )

        with category_col:
            category_filter = st.selectbox(
                "Category",
                ["All Categories"] + CATEGORIES,
                key="market_browse_category",
            )

        filter_col, sort_col = st.columns(2)

        with filter_col:
            type_filter = st.selectbox(
                "Listing type",
                ["All Listings", "Offers", "Requests"],
                key="market_browse_type",
            )

        with sort_col:
            sort_option = st.selectbox(
                "Sort by",
                ["Location", "Newest first"],
                key="market_browse_sort",
            )

        results = list(active_listings)

        if category_filter != "All Categories":
            results = [
                item for item in results
                if item.get("category") == category_filter
            ]

        if type_filter == "Offers":
            results = [
                item for item in results
                if item.get("listing_type") == "Offer"
            ]

        elif type_filter == "Requests":
            results = [
                item for item in results
                if item.get("listing_type") == "Request"
            ]

        if search.strip():
            term = search.strip().lower()

            results = [
                item for item in results
                if term in str(item.get("title") or "").lower()
                or term in str(item.get("description") or "").lower()
                or term in str(item.get("category") or "").lower()
                or term in str(item.get("location") or "").lower()
                or term in str(item.get("country") or "").lower()
            ]

        if sort_option == "Location":
            results.sort(
                key=lambda item: (
                    location_rank(item),
                    str(item.get("created_at") or ""),
                )
            )
        else:
            results.sort(
                key=lambda item: str(item.get("created_at") or ""),
                reverse=True,
            )

        st.caption(f"{len(results)} matching listing(s)")

        if not results:
            st.markdown("""
            <div class="market-empty">
                <h3>No listings found</h3>
                <p>Try changing your search or filters.</p>
            </div>
            """, unsafe_allow_html=True)

        for listing in results:
            render_listing_card(listing)

    # --------------------------------------------------------
    # MY LISTINGS
    # --------------------------------------------------------

    elif selected_section == "My Listings":

        st.markdown(
            '<div class="market-section-title">My Listings</div>'
            '<div class="market-muted">'
            'Manage the materials you offer and the resources you need.'
            '</div>',
            unsafe_allow_html=True,
        )

        if st.button(
            "＋ Create New Listing",
            key="market_create_from_mine",
            type="primary",
            use_container_width=True,
        ):
            st.session_state["market_section_pending"] = "Create Listing"
            st.rerun()

        mine = get_listings(owner_id=uid)

        if not mine:
            st.markdown("""
            <div class="market-empty">
                <h3>Your Market starts here</h3>
                <p>You have not published any listings yet.</p>
            </div>
            """, unsafe_allow_html=True)

        for listing in mine:
            render_listing_card(
                listing,
                show_owner_actions=True,
            )

    # --------------------------------------------------------
    # SAVED LISTINGS
    # --------------------------------------------------------

    elif selected_section == "Saved Listings":

        st.markdown(
            '<div class="market-section-title">Saved Listings</div>'
            '<div class="market-muted">'
            'Keep track of materials and opportunities you may want later.'
            '</div>',
            unsafe_allow_html=True,
        )

        saved_ids = get_saved_ids()

        saved = [
            item for item in all_listings
            if str(item.get("id")) in saved_ids
        ]

        if not saved:
            st.markdown("""
            <div class="market-empty">
                <h3>No saved listings yet</h3>
                <p>Save a listing while browsing to find it here.</p>
            </div>
            """, unsafe_allow_html=True)

        for listing in saved:
            render_listing_card(listing)

    # --------------------------------------------------------
    # WANTED MATERIALS
    # --------------------------------------------------------

    elif selected_section == "Wanted Materials":

        st.markdown(
            '<div class="market-section-title">Wanted Materials</div>'
            '<div class="market-muted">'
            'Find out what other members and organisations are looking for.'
            '</div>',
            unsafe_allow_html=True,
        )

        requests = [
            item for item in active_listings
            if item.get("listing_type") == "Request"
        ]

        requests.sort(
            key=lambda item: (
                location_rank(item),
                str(item.get("created_at") or ""),
            )
        )

        if not requests:
            st.markdown("""
            <div class="market-empty">
                <h3>No material requests yet</h3>
                <p>Requests from the community will appear here.</p>
            </div>
            """, unsafe_allow_html=True)

        for listing in requests:
            if str(listing.get("seller_id")) == str(uid):
                continue

            render_listing_card(listing)
