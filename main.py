import math
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import os

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Form,
    Query,
    Request,
    BackgroundTasks
)

from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse

from dotenv import load_dotenv
from authlib.integrations.starlette_client import OAuth

from sqlalchemy import or_, func, text
from sqlalchemy.orm import Session

from database import engine, get_db, Base, SessionLocal

from models import (
    User,
    Post,
    Comment,
    Like,
    SubscriptionPlan,
    BillingHistory,
    PostImage,
    Notification
)

from schemas import (
    UserRegister,
    UserResponse,
    Token,
    PostResponse,
    CommentCreate,
    CommentResponse,
    LikeResponse,
    PaginatedPostsResponse,
    SubscriptionPlanResponse,
    SubscriptionResponse,
    BillingHistoryResponse,
    NotificationResponse
)

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    get_optional_user
)

from email_utils import (
    send_comment_notification,
    send_like_notification
)

from invoice import generate_invoice

from plans import (
    seed_plans,
    ensure_can_create_post,
    ensure_can_comment,
    ensure_can_like
)
from notification_utils import add_notification
from scheduler import start_scheduler, stop_scheduler
from ai_assistant import answer_question, warm_up_in_background
from ai_faq import get_faqs



# ENVIRONMENT / FACEBOOK OAUTH


load_dotenv()

import logging

logger = logging.getLogger("blog_app")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_CALLBACK_URL = os.getenv("GOOGLE_CALLBACK_URL")

FACEBOOK_APP_ID = os.getenv("FACEBOOK_APP_ID")
FACEBOOK_APP_SECRET = os.getenv("FACEBOOK_APP_SECRET")
FACEBOOK_CALLBACK_URL = os.getenv("FACEBOOK_CALLBACK_URL")

# Public HTTPS URL (for example an ngrok domain) used for OAuth redirects
# when the app is opened from localhost. Leave unset to disable the redirect.
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")

SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if not SESSION_SECRET_KEY:
    import logging
    import secrets as _secrets

    logging.getLogger(__name__).warning(
        "SESSION_SECRET_KEY is not set; using a temporary random key. "
        "Set it in your .env file."
    )
    SESSION_SECRET_KEY = _secrets.token_urlsafe(48)

# Social login is optional: a provider is enabled only when all its settings exist.
GOOGLE_ENABLED = bool(
    GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET and GOOGLE_CALLBACK_URL
)
FACEBOOK_ENABLED = bool(
    FACEBOOK_APP_ID and FACEBOOK_APP_SECRET and FACEBOOK_CALLBACK_URL
)

oauth = OAuth()

if GOOGLE_ENABLED:
    oauth.register(
        name="google",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        server_metadata_url=(
            "https://accounts.google.com/.well-known/openid-configuration"
        ),
        client_kwargs={
            "scope": "openid email profile"
        }
    )


if FACEBOOK_ENABLED:
    oauth.register(
        name="facebook",
        client_id=FACEBOOK_APP_ID,
        client_secret=FACEBOOK_APP_SECRET,
        access_token_url="https://graph.facebook.com/v26.0/oauth/access_token",
        authorize_url="https://www.facebook.com/v26.0/dialog/oauth",
        api_base_url="https://graph.facebook.com/v26.0/",
        client_kwargs={
            "scope": "public_profile"
        }
    )


def require_provider(enabled: bool, name: str) -> None:
    if not enabled:
        raise HTTPException(
            status_code=503,
            detail=f"{name} login is not configured on this server"
        )



# DATABASE


Base.metadata.create_all(bind=engine)


# Times typed in the dashboard (e.g. scheduled posts) are in this timezone.
APP_TIMEZONE = ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Kolkata"))


@asynccontextmanager
async def lifespan(app):
    db = SessionLocal()
    try:
        seed_plans(db)
    finally:
        db.close()

    start_scheduler()
    warm_up_in_background()

    yield

    stop_scheduler()



# APP


app = FastAPI(
    title="Blog Management API",
    description="Mini blogging system using FastAPI, SQLite and SQLAlchemy",
    version="2.1.0",
    lifespan=lifespan
)


app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    same_site="lax",
    https_only=os.getenv("SESSION_HTTPS_ONLY", "false").lower() == "true"
)



# MEDIA / IMAGE CONFIGURATION


MEDIA_DIR = Path("media/posts")

MEDIA_DIR.mkdir(
    parents=True,
    exist_ok=True
)

app.mount(
    "/media",
    StaticFiles(directory="media"),
    name="media"
)



# DASHBOARD UI


DASHBOARD_DIR = Path("dashboard")
DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/dashboard-static",
    StaticFiles(directory=str(DASHBOARD_DIR)),
    name="dashboard-static"
)


def post_to_response(post: Post, request: Request):
    return {
        "id": post.id,
        "title": post.title,
        "content": post.content,
        "image": (
            str(request.base_url).rstrip("/") + post.image
            if post.image
            else None
        ),
        "author_id": post.author_id,
        "status": post.status or "published",
        "scheduled_at": post.scheduled_at,
        "published_at": post.published_at,
        "created_at": post.created_at
    }


# ============================================================
# POST HELPERS: IMAGES AND PUBLISHING
# ============================================================

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp"
}

MAX_IMAGE_BYTES = 5 * 1024 * 1024


def _detect_image_type(contents: bytes) -> str | None:
    """Identify the image by its first bytes, not the browser-supplied type."""
    if contents.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if contents.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if contents[:4] == b"RIFF" and contents[8:12] == b"WEBP":
        return "image/webp"
    return None


async def save_post_image(image: UploadFile) -> str:
    """Validate and store an uploaded image; return its public URL path."""

    contents = await image.read()

    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Image size must be less than 5 MB"
        )

    detected = _detect_image_type(contents)

    if detected is None:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG and WebP images are allowed"
        )

    filename = f"{uuid.uuid4()}{ALLOWED_IMAGE_TYPES[detected]}"

    with open(MEDIA_DIR / filename, "wb") as buffer:
        buffer.write(contents)

    return f"/media/posts/{filename}"


def parse_schedule_time(value: str | None) -> datetime:
    """Parse a dashboard datetime (local APP_TIMEZONE) into naive UTC."""

    if not value:
        raise HTTPException(
            status_code=400,
            detail="scheduled_at is required when scheduling a post"
        )

    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="scheduled_at must look like 2026-12-31T18:30"
        )

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=APP_TIMEZONE)

    utc_value = parsed.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)

    if utc_value <= datetime.utcnow():
        raise HTTPException(
            status_code=400,
            detail="scheduled_at must be in the future"
        )

    return utc_value


def apply_publish_option(
    post: Post,
    publish_option: int,
    scheduled_at: str | None
) -> None:
    """1 = publish now, 2 = save as draft, 3 = schedule."""

    if publish_option == 1:
        post.status = "published"
        post.scheduled_at = None
        if post.published_at is None:
            post.published_at = datetime.utcnow()
    elif publish_option == 2:
        post.status = "draft"
        post.scheduled_at = None
        post.published_at = None
    elif publish_option == 3:
        post.scheduled_at = parse_schedule_time(scheduled_at)
        post.status = "scheduled"
        post.published_at = None
    else:
        raise HTTPException(
            status_code=400,
            detail="publish_option must be 1 (publish), 2 (draft) or 3 (schedule)"
        )


def get_published_post_or_404(db: Session, post_id: int) -> Post:
    post = db.query(Post).filter(
        Post.id == post_id,
        Post.status == "published"
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    return post



# USER DASHBOARD - ANALYTICS API


@app.get(
    "/user/dashboard",
    tags=["Dashboard"]
)
def get_user_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return dashboard statistics for the authenticated user only.
    """

    # Total posts created by the logged-in user
    total_posts = db.query(func.count(Post.id)).filter(
        Post.author_id == current_user.id
    ).scalar() or 0

    # Total comments made by the logged-in user
    total_comments = db.query(func.count(Comment.id)).filter(
        Comment.user_id == current_user.id
    ).scalar() or 0

    # Total likes received across the logged-in user's posts
    total_likes_received = db.query(func.count(Like.id)).join(
        Post,
        Like.post_id == Post.id
    ).filter(
        Post.author_id == current_user.id
    ).scalar() or 0

    # Per-post engagement analytics.
    # Outer joins keep posts that have zero likes/comments.
    post_rows = db.query(
        Post.id,
        Post.title,
        func.count(func.distinct(Like.id)).label("likes"),
        func.count(func.distinct(Comment.id)).label("comments")
    ).outerjoin(
        Like,
        Like.post_id == Post.id
    ).outerjoin(
        Comment,
        Comment.post_id == Post.id
    ).filter(
        Post.author_id == current_user.id
    ).group_by(
        Post.id,
        Post.title
    ).order_by(
        Post.created_at.desc()
    ).all()

    post_analytics = [
        {
            "post_id": row.id,
            "title": row.title,
            "likes": row.likes or 0,
            "comments": row.comments or 0
        }
        for row in post_rows
    ]

    return {
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email
        },
        "statistics": {
            "total_posts": total_posts,
            "total_comments": total_comments,
            "total_likes_received": total_likes_received,
            "total_views": 0
        },
        "post_analytics": post_analytics
    }



# USER DASHBOARD - UI


@app.get(
    "/dashboard",
    response_class=HTMLResponse,
    include_in_schema=False
)
def dashboard_page():
    dashboard_file = DASHBOARD_DIR / "index.html"

    if not dashboard_file.exists():
        return HTMLResponse(
            content="<h1>Dashboard file not found.</h1>",
            status_code=500
        )

    return HTMLResponse(
        content=dashboard_file.read_text(encoding="utf-8")
    )



# USER DASHBOARD - SINGLE POST DETAIL


@app.get(
    "/user/dashboard/posts/{post_id}",
    tags=["Dashboard"]
)
def get_dashboard_post(
    post_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Full post with who liked it and its comments (own posts only)."""

    post = db.query(Post).filter(
        Post.id == post_id,
        Post.author_id == current_user.id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    likes = db.query(User.username).join(
        Like,
        Like.user_id == User.id
    ).filter(
        Like.post_id == post.id
    ).order_by(
        Like.id.desc()
    ).all()

    comments = db.query(Comment, User.username).join(
        User,
        Comment.user_id == User.id
    ).filter(
        Comment.post_id == post.id
    ).order_by(
        Comment.created_at.asc()
    ).all()

    return {
        "post": post_to_response(post, request),
        "likes": [{"username": row.username} for row in likes],
        "comments": [
            {
                "id": comment.id,
                "username": username,
                "text": comment.text,
                "created_at": comment.created_at
            }
            for comment, username in comments
        ]
    }



# AI ASSISTANT AND FAQ PAGES


def _dashboard_page(name: str) -> HTMLResponse:
    page = DASHBOARD_DIR / name
    if not page.exists():
        return HTMLResponse(
            content="<h1>Page not found.</h1>",
            status_code=404
        )
    return HTMLResponse(content=page.read_text(encoding="utf-8"))


@app.get("/ai", response_class=HTMLResponse, include_in_schema=False)
def ai_page():
    return _dashboard_page("ai.html")


@app.get("/faqs", response_class=HTMLResponse, include_in_schema=False)
def faqs_page():
    return _dashboard_page("FAQs.html")


@app.get("/ai/faqs", tags=["AI Assistant"])
def list_faqs():
    return {"faqs": get_faqs()}


@app.post("/ai/chat", tags=["AI Assistant"])
def ai_chat(
    message: str = Form(..., min_length=1, max_length=1000),
    current_user: User = Depends(get_current_user)
):
    """Answer a question about the platform (RAG with FAQ fallback)."""

    if not message.strip():
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    return answer_question(message)



# NOTIFICATIONS


@app.get(
    "/notifications",
    response_model=list[NotificationResponse],
    tags=["Notifications"]
)
def list_notifications(
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Notification).filter(
        Notification.user_id == current_user.id
    ).order_by(
        Notification.created_at.desc(),
        Notification.id.desc()
    ).limit(limit).all()


@app.get(
    "/notifications/unread-count",
    tags=["Notifications"]
)
def unread_notification_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    count = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False  # noqa: E712
    ).scalar() or 0

    return {"unread_count": count}


@app.patch(
    "/notifications/{notification_id}/read",
    response_model=NotificationResponse,
    tags=["Notifications"]
)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    notification.is_read = True
    db.commit()
    db.refresh(notification)

    return notification



# HEALTH


@app.get("/health", tags=["System"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )
    return {"status": "ok"}



# ROOT


@app.get("/")
def root():
    return {
        "message": "Blog Management API is running",
        "docs": "/docs"
    }



# AUTH - REGISTER


@app.post(
    "/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Authentication"]
)
def register(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):

    existing_username = db.query(User).filter(
        User.username == user_data.username
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )

    existing_email = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user = User(
        username=user_data.username,
        email=user_data.email,
        password=hash_password(user_data.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user



# AUTH - LOGIN


@app.post(
    "/auth/login",
    response_model=Token,
    tags=["Authentication"]
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.username == form_data.username
    ).first()

    if not user or not user.password:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    if not verify_password(
        form_data.password,
        user.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    token = create_access_token({
        "sub": str(user.id)
    })

    return {
        "access_token": token,
        "token_type": "bearer"
    }




@app.get("/auth/google/login")
async def google_login(request: Request):

    require_provider(GOOGLE_ENABLED, "Google")

    # If accessed from localhost, redirect to ngrok first
    if PUBLIC_BASE_URL and "127.0.0.1" in str(request.base_url):
        return RedirectResponse(
            f"{PUBLIC_BASE_URL}/auth/google/login"
        )

    # Actual Google OAuth starts here
    return await oauth.google.authorize_redirect(
        request,
        GOOGLE_CALLBACK_URL
    )




@app.get(
    "/auth/google/callback",
    tags=["Authentication"]
)
async def google_callback(
    request: Request,
    db: Session = Depends(get_db)
):
    require_provider(GOOGLE_ENABLED, "Google")

    try:
        token = await oauth.google.authorize_access_token(request)

        user_info = token.get("userinfo")

        if not user_info:
            user_info = await oauth.google.parse_id_token(
                request,
                token
            )

        provider_id = user_info.get("sub")
        email = user_info.get("email")
        name = user_info.get("name")

        if not provider_id or not email:
            raise HTTPException(
                status_code=400,
                detail="Google did not return the required user information"
            )

        # Find this exact Google account first.
        user = db.query(User).filter(
            User.auth_provider == "google",
            User.auth_provider_id == provider_id
        ).first()

        if not user:
            # Do not silently take over an existing local/Facebook account
            # that happens to have the same email.
            existing_email_user = db.query(User).filter(
                User.email == email
            ).first()

            if existing_email_user:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "An account with this email already exists. "
                        "Please log in using the authentication method "
                        "already connected to that account."
                    )
                )

            base_username = (
                name.strip().replace(" ", "_").lower()
                if name
                else email.split("@")[0].lower()
            )

            username = base_username[:50]

            while db.query(User).filter(
                User.username == username
            ).first():
                suffix = uuid.uuid4().hex[:6]
                username = f"{base_username[:43]}_{suffix}"

            user = User(
                username=username,
                email=email,
                password=None,
                auth_provider="google",
                auth_provider_id=provider_id
            )

            db.add(user)
            db.commit()
            db.refresh(user)

        access_token = create_access_token(
            {"sub": str(user.id)}
        )

        return RedirectResponse(
            url=f"/dashboard?token={access_token}",
            status_code=302
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Social login failed")
        raise HTTPException(
            status_code=400,
            detail="Google authentication failed. Please try again."
        )



@app.get(
    "/auth/facebook/login",
    tags=["Authentication"]
)
async def facebook_login(request: Request):

    require_provider(FACEBOOK_ENABLED, "Facebook")

    # If opened from localhost, first move to the ngrok domain.
    if PUBLIC_BASE_URL and request.url.hostname in ("127.0.0.1", "localhost"):
        return RedirectResponse(
            url=f"{PUBLIC_BASE_URL}/auth/facebook/login",
            status_code=302
        )

    # OAuth starts on the same domain as the callback.
    return await oauth.facebook.authorize_redirect(
        request,
        FACEBOOK_CALLBACK_URL
    )



@app.get(
    "/auth/facebook/callback",
    tags=["Authentication"]
)
async def facebook_callback(
    request: Request,
    db: Session = Depends(get_db)
):
    require_provider(FACEBOOK_ENABLED, "Facebook")

    try:
        token = await oauth.facebook.authorize_access_token(request)

        facebook_response = await oauth.facebook.get(
            "me",
            token=token,
            params={
                "fields": "id,name,email"
            }
        )

        facebook_user = facebook_response.json()

        provider_id = facebook_user.get("id")
        name = facebook_user.get("name")
        email = facebook_user.get("email")

        if not provider_id:
            raise HTTPException(
                status_code=400,
                detail="Facebook did not return a user ID"
            )

        # Facebook may not return an email for some accounts.
        if not email:
            email = f"facebook_{provider_id}@facebook.local"

        # First, look for this exact Facebook account.
        user = db.query(User).filter(
            User.auth_provider == "facebook",
            User.auth_provider_id == provider_id
        ).first()

        if not user:
            # Do not silently overwrite an existing local account.
            existing_email_user = db.query(User).filter(
                User.email == email
            ).first()

            if existing_email_user:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "An account with this email already exists. "
                        "Please log in using the authentication method "
                        "already connected to that account."
                    )
                )

            base_username = (
                name.strip().replace(" ", "_").lower()
                if name
                else f"facebook_{provider_id}"
            )

            username = base_username[:50]

            while db.query(User).filter(
                User.username == username
            ).first():
                suffix = uuid.uuid4().hex[:6]
                username = f"{base_username[:43]}_{suffix}"

            user = User(
                username=username,
                email=email,
                password=None,
                auth_provider="facebook",
                auth_provider_id=provider_id
            )

            db.add(user)
            db.commit()
            db.refresh(user)

        access_token = create_access_token(
            {"sub": str(user.id)}
        )

        # The dashboard frontend can read this token from the URL,
        # store it, and then use it for authenticated API requests.
        return RedirectResponse(
            url=f"/dashboard?token={access_token}",
            status_code=302
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Social login failed")
        raise HTTPException(
            status_code=400,
            detail="Facebook authentication failed. Please try again."
        )




@app.get(
    "/subscriptions/plans",
    response_model=list[SubscriptionPlanResponse],
    tags=["Subscriptions"]
)
def get_subscription_plans(
    db: Session = Depends(get_db)
):
    return db.query(SubscriptionPlan).filter(
        SubscriptionPlan.is_active == True
    ).all()



@app.post(
    "/subscriptions/subscribe/{plan_id}",
    response_model=SubscriptionResponse,
    tags=["Subscriptions"]
)
def subscribe_to_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    plan = db.query(SubscriptionPlan).filter(
        SubscriptionPlan.id == plan_id,
        SubscriptionPlan.is_active == True
    ).first()

    if not plan:
        raise HTTPException(
            status_code=404,
            detail="Subscription plan not found"
        )

    active_subscription = db.query(BillingHistory).filter(
        BillingHistory.user_id == current_user.id,
        BillingHistory.end_date > datetime.utcnow()
    ).order_by(
        BillingHistory.end_date.desc()
    ).first()

    if active_subscription and active_subscription.plan_id == plan.id:
        raise HTTPException(
            status_code=400,
            detail="You already have an active subscription to this plan"
        )

    start_date = datetime.utcnow()
    end_date = start_date + timedelta(days=30)

    transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"

    invoice_path = generate_invoice(
        username=current_user.username,
        plan_name=plan.name,
        price=plan.price,
        start_date=start_date,
        end_date=end_date,
        transaction_id=transaction_id
    )

    billing = BillingHistory(
        user_id=current_user.id,
        plan_id=plan.id,
        price=plan.price,
        start_date=start_date,
        end_date=end_date,
        transaction_id=transaction_id,
        invoice_path=invoice_path
    )

    db.add(billing)

    add_notification(
        db,
        current_user.id,
        f"You are now subscribed to the {plan.name} plan.",
        "subscription"
    )

    db.commit()
    db.refresh(billing)

    return {
        "id": billing.id,
        "plan_name": plan.name,
        "price": billing.price,
        "start_date": billing.start_date,
        "end_date": billing.end_date,
        "transaction_id": billing.transaction_id,
        "invoice_path": billing.invoice_path,
        "status": "active"
    }


@app.get(
    "/subscriptions/me",
    response_model=SubscriptionResponse,
    tags=["Subscriptions"]
)
def get_my_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    subscription = db.query(BillingHistory).filter(
        BillingHistory.user_id == current_user.id,
        BillingHistory.end_date > datetime.utcnow()
    ).order_by(
        BillingHistory.end_date.desc()
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=404,
            detail="No active subscription found"
        )

    return {
        "id": subscription.id,
        "plan_name": subscription.plan.name,
        "price": subscription.price,
        "start_date": subscription.start_date,
        "end_date": subscription.end_date,
        "transaction_id": subscription.transaction_id,
        "invoice_path": subscription.invoice_path,
        "status": "active"
    }



@app.get(
    "/billing/history",
    response_model=list[BillingHistoryResponse],
    tags=["Billing"]
)
def get_billing_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    history = db.query(BillingHistory).filter(
        BillingHistory.user_id == current_user.id
    ).order_by(
        BillingHistory.created_at.desc()
    ).all()

    return [
        {
            "id": billing.id,
            "plan_name": billing.plan.name,
            "price": billing.price,
            "start_date": billing.start_date,
            "end_date": billing.end_date,
            "transaction_id": billing.transaction_id,
            "invoice_path": billing.invoice_path
        }
        for billing in history
    ]




@app.get(
    "/posts",
    response_model=PaginatedPostsResponse,
    tags=["Posts"]
)
def get_posts(
    request: Request,
    page: int = Query(
        1,
        ge=1,
        description="Page number"
    ),

    limit: int = Query(
        10,
        ge=1,
        le=100,
        description="Number of posts per page"
    ),

    search: str | None = Query(
        None,
        description="Search posts by title or content"
    ),

    db: Session = Depends(get_db)
):

    query = db.query(Post).filter(
        Post.status == "published"
    )

    if search:
        search_pattern = f"%{search}%"

        query = query.filter(
            or_(
                Post.title.ilike(search_pattern),
                Post.content.ilike(search_pattern)
            )
        )



    total = query.count()

    total_pages = (
        math.ceil(total / limit)
        if total > 0
        else 0
    )


    offset = (page - 1) * limit

    posts = query.order_by(
        Post.created_at.desc()
    ).offset(
        offset
    ).limit(
        limit
    ).all()

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "search": search,
        "posts": [
            post_to_response(post, request)
            for post in posts
        ]
    }




@app.get(
    "/posts/mine",
    response_model=list[PostResponse],
    tags=["Posts"]
)
def get_my_posts(
    request: Request,
    status_filter: str | None = Query(
        None,
        alias="status",
        pattern="^(draft|scheduled|published)$",
        description="Only return posts with this status"
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    query = db.query(Post).filter(
        Post.author_id == current_user.id
    )

    if status_filter:
        query = query.filter(Post.status == status_filter)

    posts = query.order_by(
        Post.created_at.desc()
    ).all()

    return [
        post_to_response(post, request)
        for post in posts
    ]




@app.get(
    "/posts/{post_id}",
    response_model=PostResponse,
    tags=["Posts"]
)
def get_post(
    request: Request,
    post_id: int,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db)
):

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    is_author = (
        current_user is not None
        and post is not None
        and post.author_id == current_user.id
    )

    if not post or (post.status != "published" and not is_author):
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    return post_to_response(post, request)




@app.post(
    "/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Posts"]
)
async def create_post(
    request: Request,
    title: str = Form(..., min_length=3, max_length=200),
    content: str = Form(..., min_length=1),
    image: UploadFile | None = File(None),
    publish_option: int = Form(1),
    scheduled_at: str | None = Form(None),

    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    ensure_can_create_post(db, current_user)

    post = Post(
        title=title,
        content=content,
        author_id=current_user.id
    )

    # Validate the publishing choice before storing any file.
    apply_publish_option(post, publish_option, scheduled_at)

    if image and image.filename:
        post.image = await save_post_image(image)

    db.add(post)
    db.commit()
    db.refresh(post)

    return post_to_response(post, request)


@app.put(
    "/posts/{post_id}",
    response_model=PostResponse,
    tags=["Posts"]
)
async def update_post(
    request: Request,
    post_id: int,

    title: str = Form(..., min_length=3, max_length=200),
    content: str = Form(..., min_length=1),
    image: UploadFile | None = File(None),
    publish_option: int | None = Form(None),
    scheduled_at: str | None = Form(None),

    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )


    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own posts"
        )


    # UPDATE TEXT


    post.title = title
    post.content = content


    # PUBLISHING STATUS (optional)

    if publish_option is not None:
        apply_publish_option(post, publish_option, scheduled_at)


    # UPDATE IMAGE


    if image and image.filename:
        post.image = await save_post_image(image)


    # SAVE


    db.commit()
    db.refresh(post)

    return post_to_response(post, request)



@app.delete(
    "/posts/{post_id}",
    tags=["Posts"]
)
def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only delete your own posts"
        )

    db.delete(post)
    db.commit()

    return {
        "message": "Post deleted successfully"
    }




@app.post(
    "/posts/{post_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Comments"]
)
def create_comment(
    post_id: int,
    comment_data: CommentCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    post = get_published_post_or_404(db, post_id)

    ensure_can_comment(db, current_user)

    comment = Comment(
        post_id=post_id,
        user_id=current_user.id,
        text=comment_data.text
    )

    db.add(comment)

    if post.author_id != current_user.id:
        add_notification(
            db,
            post.author_id,
            f'{current_user.username} commented on your post "{post.title}".',
            "comment"
        )

    db.commit()
    db.refresh(comment)

    # Email notification
    # Send asynchronously so email delivery does not block the API response.
    # Do not notify the author when they comment on their own post.
    if post.author_id != current_user.id:
        background_tasks.add_task(
            send_comment_notification,
            post.author.email,
            current_user.username,
            post.title,
            comment.created_at
        )

    return comment




@app.get(
    "/posts/{post_id}/comments",
    response_model=list[CommentResponse],
    tags=["Comments"]
)
def get_comments(
    post_id: int,
    db: Session = Depends(get_db)
):

    get_published_post_or_404(db, post_id)

    return db.query(Comment).filter(
        Comment.post_id == post_id
    ).order_by(
        Comment.created_at.asc()
    ).all()


@app.post(
    "/posts/{post_id}/like",
    response_model=LikeResponse,
    tags=["Likes"]
)
def like_post(
    post_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    post = get_published_post_or_404(db, post_id)

    existing_like = db.query(Like).filter(
        Like.post_id == post_id,
        Like.user_id == current_user.id
    ).first()

    if existing_like:
        raise HTTPException(
            status_code=400,
            detail="You already liked this post"
        )

    ensure_can_like(db, current_user)

    like = Like(
        post_id=post_id,
        user_id=current_user.id
    )

    db.add(like)

    if post.author_id != current_user.id:
        add_notification(
            db,
            post.author_id,
            f'{current_user.username} liked your post "{post.title}".',
            "like"
        )

    db.commit()

    # Email notification
    # Send asynchronously so email delivery does not block the API response.
    # Do not notify the author when they like their own post.
    if post.author_id != current_user.id:
        background_tasks.add_task(
            send_like_notification,
            post.author.email,
            current_user.username,
            post.title,
            datetime.utcnow()
        )

    return {
        "message": "Post liked successfully"
    }



@app.delete(
    "/posts/{post_id}/like",
    response_model=LikeResponse,
    tags=["Likes"]
)
def unlike_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    like = db.query(Like).filter(
        Like.post_id == post_id,
        Like.user_id == current_user.id
    ).first()

    if not like:
        raise HTTPException(
            status_code=404,
            detail="You have not liked this post"
        )

    db.delete(like)
    db.commit()

    return {
        "message": "Post unliked successfully"
    }