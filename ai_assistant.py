
import streamlit as st
import re


# ============================================================
# ECOLOOP ASSISTANT
# Built-in platform guidance — no external API required
# ============================================================

ASSISTANT_NAME = "EcoLoop Assistant"

WELCOME_MESSAGE = """
Welcome to **EcoLoop!** 🌱

I'm EcoLoop Assistant, your guide to using the platform.

I can help you understand EcoLoop's features, find your way around
the application and learn how to use the different services.

You can ask me about EcoLoop Market, EcoLoop Connect, Challenges,
Action Gallery, Learn & Grow, EcoLoop points, advertising,
your profile and more.

**What would you like help with today?**
"""


# ============================================================
# KNOWLEDGE BASE
# ============================================================

HELP_TOPICS = {

    "advertising": {
        "keywords": [
            "advertise", "advertising", "advertisement", "advertisements",
            "place an ad", "post an ad", "run an ad", "create an ad",
            "promote my business", "promote my organisation",
            "promote my organization", "promote my product",
            "promote my service", "promote my brand",
            "business promotion", "paid promotion", "sponsor",
            "sponsorship", "advertise with ecoloop",
            "how can i advertise", "how do i advertise",
            "i want to advertise", "i want an ad",
            "i want to promote", "marketing on ecoloop"
        ],
        "title": "Advertise with EcoLoop",
        "answer": """
**Advertise with EcoLoop!** 📢

Would you like to promote your business, organisation, product,
service or initiative on EcoLoop?

We welcome advertising enquiries from businesses, organisations
and individuals interested in reaching the EcoLoop community.

**Get in touch with us:**

📱 **WhatsApp:** 0776537793

📧 **Email:** nextgenimpacthubngih@gmail.com

Contact the Next Gen Impact Hub (NGIH) team to discuss advertising
opportunities and available placements.

We look forward to hearing from you!
"""
    },

    "getting_started": {
        "keywords": [
            "what is ecoloop", "about ecoloop", "how does ecoloop work",
            "getting started", "what can i do", "how do i start",
            "introduce ecoloop", "application"
        ],
        "title": "Getting started with EcoLoop",
        "answer": """
EcoLoop is a platform designed to encourage environmental action,
community participation, learning and collaboration.

Here are some of the things you can explore:

- **EcoLoop:** Access environmental activities and waste-related features.
- **EcoLoop Market:** Discover and manage marketplace listings.
- **EcoLoop Connect:** Interact with other members through community features.
- **Challenges:** Explore environmental challenges.
- **Action Gallery:** Share and view environmental activities.
- **Learn & Grow:** Access reading materials and educational resources.
- **Eco Quizzes:** Test your knowledge through available quizzes.
- **Points and Leaderboard:** Follow your participation and progress.
- **Account:** Manage your profile and account information.

You can explore these sections from the application navigation.
"""
    },

    "market": {
        "keywords": [
            "market", "marketplace", "listing", "listings",
            "sell", "selling", "buy", "buying", "wanted materials",
            "saved listings", "my listings"
        ],
        "title": "EcoLoop Market",
        "answer": """
**EcoLoop Market** is where members can explore available listings
and manage their marketplace activities.

You can:

- Browse existing listings.
- Create a listing.
- View and manage your own listings.
- Save listings for later.
- Explore wanted materials.

To get started, open **EcoLoop Market** from the application
navigation and select the relevant section.

Only create listings that follow EcoLoop's marketplace rules.
"""
    },

    "connect": {
        "keywords": [
            "connect", "community", "chat", "chats", "message",
            "messages", "stories", "community stories", "talk to people"
        ],
        "title": "EcoLoop Connect",
        "answer": """
**EcoLoop Connect** helps members interact with the wider EcoLoop
community.

It includes:

- Chats and conversations.
- Stories.

You can also use **View and edit my profile** at the top of
EcoLoop Connect to access your profile.

Open **EcoLoop Connect** to access these features.

Remember to communicate respectfully and avoid sharing sensitive
personal information with people you do not know.
"""
    },

    "challenges": {
        "keywords": [
            "challenge", "challenges", "participate",
            "join challenge", "environmental challenge"
        ],
        "title": "Challenges",
        "answer": """
The **Challenges** section allows members to explore and participate
in environmental activities.

Open **Challenges** from the Community section of the application.

Members can submit challenges, but submissions must be reviewed
and approved before they are published.

Read the information provided for each challenge before participating.
"""
    },

    "gallery": {
        "keywords": [
            "action gallery", "gallery", "upload activity",
            "share activity", "environmental activity",
            "post activity", "my activities"
        ],
        "title": "Action Gallery",
        "answer": """
The **Action Gallery** is a place where members can share and view
environmental activities.

You can explore contributions from the community and, where the
available options permit, share your own activities.

Before posting, make sure your contribution is accurate and that
you have permission to share any photographs or information involving
other people.
"""
    },

    "learning": {
        "keywords": [
            "learn", "learning", "learn and grow", "learn & grow",
            "reading materials", "reading material", "study material",
            "resources", "educational materials", "documents"
        ],
        "title": "Learn & Grow",
        "answer": """
**Learn & Grow** provides access to educational reading materials
and learning resources.

To explore the available resources:

1. Open **Learn & Grow**.
2. Select **Explore & Learn**.
3. Browse the available reading materials.
4. Open a resource you want to read.

Some materials may be uploaded by EcoLoop administrators.
The resources available to you depend on what has been published.
"""
    },

    "quizzes": {
        "keywords": [
            "quiz", "quizzes", "eco quiz", "eco quizzes",
            "take a quiz", "quiz results"
        ],
        "title": "Eco Quizzes",
        "answer": """
**Eco Quizzes** gives members an opportunity to test their knowledge
through available quizzes.

Open **Learn & Grow**, then select **Eco Quizzes**.

Read each question carefully and follow the instructions provided
in the quiz.

I can explain how to access quizzes, but I won't provide quiz answers
on your behalf.
"""
    },

    "points": {
        "keywords": [
            "points", "my points", "earn points", "leaderboard",
            "ranking", "rank", "score", "points system"
        ],
        "title": "Points and Leaderboard",
        "answer": """
EcoLoop uses a points system to recognise member participation
in eligible activities.

The **Leaderboard** allows members to view rankings based on
the points recorded by the application.

Your points and ranking depend on eligible activities and the
platform's configured rules.

The EcoLoop Assistant does not earn points, participate in rankings
or compete with members.
"""
    },

    "nodes": {
        "keywords": [
            "ecoloop nodes", "nodes", "station", "stations",
            "record waste", "waste recording", "collection management",
            "environmental impact", "waste collection"
        ],
        "title": "EcoLoop environmental features",
        "answer": """
EcoLoop includes environmental features that support waste-related
activities and environmental participation.

Some of these include:

- **Node Stations:** Access information about collection stations.
- **Record Waste:** Access the waste-recording feature.
- **Collection Management:** Explore collection-management tools.
- **Environmental Impact:** View environmental impact information.

Open the relevant section from the EcoLoop navigation to explore
the options available to your account.

Follow the instructions displayed by the application when recording
or submitting information.
"""
    },

    "profile": {
        "keywords": [
            "profile", "my profile", "account", "profile picture",
            "profile photo", "avatar", "upload picture", "change picture",
            "change photo", "bio", "biography", "edit profile",
            "update profile"
        ],
        "title": "Account and profile management",
        "answer": """
You can manage your account and profile through the **Account**
section of EcoLoop.

For profile information:

1. Open **Account**.
2. Select **My Profile**.
3. Look for the available profile-editing options.
4. Update the information you want to change.
5. If a profile-photo upload option is available, select it and
   choose an appropriate image from your device.
6. Save your changes using the option provided.

Your profile helps other members recognise you and understand
the information you choose to share.

Before saving personal information, check what the application
displays to other members. Avoid including private information
such as passwords, identification numbers or your home address.
"""
    },

    "notifications": {
        "keywords": [
            "notification", "notifications", "notification centre",
            "alerts", "updates", "messages notification"
        ],
        "title": "Notifications Centre",
        "answer": """
The **Notifications Centre** is where you can access notifications
and updates provided by EcoLoop.

Open the Community section and select **Notifications Centre**
to see the notifications available to your account.
"""
    },

    "help": {
        "keywords": [
            "help", "support", "problem", "issue", "error",
            "something is wrong", "not working", "cannot access",
            "can't access", "how do i use"
        ],
        "title": "Getting help",
        "answer": """
I'm here to help you understand and navigate EcoLoop.

Please describe the feature you are trying to use and what is
happening.

I can guide you through the available features, but I cannot directly
change your account, reset your password or perform administrative
actions for you.

For account-specific problems or technical issues, contact the
appropriate EcoLoop administrator.
"""
    }
}


# ============================================================
# CASUAL CONVERSATION
# ============================================================

CASUAL_RESPONSES = {

    "greetings": {
        "hi": "Hey! 👋 Welcome to EcoLoop. What can I help you with today?",
        "hello": "Hello! 🌱 Welcome to EcoLoop. How can I help?",
        "hey": "Hey there! 👋 What would you like to know about EcoLoop?",
        "wassup": "Wassup! 😄 Welcome to EcoLoop. What can I help you find?",
        "sup": "Hey! 👋 What can I help you with?",
        "how are you": "I'm doing great and ready to help you explore EcoLoop! 🌱 What can I help you with?",
        "good morning": "Good morning! ☀️ Welcome to EcoLoop. How can I help?",
        "morning": "Good morning! ☀️ Welcome to EcoLoop. What can I help you with?",
        "good afternoon": "Good afternoon! 🌱 Welcome to EcoLoop. How can I help?",
        "afternoon": "Good afternoon! 🌱 What can I help you with?",
        "good evening": "Good evening! 👋 Welcome to EcoLoop. How can I assist you?",
        "evening": "Good evening! 👋 What can I help you with?",
        "good night": "Goodnight! 🌙 Have a peaceful night. Thanks for visiting EcoLoop!",
        "goodnight": "Goodnight! 🌙 Have a peaceful night. Thanks for visiting EcoLoop!"
    },

    "thanks": {
        "thanks": "You're welcome! 🌱 Happy to help.",
        "thank you": "You're very welcome! Let me know if you need help exploring EcoLoop.",
        "thank you very much": "You're very welcome! 🌱 Glad I could help.",
        "thankyou": "You're welcome! 😊",
        "thank u": "You're welcome! 😊",
        "thanks a lot": "You're very welcome! Happy to help.",
        "many thanks": "You're welcome! 🌱",
        "thx": "No problem! 😄",
        "thanx": "You're welcome! 😊",
        "appreciate it": "Glad I could help! 🌱"
    },

    "goodbye": {
        "bye": "See you around EcoLoop! 👋",
        "goodbye": "Goodbye! Keep making a positive impact. 🌍",
        "see you": "See you! Keep exploring EcoLoop. 🌱",
        "see you later": "See you later! 👋 Keep making a positive impact."
    }
}


# ============================================================
# TEXT NORMALISATION
# ============================================================

def normalise_text(text):
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s&]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    replacements = {
        "hie": "hi",
        "hir": "hi",
        "hii": "hi",
        "hiii": "hi",
        "heyy": "hey",
        "heyyy": "hey",
        "helloo": "hello",
        "hellooo": "hello",
        "sujp": "sup",
        "whatsup": "wassup",
        "what up": "wassup",
        "thanx": "thanks",
        "thnx": "thanks",
        "thanky you": "thank you",
        "thankyou": "thank you",
        "thank u": "thank you",
        "goodnight": "good night"
    }

    # Apply phrase replacements before individual word replacements.
    for original, replacement in replacements.items():
        if " " in original:
            text = re.sub(
                r"\b" + re.escape(original) + r"\b",
                replacement,
                text
            )

    words = text.split()

    word_replacements = {
        "hie": "hi",
        "hir": "hi",
        "hii": "hi",
        "hiii": "hi",
        "heyy": "hey",
        "heyyy": "hey",
        "helloo": "hello",
        "hellooo": "hello",
        "sujp": "sup",
        "whatsup": "wassup",
        "thanx": "thanks",
        "thnx": "thanks"
    }

    words = [
        word_replacements.get(word, word)
        for word in words
    ]

    return " ".join(words)


# ============================================================
# CASUAL RESPONSE MATCHING
# ============================================================

def get_casual_response(message):

    for category in CASUAL_RESPONSES.values():
        if message in category:
            return category[message]

    return None


# ============================================================
# MAIN RESPONSE ENGINE
# ============================================================

def get_assistant_response(user_message):

    message = normalise_text(user_message)

    if not message:
        return "Please enter a question so I can help you."

    # Handle greetings, thanks and goodbyes first.
    casual_response = get_casual_response(message)

    if casual_response:
        return casual_response

    # Match the most relevant knowledge-base topic.
    best_topic = None
    best_score = 0

    for topic, details in HELP_TOPICS.items():

        score = 0

        for keyword in details["keywords"]:

            normalised_keyword = normalise_text(keyword)

            if normalised_keyword == message:
                score += 5

            elif normalised_keyword in message:
                score += 3

            elif all(
                word in message.split()
                for word in normalised_keyword.split()
            ):
                score += 1

        if score > best_score:
            best_score = score
            best_topic = topic

    if best_topic and best_score > 0:
        return HELP_TOPICS[best_topic]["answer"]

    return """
I'm not completely sure which EcoLoop feature you're asking about.

I can currently help you with:

- Getting started with EcoLoop.
- EcoLoop Market.
- EcoLoop Connect.
- Challenges and Action Gallery.
- Learn & Grow and Eco Quizzes.
- Points and Leaderboard.
- EcoLoop Nodes and waste recording.
- Advertising with EcoLoop.
- Account and profile management.
- Notifications and general navigation.

Could you describe what you're trying to do?

I'll help you find the right section.
"""


# ============================================================
# CHAT MANAGEMENT
# ============================================================

def initialise_assistant():

    if "ecoloop_assistant_messages" not in st.session_state:

        st.session_state.ecoloop_assistant_messages = [
            {
                "role": "assistant",
                "content": WELCOME_MESSAGE
            }
        ]


def process_message(message):

    if not message or not message.strip():
        return

    st.session_state.ecoloop_assistant_messages.append({
        "role": "user",
        "content": message.strip()
    })

    response = get_assistant_response(message)

    st.session_state.ecoloop_assistant_messages.append({
        "role": "assistant",
        "content": response
    })


def ask_suggested_question(question):

    st.session_state.ecoloop_assistant_pending = question


# ============================================================
# MAIN PAGE
# ============================================================

def render_ai_assistant():

    initialise_assistant()

    st.title("🌱 EcoLoop Assistant")

    st.caption(
        "Your guide to understanding and navigating EcoLoop."
    )

    st.info(
        "I can help you find features, understand how EcoLoop works "
        "and learn how to use the platform."
    )

    # Suggested questions
    st.markdown("### What can I help you with?")

    suggestions = [
        "What is EcoLoop?",
        "How do I use EcoLoop Market?",
        "How do I upload my profile picture?",
        "How does EcoLoop Connect work?",
        "Where can I find reading materials?",
        "How do points and the leaderboard work?",
        "How can I advertise with EcoLoop?"
    ]

    for index in range(0, len(suggestions), 2):

        columns = st.columns(2)

        for offset in range(2):

            item_index = index + offset

            if item_index < len(suggestions):

                question = suggestions[item_index]

                if columns[offset].button(
                    question,
                    key=f"ecoloop_assistant_suggestion_{item_index}",
                    use_container_width=True
                ):
                    ask_suggested_question(question)

    st.divider()

    # Conversation controls
    header_col, clear_col = st.columns([4, 1])

    with header_col:
        st.markdown("### Conversation")

    with clear_col:

        if st.button(
            "New chat",
            key="ecoloop_assistant_new_chat"
        ):

            st.session_state.ecoloop_assistant_messages = [
                {
                    "role": "assistant",
                    "content": WELCOME_MESSAGE
                }
            ]

            st.rerun()

    # Display conversation
    for message in st.session_state.ecoloop_assistant_messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Process suggested question
    pending = st.session_state.pop(
        "ecoloop_assistant_pending",
        None
    )

    if pending:
        process_message(pending)
        st.rerun()

    # Chat input
    user_message = st.chat_input(
        "Ask me how to use EcoLoop..."
    )

    if user_message:
        process_message(user_message)
        st.rerun()

    st.divider()

    st.caption(
        "EcoLoop Assistant provides platform guidance. "
        "It does not earn points, participate in the leaderboard "
        "or make changes to your account."
    )
