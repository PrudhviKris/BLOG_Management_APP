# Mock FAQ knowledge base for BlogHub AI Assistant

FAQS = [
    {"id": 1, "question": "What is this blog platform?", "answer": "BlogHub is a FastAPI-based blogging platform where users can create posts, upload images, comment, like posts, manage subscriptions, receive notifications, and view personal analytics."},
    {"id": 2, "question": "How do I create a post?", "answer": "Log in first, then use the POST /posts endpoint with your title, content, and optional image. The post is created under your account."},
    {"id": 3, "question": "How do I update my post?", "answer": "Use PUT /posts/{post_id} while authenticated. You can update the title and content and optionally upload a new image. You can update only your own posts."},
    {"id": 4, "question": "How do I delete my post?", "answer": "Use DELETE /posts/{post_id} with your JWT access token. You can delete only posts that belong to you."},
    {"id": 5, "question": "How do I upload an image?", "answer": "When creating or updating a post, upload an image together with the post form. JPEG, PNG, and WebP images are supported, with a maximum size of 5 MB."},
    {"id": 6, "question": "What image formats are supported?", "answer": "BlogHub currently accepts JPEG, PNG, and WebP images. The maximum image size is 5 MB."},
    {"id": 7, "question": "How do I search posts?", "answer": "Use GET /posts with the search query parameter, for example /posts?search=python. The search checks post titles and content."},
    {"id": 8, "question": "How does pagination work?", "answer": "GET /posts supports page and limit parameters. For example, /posts?page=1&limit=10 returns the first page with up to 10 posts."},
    {"id": 9, "question": "How do I comment on a post?", "answer": "Log in and send a POST request to /posts/{post_id}/comments with the comment text. The post author receives an in-app notification and an email notification when someone else comments."},
    {"id": 10, "question": "How do I like a post?", "answer": "While logged in, send POST /posts/{post_id}/like. You can like a post only once. The post author receives a notification when another user likes the post."},
    {"id": 11, "question": "How do I unlike a post?", "answer": "Use DELETE /posts/{post_id}/like while authenticated. You can unlike a post that you previously liked."},
    {"id": 12, "question": "How do I see my posts?", "answer": "Use GET /posts/mine with your JWT token. The dashboard also displays your posts and engagement analytics."},
    {"id": 13, "question": "What are the subscription plans?", "answer": "BlogHub has Basic, Premium, and Pro plans. Basic allows up to 2 posts, Premium allows up to 5 posts, and Pro provides unlimited access."},
    {"id": 14, "question": "What is the Basic plan limit?", "answer": "The Basic plan allows a user to create up to 2 posts, subject to the subscription limits configured in the application."},
    {"id": 15, "question": "What is the Premium plan limit?", "answer": "The Premium plan allows a user to create up to 5 posts, subject to the subscription limits configured in the application."},
    {"id": 16, "question": "What does the Pro plan provide?", "answer": "The Pro plan provides unlimited access to the application's supported blog features and does not impose the normal post limit."},
    {"id": 17, "question": "How do I upgrade my subscription?", "answer": "After logging in, choose a plan and use the subscription endpoint POST /subscriptions/subscribe/{plan_id}. A billing record and invoice are generated for the subscription."},
    {"id": 18, "question": "How do email notifications work?", "answer": "When another user comments on or likes your post, BlogHub creates an in-app notification and sends an email notification in the background using the configured SMTP service."},
    {"id": 19, "question": "Where can I see my dashboard?", "answer": "Open /dashboard after starting the FastAPI application. Log in to view your personal post, comment, like, notification, and engagement information."},
    {"id": 20, "question": "How can I get support?", "answer": "Use this AI Assistant for common BlogHub questions. For API-level details, open /docs to view the interactive FastAPI documentation."},
]

def get_faqs():
    return FAQS

def find_faq_answer(message: str):
    text = " ".join(message.lower().strip().split())

    # Strong phrase matches first.
    phrase_map = [
        (["create a post", "create post", "new post"], 2),
        (["update my post", "edit my post", "update post"], 3),
        (["delete my post", "delete post"], 4),
        (["upload an image", "upload image"], 5),
        (["image format", "image formats", "supported image"], 6),
        (["search posts", "search post"], 7),
        (["pagination", "page limit"], 8),
        (["comment on", "make a comment", "post a comment"], 9),
        (["like a post", "like post"], 10),
        (["unlike", "remove my like"], 11),
        (["my posts", "see my posts"], 12),
        (["subscription plans", "plans", "what plans"], 13),
        (["basic plan", "basic limit"], 14),
        (["premium plan", "premium limit"], 15),
        (["pro plan", "pro limit", "pro provide"], 16),
        (["upgrade", "buy premium", "buy pro", "subscribe"], 17),
        (["email notification", "email notifications"], 18),
        (["dashboard", "where is my dashboard"], 19),
        (["support", "help", "contact"], 20),
        (["what is this", "what is bloghub", "blog platform"], 1),
    ]

    for phrases, faq_id in phrase_map:
        if any(phrase in text for phrase in phrases):
            faq = next(item for item in FAQS if item["id"] == faq_id)
            return faq

    # Simple keyword scoring fallback.
    keywords = {
        1: ["bloghub", "platform", "blogging"],
        2: ["create", "post"],
        3: ["update", "edit"],
        4: ["delete", "remove", "post"],
        5: ["upload", "photo", "picture", "image"],
        6: ["format", "jpeg", "png", "webp"],
        7: ["search", "find", "posts"],
        8: ["pagination", "page", "limit"],
        9: ["comment", "comments"],
        10: ["like", "likes"],
        11: ["unlike", "unlike"],
        12: ["mine", "my posts"],
        13: ["subscription", "plans", "plan"],
        14: ["basic"],
        15: ["premium"],
        16: ["pro", "unlimited"],
        17: ["upgrade", "subscribe", "buy"],
        18: ["email", "notification"],
        19: ["dashboard", "analytics"],
        20: ["support", "help"],
    }

    scores = {}
    for faq_id, words in keywords.items():
        score = sum(1 for word in words if word in text)
        if score:
            scores[faq_id] = score

    if scores:
        faq_id = max(scores, key=scores.get)
        return next(item for item in FAQS if item["id"] == faq_id)

    return None