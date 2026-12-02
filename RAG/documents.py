FAQ_DOCUMENTS = [

    # =========================================================
    # AUTHENTICATION & USER ACCOUNT
    # =========================================================

    {
        "id": 1,
        "question": "How do I create a user account?",
        "answer": (
            "You can create an account using the user registration "
            "functionality. Provide a username, email address, and "
            "password that satisfy the application's validation rules."
        ),
    },

    {
        "id": 2,
        "question": "How do I register for Blog_APP?",
        "answer": (
            "Use the registration endpoint or registration interface "
            "to create your Blog_APP account. You need to provide a "
            "valid username, email address, and password."
        ),
    },

    {
        "id": 3,
        "question": "How do I log in?",
        "answer": (
            "Use the login functionality with your registered account "
            "credentials. After successful authentication, the system "
            "provides a JWT access token that is used for protected "
            "operations."
        ),
    },

    {
        "id": 4,
        "question": "What is JWT authentication used for?",
        "answer": (
            "JWT authentication is used to securely identify logged-in "
            "users when accessing protected Blog_APP functionality such "
            "as creating posts, comments, likes, subscriptions, and "
            "personal dashboard information."
        ),
    },

    {
        "id": 5,
        "question": "Why do I need to log in before using some features?",
        "answer": (
            "Some Blog_APP features are restricted to authenticated "
            "users. Login allows the system to identify your account "
            "and apply the appropriate permissions and subscription "
            "limits."
        ),
    },

    {
        "id": 6,
        "question": "Can one user access another user's private information?",
        "answer": (
            "Protected user-specific information should only be "
            "available to the authenticated user who owns that data. "
            "The personal dashboard, for example, is designed to "
            "display the current user's own statistics."
        ),
    },

    {
        "id": 7,
        "question": "What happens if my login token is invalid?",
        "answer": (
            "A protected endpoint will reject an invalid or expired "
            "authentication token. You should authenticate again and "
            "use a valid JWT access token."
        ),
    },

    # =========================================================
    # POSTS
    # =========================================================

    {
        "id": 8,
        "question": "How do I create a post?",
        "answer": (
            "Log in to Blog_APP and use the post creation functionality. "
            "Provide a title and content, and optionally upload an image."
        ),
    },

    {
        "id": 9,
        "question": "What information is required to create a post?",
        "answer": (
            "A post requires a title and content. An image can be "
            "provided optionally when image upload is supported."
        ),
    },

    {
        "id": 10,
        "question": "How do I update my post?",
        "answer": (
            "You can update posts belonging to your account using the "
            "post update functionality. Provide the updated title and "
            "content."
        ),
    },

    {
        "id": 11,
        "question": "Can I edit another user's post?",
        "answer": (
            "No. Post modification should be restricted to the owner "
            "of the post. You can update posts that belong to your "
            "authenticated account."
        ),
    },

    {
        "id": 12,
        "question": "How do I delete my post?",
        "answer": (
            "Use the post deletion functionality for a post belonging "
            "to your account. Users should not be able to delete "
            "another user's post."
        ),
    },

    {
        "id": 13,
        "question": "Can I delete another user's post?",
        "answer": (
            "No. Normal users can delete only posts that belong to "
            "their own account."
        ),
    },

    {
        "id": 14,
        "question": "How do I view blog posts?",
        "answer": (
            "Blog posts can be retrieved through the post listing "
            "functionality. The API supports listing posts and "
            "returning their title, content, image information, "
            "author information, and creation time."
        ),
    },

    {
        "id": 15,
        "question": "How do I search for posts?",
        "answer": (
            "Blog_APP provides post search functionality. Use the "
            "available search parameter when requesting the post "
            "listing to find relevant posts."
        ),
    },

    {
        "id": 16,
        "question": "How does pagination work for posts?",
        "answer": (
            "Post listings support pagination using page and limit "
            "parameters. The response can include the current page, "
            "limit, total number of posts, and total number of pages."
        ),
    },

    {
        "id": 17,
        "question": "Why can't I create another post?",
        "answer": (
            "Your ability to create posts depends on your active "
            "subscription plan and its configured post limit. If "
            "you have reached your plan limit, you must upgrade your "
            "plan to continue creating posts."
        ),
    },

    # =========================================================
    # IMAGES
    # =========================================================

    {
        "id": 18,
        "question": "How do I upload an image to my post?",
        "answer": (
            "An image can be uploaded when creating a post through "
            "the image upload functionality. The uploaded file is "
            "stored by the application and its path is associated "
            "with the post."
        ),
    },

    {
        "id": 19,
        "question": "Where are uploaded post images stored?",
        "answer": (
            "Uploaded post images are stored under the application's "
            "media/posts directory. The database stores the image "
            "path associated with the post."
        ),
    },

    {
        "id": 20,
        "question": "What image formats can I upload?",
        "answer": (
            "Use standard web image formats such as JPG or PNG for "
            "post image uploads, subject to the application's "
            "configured upload validation."
        ),
    },

    {
        "id": 21,
        "question": "Can a post have an image?",
        "answer": (
            "Yes. Posts can optionally have an associated image. "
            "The image field stores the path of the uploaded image."
        ),
    },

    {
        "id": 22,
        "question": "Why is my uploaded image not appearing?",
        "answer": (
            "Check that the image was uploaded successfully, that "
            "the stored media path is correct, and that the FastAPI "
            "application is serving the media directory correctly."
        ),
    },

    # =========================================================
    # COMMENTS & LIKES
    # =========================================================

    {
        "id": 23,
        "question": "How do I comment on a post?",
        "answer": (
            "Log in to your account, select the post, and use the "
            "comment functionality. Submit the text of your comment "
            "to create the comment."
        ),
    },

    {
        "id": 24,
        "question": "Can I comment on another user's post?",
        "answer": (
            "Yes. Authenticated users can interact with posts through "
            "the comment functionality, subject to their subscription "
            "interaction limits."
        ),
    },

    {
        "id": 25,
        "question": "How do I like a post?",
        "answer": (
            "While logged in, use the like functionality for the "
            "post. The system records the relationship between the "
            "user and the post."
        ),
    },

    {
        "id": 26,
        "question": "How do I unlike a post?",
        "answer": (
            "If you have already liked a post, use the unlike "
            "functionality to remove your like from that post."
        ),
    },

    {
        "id": 27,
        "question": "Can I like the same post multiple times?",
        "answer": (
            "No. The application prevents duplicate likes from the "
            "same user on the same post."
        ),
    },

    {
        "id": 28,
        "question": "Why can't I comment or like a post?",
        "answer": (
            "Interaction limits depend on your subscription plan. "
            "If you have reached your allowed interaction limit, "
            "the system may require you to upgrade your plan."
        ),
    },

    # =========================================================
    # SUBSCRIPTIONS
    # =========================================================

    {
        "id": 29,
        "question": "What subscription plans are available?",
        "answer": (
            "Blog_APP currently provides three subscription plans: "
            "Basic, Premium, and Pro."
        ),
    },

    {
        "id": 30,
        "question": "What is the Basic plan?",
        "answer": (
            "The Basic plan provides limited access to Blog_APP "
            "features. Under the current configuration, Basic users "
            "can create up to 2 posts."
        ),
    },

    {
        "id": 31,
        "question": "How many posts can Basic users create?",
        "answer": (
            "Basic users can create up to 2 posts according to the "
            "current Blog_APP subscription configuration."
        ),
    },

    {
        "id": 32,
        "question": "What is the Premium plan?",
        "answer": (
            "Premium provides higher limits than Basic. Under the "
            "current configuration, Premium users can create up to "
            "5 posts."
        ),
    },

    {
        "id": 33,
        "question": "How many posts can Premium users create?",
        "answer": (
            "Premium users can create up to 5 posts according to "
            "the current Blog_APP subscription configuration."
        ),
    },

    {
        "id": 34,
        "question": "What does the Pro plan provide?",
        "answer": (
            "The Pro plan provides unlimited access to the available "
            "Blog_APP features according to the current subscription "
            "configuration."
        ),
    },

    {
        "id": 35,
        "question": "Why should I upgrade to Premium or Pro?",
        "answer": (
            "Upgrading can increase or remove usage restrictions. "
            "Premium provides higher limits than Basic, while Pro "
            "provides unlimited access to the available features."
        ),
    },

    # =========================================================
    # BILLING & INVOICES
    # =========================================================

    {
        "id": 36,
        "question": "How do I upgrade my subscription?",
        "answer": (
            "Use the subscription functionality in Blog_APP, select "
            "the desired plan, and complete the subscription process."
        ),
    },

    {
        "id": 37,
        "question": "How are subscription invoices generated?",
        "answer": (
            "When a user subscribes to a plan, the system generates "
            "a PDF invoice containing details such as the user, plan, "
            "price, subscription dates, and transaction information."
        ),
    },

    {
        "id": 38,
        "question": "Where are invoice PDFs stored?",
        "answer": (
            "Generated invoice PDFs are stored under the application's "
            "media/invoices directory, and the corresponding file "
            "path can be stored for future reference."
        ),
    },

    {
        "id": 39,
        "question": "What information is included in an invoice?",
        "answer": (
            "An invoice can contain the user's name, subscription "
            "plan, price, start date, end date, and a sample or "
            "generated transaction ID."
        ),
    },

    # =========================================================
    # EMAIL NOTIFICATIONS
    # =========================================================

    {
        "id": 40,
        "question": "How do email notifications work?",
        "answer": (
            "Blog_APP sends email notifications when someone comments "
            "on or likes one of your blog posts. The notification "
            "contains activity information such as the post title, "
            "user involved, and timestamp."
        ),
    },

    {
        "id": 41,
        "question": "Will I receive an email when someone likes my post?",
        "answer": (
            "Yes. The email notification system is designed to send "
            "a notification to the post author when another user "
            "likes their post."
        ),
    },

    {
        "id": 42,
        "question": "Will I receive an email when someone comments on my post?",
        "answer": (
            "Yes. The email notification system sends a notification "
            "to the post author when another user comments on their "
            "post."
        ),
    },

    {
        "id": 43,
        "question": "Why did I not receive an email notification?",
        "answer": (
            "Check that the email notification system is configured "
            "correctly, that SMTP credentials are valid, and that "
            "the notification was triggered. For development, "
            "Mailtrap can be used to inspect sent messages."
        ),
    },

    # =========================================================
    # DASHBOARD & ANALYTICS
    # =========================================================

    {
        "id": 44,
        "question": "Where can I see my dashboard?",
        "answer": (
            "Your personal dashboard is available at the /dashboard "
            "page. It provides user-specific statistics and "
            "analytics."
        ),
    },

    {
        "id": 45,
        "question": "What information does my dashboard show?",
        "answer": (
            "The dashboard can show statistics such as total posts "
            "created, comments made, likes received, and post views "
            "when view tracking is enabled."
        ),
    },

    {
        "id": 46,
        "question": "Can another user see my dashboard statistics?",
        "answer": (
            "The dashboard is designed to show personal statistics "
            "for the authenticated user. Users should only be able "
            "to access their own dashboard data."
        ),
    },

    {
        "id": 47,
        "question": "Why are my dashboard statistics different?",
        "answer": (
            "Dashboard statistics are calculated from the current "
            "application data. Changes to posts, comments, likes, "
            "or other activity can change the displayed totals."
        ),
    },

    # =========================================================
    # AI ASSISTANT
    # =========================================================

    {
        "id": 48,
        "question": "What is the Blog_APP AI Assistant?",
        "answer": (
            "The Blog_APP AI Assistant is designed to help users "
            "with questions and issues related specifically to the "
            "Blog Management System."
        ),
    },

    {
        "id": 49,
        "question": "What questions can I ask the Blog_APP AI Assistant?",
        "answer": (
            "You can ask about Blog_APP features such as accounts, "
            "authentication, posts, images, comments, likes, "
            "subscriptions, billing, invoices, email notifications, "
            "dashboard analytics, and other application-related issues."
        ),
    },

    {
        "id": 50,
        "question": "What should I do if my question is not related to Blog_APP?",
        "answer": (
            "The AI Assistant is restricted to Blog_APP-related "
            "questions and issues. Please ask relevant queries or "
            "issues related to the Blog Management System."
        ),
    },
    # =========================================================
    # DRAFTS, SCHEDULING & IN-APP NOTIFICATIONS
    # =========================================================

    {
        "id": 51,
        "question": "Can I save a post as a draft?",
        "answer": (
            "Yes. When creating a post, choose Save as Draft. Drafts "
            "are private: only you can see them, and they do not "
            "appear in the public post feed until you publish them."
        ),
    },

    {
        "id": 52,
        "question": "How do I schedule a post?",
        "answer": (
            "When creating a post, choose Schedule Post and pick a "
            "future date and time. The post stays private until that "
            "time, then a background job publishes it automatically "
            "and you receive a notification."
        ),
    },

    {
        "id": 53,
        "question": "Where can I see my notifications?",
        "answer": (
            "Open the dashboard and click the bell icon, or scroll to "
            "the Notifications section. You get in-app notifications "
            "when someone likes or comments on your post, when you "
            "subscribe to a plan, and when a scheduled post is "
            "published. Unread notifications are highlighted."
        ),
    },

    {
        "id": 54,
        "question": "What are the limits of each subscription plan?",
        "answer": (
            "Basic is free and allows 2 posts, 10 likes and 5 "
            "comments. Premium costs 499 and allows 5 posts, 50 likes "
            "and 25 comments. Pro costs 999 and has no limits."
        ),
    },
]