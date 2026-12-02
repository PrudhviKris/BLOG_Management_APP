import math
import uuid
from pathlib import Path
from datetime import datetime, timedelta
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

from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from database import engine, get_db, Base

from models import (
    User,
    Post,
    Comment,
    Like,
    SubscriptionPlan,
    BillingHistory,
    PostImage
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
    BillingHistoryResponse
)

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

from email_utils import (
    send_comment_notification,
    send_like_notification
)

from invoice import generate_invoice


 
# ENVIRONMENT / FACEBOOK OAUTH
 

load_dotenv()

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

if (
    not GOOGLE_CLIENT_ID
    or not GOOGLE_CLIENT_SECRET
    or not GOOGLE_CALLBACK_URL
):
    raise RuntimeError(
        "GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_CALLBACK_URL "
        "must be set in your .env file"
    )

if (
    not FACEBOOK_APP_ID
    or not FACEBOOK_APP_SECRET
    or not FACEBOOK_CALLBACK_URL
):
    raise RuntimeError(
        "FACEBOOK_APP_ID, FACEBOOK_APP_SECRET and FACEBOOK_CALLBACK_URL "
        "must be set in your .env file"
    )

oauth = OAuth()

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


 
# DATABASE
 

Base.metadata.create_all(bind=engine)


 
# APP
 

app = FastAPI(
    title="Blog Management API",
    description="Mini blogging system using FastAPI, SQLite and SQLAlchemy",
    version="2.0.0"
)


app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    same_site="lax",
    https_only=False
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
        "created_at": post.created_at
    }


 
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

    if not user:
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

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Google authentication failed: {str(e)}"
        )



@app.get(
    "/auth/facebook/login",
    tags=["Authentication"]
)
async def facebook_login(request: Request):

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

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Facebook authentication failed: {str(e)}"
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

    query = db.query(Post)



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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    posts = db.query(Post).filter(
        Post.author_id == current_user.id
    ).order_by(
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

    return post_to_response(post, request)




@app.post(
    "/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Posts"]
)
async def create_post(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    image: UploadFile | None = File(None),

    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    image_url = None


    if image:

        allowed_types = {
            "image/jpeg",
            "image/png",
            "image/webp"
        }

        if image.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail="Only JPEG, PNG and WebP images are allowed"
            )

        contents = await image.read()

        # Maximum 5 MB
        max_size = 5 * 1024 * 1024

        if len(contents) > max_size:
            raise HTTPException(
                status_code=400,
                detail="Image size must be less than 5 MB"
            )

        extension = Path(
            image.filename
        ).suffix.lower()

        filename = f"{uuid.uuid4()}{extension}"

        file_path = MEDIA_DIR / filename

        with open(file_path, "wb") as buffer:
            buffer.write(contents)

        image_url = f"/media/posts/{filename}"

    post = Post(
        title=title,
        content=content,
        image=image_url,
        author_id=current_user.id
    )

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

    title: str = Form(...),
    content: str = Form(...),
    image: UploadFile | None = File(None),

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

     
    # UPDATE IMAGE
     

    if image:

        allowed_types = {
            "image/jpeg",
            "image/png",
            "image/webp"
        }

        if image.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail="Only JPEG, PNG and WebP images are allowed"
            )

        contents = await image.read()

        max_size = 5 * 1024 * 1024

        if len(contents) > max_size:
            raise HTTPException(
                status_code=400,
                detail="Image size must be less than 5 MB"
            )

        extension = Path(
            image.filename
        ).suffix.lower()

        filename = f"{uuid.uuid4()}{extension}"

        file_path = MEDIA_DIR / filename

        with open(file_path, "wb") as buffer:
            buffer.write(contents)

        post.image = f"/media/posts/{filename}"

     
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

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    comment = Comment(
        post_id=post_id,
        user_id=current_user.id,
        text=comment_data.text
    )

    db.add(comment)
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

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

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

    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    existing_like = db.query(Like).filter(
        Like.post_id == post_id,
        Like.user_id == current_user.id
    ).first()

    if existing_like:
        raise HTTPException(
            status_code=400,
            detail="You already liked this post"
        )

    like = Like(
        post_id=post_id,
        user_id=current_user.id
    )

    db.add(like)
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