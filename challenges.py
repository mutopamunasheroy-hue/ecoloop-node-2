
import streamlit as st
from datetime import date, timedelta, datetime, timezone
from uuid import uuid4
import re
from user_feedback import (
    submission,
    approval,
    rejection,
    success,
    info
)


# =====================================================
# ECOLOOP — ENVIRONMENTAL CHALLENGES
# Community submissions and approval workflow
# =====================================================

EVIDENCE_BUCKET = "challenge-evidence"

def show_challenge_success():
    if st.session_state.get("challenge_success_message"):
        st.success(st.session_state["challenge_success_message"])
        del st.session_state["challenge_success_message"]

STARTER_CHALLENGES = [
    {
        "title": "7-Day Recycling Challenge",
        "description": "Sort recyclable materials for seven days. Record your contributions and help reduce waste.",
        "challenge_type": "both",
        "target_quantity": 7,
        "points_reward": 100,
    },
    {
        "title": "Green Neighbourhood Challenge",
        "description": "Plant and care for suitable indigenous trees with permission and community support.",
        "challenge_type": "both",
        "target_quantity": 1,
        "points_reward": 150,
    },
    {
        "title": "Plastic-Free Week",
        "description": "Reduce your use of single-use plastics and record reusable alternatives.",
        "challenge_type": "individual",
        "target_quantity": 7,
        "points_reward": 100,
    },
    {
        "title": "Clean Community Challenge",
        "description": "Participate in a supervised community cleanup. Avoid hazardous waste.",
        "challenge_type": "both",
        "target_quantity": 1,
        "points_reward": 150,
    },
    {
        "title": "Eco-Education Challenge",
        "description": "Spread environmental awareness through posters, presentations and educational activities.",
        "challenge_type": "both",
        "target_quantity": 1,
        "points_reward": 100,
    },
    {
        "title": "Water Conservation Challenge",
        "description": "Practise responsible water use and identify everyday ways to reduce unnecessary waste.",
        "challenge_type": "individual",
        "target_quantity": 7,
        "points_reward": 100,
    },
    {
        "title": "Waste-to-Value Challenge",
        "description": "Explore safe and creative ways to reuse materials or turn organic waste into compost.",
        "challenge_type": "both",
        "target_quantity": 1,
        "points_reward": 120,
    },
]


# =====================================================
# DATABASE HELPERS
# =====================================================

def get_challenges(supabase):
    response = (
        supabase.table("community_challenges")
        .select("*")
        .eq("is_active", True)
        .eq("approval_status", "approved")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def get_my_challenges(supabase, user_id):
    if not user_id:
        return []

    response = (
        supabase.table("community_challenges")
        .select("*")
        .eq("submitted_by", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def get_pending_challenges(supabase):
    response = (
        supabase.table("community_challenges")
        .select("*")
        .eq("approval_status", "pending")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def get_my_participation(supabase, user_id):
    if not user_id:
        return []

    response = (
        supabase.table("challenge_participants")
        .select("*")
        .eq("user_id", user_id)
        .execute()
    )
    return response.data or []


def get_my_submissions(supabase, user_id):
    if not user_id:
        return []

    response = (
        supabase.table("challenge_submissions")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


# =====================================================
# CHALLENGE VALIDATION
# =====================================================

def validate_challenge(
    title,
    description,
    start_date,
    end_date,
    target_quantity,
    points_reward
):
    if not title.strip():
        return "Please enter a challenge title."

    if not description.strip():
        return "Please enter a challenge description."

    if len(title.strip()) > 120:
        return "The challenge title must be 120 characters or fewer."

    if start_date > end_date:
        return "The end date cannot be before the start date."

    if target_quantity <= 0:
        return "The target quantity must be greater than zero."

    if points_reward < 0 or points_reward > 10000:
        return "The suggested reward must be between 0 and 10,000 points."

    return None


# =====================================================
# CREATE COMMUNITY CHALLENGE
# =====================================================

def create_community_challenge(
    supabase,
    user_id,
    title,
    description,
    challenge_type,
    target_quantity,
    points_reward,
    start_date,
    end_date
):
    record = {
        "title": title.strip(),
        "description": description.strip(),
        "challenge_type": challenge_type,
        "target_quantity": target_quantity,
        "points_reward": points_reward,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "is_active": False,
        "submitted_by": user_id,
        "approval_status": "pending",
        "review_feedback": None,
        "reviewed_by": None,
        "reviewed_at": None,
    }

    supabase.table("community_challenges").insert(
        record
    ).execute()


# =====================================================
# CREATOR EDIT AND RESUBMISSION
# =====================================================

def update_community_challenge(
    supabase,
    challenge_id,
    user_id,
    title,
    description,
    challenge_type,
    target_quantity,
    points_reward,
    start_date,
    end_date
):
    record = {
        "title": title.strip(),
        "description": description.strip(),
        "challenge_type": challenge_type,
        "target_quantity": target_quantity,
        "points_reward": points_reward,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "approval_status": "pending",
        "is_active": False,
        "review_feedback": None,
        "reviewed_by": None,
        "reviewed_at": None,
    }

    (
        supabase.table("community_challenges")
        .update(record)
        .eq("id", challenge_id)
        .eq("submitted_by", user_id)
        .eq("approval_status", "changes_requested")
        .execute()
    )


# =====================================================
# REVIEW CHALLENGES
# =====================================================

def review_challenge(
    supabase,
    challenge_id,
    reviewer_id,
    decision,
    feedback=""
):
    if decision not in [
        "approved",
        "rejected",
        "changes_requested"
    ]:
        raise ValueError("Invalid challenge review decision.")

    record = {
        "approval_status": decision,
        "is_active": decision == "approved",
        "review_feedback": feedback.strip() or None,
        "reviewed_by": reviewer_id,
        "reviewed_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    (
        supabase.table("community_challenges")
        .update(record)
        .eq("id", challenge_id)
        .eq("approval_status", "pending")
        .execute()
    )


# =====================================================
# PUBLISH STARTER CHALLENGES
# =====================================================

def publish_starter_challenges(supabase, user_id):
    response = (
        supabase.table("community_challenges")
        .select("title")
        .execute()
    )

    existing_titles = {
        (item.get("title") or "").strip().lower()
        for item in (response.data or [])
    }

    today = date.today()
    end_date = today + timedelta(days=30)
    added = 0

    for item in STARTER_CHALLENGES:
        if item["title"].strip().lower() in existing_titles:
            continue

        record = {
            "title": item["title"],
            "description": item["description"],
            "challenge_type": item["challenge_type"],
            "target_quantity": item["target_quantity"],
            "points_reward": item["points_reward"],
            "start_date": today.isoformat(),
            "end_date": end_date.isoformat(),
            "is_active": True,
            "submitted_by": user_id,
            "approval_status": "approved",
            "review_feedback": None,
            "reviewed_by": user_id,
            "reviewed_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        supabase.table("community_challenges").insert(
            record
        ).execute()

        added += 1

    return added


# =====================================================
# JOIN CHALLENGE
# =====================================================

def join_challenge(supabase, challenge_id, user_id):
    existing = (
        supabase.table("challenge_participants")
        .select("id")
        .eq("challenge_id", challenge_id)
        .eq("user_id", user_id)
        .execute()
    )

    if existing.data:
        return False, "You have already joined this challenge."

    supabase.table("challenge_participants").insert({
        "challenge_id": challenge_id,
        "user_id": user_id,
        "group_id": None,
        "progress": 0,
        "completed": False,
    }).execute()

    return True, "You have successfully joined the challenge!"


# =====================================================
# SUBMIT CHALLENGE PROGRESS
# =====================================================

def submit_challenge_progress(
    supabase,
    participant_id,
    user_id,
    progress_amount,
    description,
    uploaded_file=None
):
    evidence_path = None

    if uploaded_file is not None:
        safe_name = re.sub(
            r"[^A-Za-z0-9._-]",
            "_",
            uploaded_file.name
        )

        file_name = f"{uuid4().hex}_{safe_name}"

        evidence_path = (
            f"{user_id}/{participant_id}/{file_name}"
        )

        supabase.storage.from_(
            EVIDENCE_BUCKET
        ).upload(
            evidence_path,
            uploaded_file.getvalue(),
            file_options={
                "content-type": uploaded_file.type,
                "upsert": "false",
            }
        )

    record = {
        "participant_id": participant_id,
        "user_id": user_id,
        "progress_amount": progress_amount,
        "description": description.strip(),
        "evidence_url": evidence_path,
        "status": "pending",
    }

    supabase.table(
        "challenge_submissions"
    ).insert(record).execute()


# =====================================================
# SUBMISSION HISTORY
# =====================================================

def render_submission_history(submissions):
    if not submissions:
        st.caption("You have not submitted any challenge progress yet.")
        return

    st.markdown("**Your submission history**")

    for submission in submissions:
        status = submission.get("status", "pending")
        amount = submission.get("progress_amount", 0)
        created = submission.get("created_at", "")

        with st.container(border=True):
            if status == "approved":
                st.success("Approved")
            elif status == "rejected":
                st.error("Rejected")
            else:
                st.info("Pending coordinator review")

            st.write(f"Submitted progress: {amount}")
            st.caption(f"Submitted: {created}")

            if submission.get("description"):
                st.write(submission["description"])

            if submission.get("review_feedback"):
                st.caption(
                    "Coordinator feedback: "
                    + submission["review_feedback"]
                )


# =====================================================
# CREATOR CHALLENGE FORM
# =====================================================

def render_create_challenge_form(supabase, user_id):
    st.subheader("🌱 Create a Community Challenge")

    st.write(
        "Have an environmental idea? Submit a challenge "
        "for the EcoLoop community to participate in."
    )

    with st.form("create_community_challenge_form"):
        title = st.text_input(
            "Challenge title",
            max_chars=120,
            placeholder="e.g. My Community Recycling Challenge"
        )

        description = st.text_area(
            "Challenge description",
            placeholder="Explain what participants should do and what impact it aims to create."
        )

        challenge_type = st.selectbox(
            "Participation type",
            ["individual", "group", "both"],
            format_func=lambda x: {
                "individual": "Individual",
                "group": "Group",
                "both": "Individual and Group",
            }[x]
        )

        target_quantity = st.number_input(
            "Target quantity",
            min_value=1,
            value=1,
            step=1
        )

        points_reward = st.number_input(
            "Suggested points reward",
            min_value=0,
            max_value=10000,
            value=100,
            step=10
        )

        start_date = st.date_input(
            "Proposed start date",
            value=date.today() + timedelta(days=7)
        )

        end_date = st.date_input(
            "Proposed end date",
            value=date.today() + timedelta(days=37)
        )

        submitted = st.form_submit_button(
            "Submit Challenge for Approval",
            use_container_width=True
        )

    if submitted:
        error = validate_challenge(
            title,
            description,
            start_date,
            end_date,
            target_quantity,
            points_reward
        )

        if error:
            st.error(error)
        else:
            try:
                create_community_challenge(
                    supabase,
                    user_id,
                    title,
                    description,
                    challenge_type,
                    int(target_quantity),
                    int(points_reward),
                    start_date,
                    end_date
                )

                st.session_state["challenge_success_message"] = (
                    "Challenge submitted successfully! "
                    "Your challenge has been sent for review "
                    "and will appear publicly once approved."
                )
                st.rerun()

            except Exception as e:
                st.error("Could not submit your challenge.")
                st.exception(e)




        


# =====================================================
# CREATOR SUBMISSION TRACKER
# =====================================================

def render_my_challenges(supabase, user_id, challenges):
    st.subheader("📋 My Challenge Submissions")

    if not challenges:
        st.caption("You haven't submitted any challenges yet.")
        return

    for challenge in challenges:
        status = challenge.get(
            "approval_status", "pending"
        )

        with st.container(border=True):
            st.markdown(f"**{challenge.get('title', 'Untitled')}**")

            if status == "approved":
                st.success("Approved and published")
            elif status == "rejected":
                st.error("Rejected")
            elif status == "changes_requested":
                st.warning("Changes requested")
            else:
                st.info("Awaiting approval")

            st.caption(
                f"Suggested reward: "
                f"{challenge.get('points_reward', 0)} points"
            )

            if challenge.get("review_feedback"):
                st.write("**Reviewer feedback:**")
                st.write(challenge["review_feedback"])

            if status == "changes_requested":
                challenge_id = str(challenge["id"])

                with st.expander("✏️ Edit and resubmit"):
                    with st.form(
                        key=f"edit_challenge_{challenge_id}"
                    ):
                        title = st.text_input(
                            "Challenge title",
                            value=challenge.get("title", ""),
                            max_chars=120
                        )

                        description = st.text_area(
                            "Description",
                            value=challenge.get("description", "")
                        )

                        current_type = challenge.get(
                            "challenge_type", "individual"
                        )

                        type_options = [
                            "individual", "group", "both"
                        ]

                        type_index = (
                            type_options.index(current_type)
                            if current_type in type_options
                            else 0
                        )

                        challenge_type = st.selectbox(
                            "Participation type",
                            type_options,
                            index=type_index,
                            key=f"edit_type_{challenge_id}"
                        )

                        target_quantity = st.number_input(
                            "Target quantity",
                            min_value=1,
                            value=int(
                                challenge.get("target_quantity") or 1
                            ),
                            step=1,
                            key=f"edit_target_{challenge_id}"
                        )

                        points_reward = st.number_input(
                            "Suggested points reward",
                            min_value=0,
                            max_value=10000,
                            value=int(
                                challenge.get("points_reward") or 0
                            ),
                            step=10,
                            key=f"edit_points_{challenge_id}"
                        )

                        try:
                            current_start = date.fromisoformat(
                                str(challenge["start_date"])[:10]
                            )
                        except (ValueError, TypeError, KeyError):
                            current_start = date.today()

                        try:
                            current_end = date.fromisoformat(
                                str(challenge["end_date"])[:10]
                            )
                        except (ValueError, TypeError, KeyError):
                            current_end = current_start + timedelta(days=30)

                        start_date = st.date_input(
                            "Start date",
                            value=current_start,
                            key=f"edit_start_{challenge_id}"
                        )

                        end_date = st.date_input(
                            "End date",
                            value=current_end,
                            key=f"edit_end_{challenge_id}"
                        )

                        resubmit = st.form_submit_button(
                            "Resubmit for Approval",
                            use_container_width=True
                        )

                        if resubmit:
                            error = validate_challenge(
                                title,
                                description,
                                start_date,
                                end_date,
                                target_quantity,
                                points_reward
                            )

                            if error:
                                st.error(error)
                            else:
                                try:
                                    update_community_challenge(
                                        supabase,
                                        challenge_id,
                                        user_id,
                                        title,
                                        description,
                                        challenge_type,
                                        int(target_quantity),
                                        int(points_reward),
                                        start_date,
                                        end_date
                                    )

                                    st.success(
                                        "Your revised challenge "
                                        "has been resubmitted."
                                    )
                                    st.rerun()

                                except Exception as e:
                                    st.error(
                                        "Could not resubmit your challenge."
                                    )
                                    st.exception(e)


# =====================================================
# REVIEWER APPROVAL CENTRE
# =====================================================

def render_challenge_review_centre(
    supabase,
    reviewer_id
):
    st.subheader("🛡️ Challenge Approval Centre")

    try:
        pending = get_pending_challenges(supabase)
    except Exception as e:
        st.error("Could not load pending challenges.")
        st.exception(e)
        return

    st.metric("Awaiting approval", len(pending))

    if not pending:
        st.success("There are no challenges awaiting approval.")
        return

    for challenge in pending:
        challenge_id = str(challenge["id"])

        with st.container(border=True):
            st.markdown(
                f"### {challenge.get('title', 'Untitled Challenge')}"
            )

            st.write(challenge.get("description", ""))

            st.caption(
                f"Participation: {challenge.get('challenge_type', '').title()} "
                f"· Target: {challenge.get('target_quantity', 0)} "
                f"· Suggested reward: {challenge.get('points_reward', 0)} points"
            )

            st.caption(
                f"Starts: {challenge.get('start_date', 'Not specified')} "
                f"· Ends: {challenge.get('end_date', 'Not specified')}"
            )

            st.caption(
                f"Submitted by: {challenge.get('submitted_by', 'Unknown')}"
            )

            feedback = st.text_area(
                "Feedback to creator",
                key=f"review_feedback_{challenge_id}",
                placeholder="Required when rejecting or requesting changes."
            )

            col1, col2, col3 = st.columns(3)

            if col1.button(
                "Approve",
                key=f"approve_{challenge_id}",
                use_container_width=True
            ):
                try:
                    review_challenge(
                        supabase,
                        challenge_id,
                        reviewer_id,
                        "approved"
                    )

                    st.success("Challenge approved and published.")
                    st.rerun()

                except Exception as e:
                    st.error("Could not approve this challenge.")
                    st.exception(e)

            if col2.button(
                "Request Changes",
                key=f"changes_{challenge_id}",
                use_container_width=True
            ):
                if not feedback.strip():
                    st.warning("Please explain what needs to change.")
                else:
                    try:
                        review_challenge(
                            supabase,
                            challenge_id,
                            reviewer_id,
                            "changes_requested",
                            feedback
                        )

                        st.success(
                            "Challenge returned to its creator for changes."
                        )
                        st.rerun()

                    except Exception as e:
                        st.error("Could not return this challenge.")
                        st.exception(e)

            if col3.button(
                "Reject",
                key=f"reject_{challenge_id}",
                use_container_width=True
            ):
                if not feedback.strip():
                    st.warning("Please provide a reason for rejection.")
                else:
                    try:
                        review_challenge(
                            supabase,
                            challenge_id,
                            reviewer_id,
                            "rejected",
                            feedback
                        )

                        st.success("Challenge rejected.")
                        st.rerun()

                    except Exception as e:
                        st.error("Could not reject this challenge.")
                        st.exception(e)


# =====================================================
# MAIN CHALLENGES PAGE
# =====================================================

def render_challenges_page(
    supabase,
    user_id=None,
    is_admin=False
):
    st.title("🌱 Environmental Challenges")

    show_challenge_success()

    st.caption(
        "Take action. Join a movement. "
        "Create measurable environmental impact."
    )

    if supabase is None:
        st.error("EcoLoop database connection is unavailable.")
        return

    # LOAD DATA

    try:
        challenges = get_challenges(supabase)

        participations = get_my_participation(
            supabase, user_id
        )

        submissions = get_my_submissions(
            supabase, user_id
        ) if user_id else []

        my_challenges = get_my_challenges(
            supabase, user_id
        ) if user_id else []

    except Exception as e:
        st.error("Could not load challenges.")
        st.exception(e)
        return

    participation_map = {
        str(item["challenge_id"]): item
        for item in participations
    }

    submissions_by_participant = {}

    for submission in submissions:
        participant_id = str(
            submission.get("participant_id")
        )

        submissions_by_participant.setdefault(
            participant_id, []
        ).append(submission)

    # SUMMARY

    completed_count = sum(
        1 for item in participations
        if item.get("completed") is True
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Published", len(challenges))
    col2.metric(
        "Joined",
        len(participations) if user_id else "—"
    )
    col3.metric(
        "Completed",
        completed_count if user_id else "—"
    )

    st.divider()

    # MEMBER CHALLENGE SUBMISSION

    if user_id:
        with st.expander(
            "➕ Create and Submit a Challenge",
            expanded=False
        ):
            render_create_challenge_form(
                supabase,
                user_id
            )

        with st.expander(
            "📋 My Challenge Submissions"
        ):
            render_my_challenges(
                supabase,
                user_id,
                my_challenges
            )
    else:
        st.info(
            "Log in or register to create challenges, "
            "submit ideas or join activities."
        )

    # REVIEWER AREA

    if is_admin and user_id:
        with st.expander(
            "🛡️ Challenge Approval Centre"
        ):
            render_challenge_review_centre(
                supabase,
                user_id
            )

        with st.expander(
            "🌍 Publish Starter Challenges"
        ):
            st.write(
                "Publish the seven official EcoLoop starter challenges."
            )

            if st.button(
                "Publish Starter Challenges",
                key="publish_starter_challenges",
                use_container_width=True
            ):
                try:
                    added = publish_starter_challenges(
                        supabase,
                        user_id
                    )

                    st.success(
                        f"{added} new starter challenges published."
                    )
                    st.rerun()

                except Exception as e:
                    st.error("Could not publish starter challenges.")
                    st.exception(e)

    st.divider()

    # CHALLENGE DISCOVERY

    st.subheader("🌍 Explore Environmental Challenges")

    search = st.text_input(
        "Search challenges",
        placeholder="Search by challenge name or description..."
    )

    participation_filter = st.selectbox(
        "Participation type",
        ["All", "Individual", "Group", "Both"]
    )

    type_map = {
        "Individual": "individual",
        "Group": "group",
        "Both": "both",
    }

    filtered = []

    for challenge in challenges:
        title = challenge.get("title") or ""
        description = challenge.get("description") or ""

        search_match = (
            search.lower() in title.lower()
            or search.lower() in description.lower()
        )

        challenge_type = challenge.get("challenge_type")

        type_match = (
            participation_filter == "All"
            or challenge_type == type_map.get(
                participation_filter
            )
        )

        if search_match and type_match:
            filtered.append(challenge)

    if not filtered:
        st.info("No matching published challenges found.")

    # DISPLAY PUBLISHED CHALLENGES

    for challenge in filtered:
        challenge_id = str(challenge["id"])
        joined = participation_map.get(challenge_id)

        challenge_type = challenge.get(
            "challenge_type", "individual"
        )

        reward = challenge.get("points_reward", 0) or 0
        target = challenge.get("target_quantity")

        with st.container(border=True):
            st.subheader(
                "🌱 " + challenge.get(
                    "title", "Environmental Challenge"
                )
            )

            st.write(challenge.get("description") or "")

            st.caption(
                f"Participation: {challenge_type.title()} "
                f"· Reward: {reward} points"
            )

            st.caption(
                f"Starts: {challenge.get('start_date', 'Not specified')} "
                f"· Ends: {challenge.get('end_date', 'Not specified')}"
            )

            if target is not None:
                st.caption(f"Target: {target}")

            if not user_id:
                st.info("Log in to join this challenge.")

            elif joined:
                st.success("You have joined this challenge.")

                progress = joined.get("progress", 0) or 0

                if target and float(target) > 0:
                    progress_value = min(
                        float(progress) / float(target), 1.0
                    )

                    st.progress(progress_value)

                    st.write(
                        f"Verified progress: {progress} / {target}"
                    )

                if joined.get("completed") is True:
                    st.success("🏆 Challenge completed!")

                else:
                    st.caption(
                        "Submit your progress below for "
                        "coordinator verification."
                    )

                    participant_id = str(joined["id"])

                    with st.expander(
                        "📤 Submit challenge progress"
                    ):
                        with st.form(
                            key=f"submission_form_{participant_id}"
                        ):
                            progress_amount = st.number_input(
                                "Progress achieved in this submission",
                                min_value=0.01,
                                value=1.0,
                                step=1.0
                            )

                            description = st.text_area(
                                "Describe what you accomplished",
                                placeholder=(
                                    "Explain the environmental "
                                    "activity you completed..."
                                )
                            )

                            uploaded_file = st.file_uploader(
                                "Upload photographic evidence (optional)",
                                type=["jpg", "jpeg", "png", "webp"],
                                help="Maximum file size: 5 MB."
                            )

                            submit_button = st.form_submit_button(
                                "Submit for verification",
                                use_container_width=True
                            )

                            if submit_button:
                                if not description.strip():
                                    st.error(
                                        "Please describe your activity."
                                    )

                                elif (
                                    uploaded_file is not None
                                    and len(uploaded_file.getvalue())
                                    > 5 * 1024 * 1024
                                ):
                                    st.error(
                                        "Your photograph exceeds "
                                        "the 5 MB limit."
                                    )

                                else:
                                    try:
                                        submit_challenge_progress(
                                            supabase,
                                            participant_id,
                                            user_id,
                                            progress_amount,
                                            description,
                                            uploaded_file
                                        )

                                        st.success(
                                            "Your progress has been "
                                            "submitted for coordinator review!"
                                        )

                                        st.rerun()

                                    except Exception as e:
                                        st.error(
                                            "Could not submit your progress."
                                        )
                                        st.exception(e)

                    history = submissions_by_participant.get(
                        participant_id, []
                    )

                    render_submission_history(history)

            elif challenge_type == "group":
                st.info(
                    "This challenge is for groups. "
                    "Group joining will be enabled after the "
                    "group participation database update."
                )

            else:
                if st.button(
                    "Join Challenge",
                    key=f"join_{challenge_id}",
                    use_container_width=True
                ):
                    try:
                        success, message = join_challenge(
                            supabase,
                            challenge_id,
                            user_id
                        )

                        if success:
                            st.success(message)
                        else:
                            st.info(message)

                        st.rerun()

                    except Exception as e:
                        st.error("Could not join this challenge.")
                        st.exception(e)

    # FOOTER

    st.divider()

    st.caption(
        "EcoLoop · Turning everyday environmental "
        "action into measurable community impact."
    )
