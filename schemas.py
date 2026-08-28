from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime


# ============================================================
# USER
# ============================================================

class UserRegister(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr

    password: str = Field(
        min_length=6,
        max_length=100
    )


class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr

    class Config:
        from_attributes = True


# ============================================================
# AUTH TOKEN
# ============================================================

class Token(BaseModel):
    access_token: str
    token_type: str


# ============================================================
# POST
# ============================================================

class PostCreate(BaseModel):
    title: str = Field(
        min_length=3,
        max_length=200
    )

    content: str = Field(
        min_length=1
    )

    # 1 = Publish Now
    # 2 = Save as Draft
    # 3 = Schedule Post
    publish_option: int = Field(
        default=1,
        ge=1,
        le=3
    )

    scheduled_at: datetime | None = None

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_datetime(
        cls,
        value
    ):
        if value is not None and value <= datetime.now():
            raise ValueError(
                "scheduled_at must be a future datetime"
            )

        return value


class PostUpdate(BaseModel):
    title: str = Field(
        min_length=3,
        max_length=200
    )

    content: str = Field(
        min_length=1
    )

    # 1 = Publish Now
    # 2 = Save as Draft
    # 3 = Schedule Post
    publish_option: int = Field(
        default=1,
        ge=1,
        le=3
    )

    scheduled_at: datetime | None = None

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_datetime(
        cls,
        value
    ):
        if value is not None and value <= datetime.now():
            raise ValueError(
                "scheduled_at must be a future datetime"
            )

        return value


class PostResponse(BaseModel):
    id: int
    title: str
    content: str
    image: str | None = None
    author_id: int

    # draft / scheduled / published
    status: str

    scheduled_at: datetime | None = None
    published_at: datetime | None = None

    created_at: datetime

    class Config:
        from_attributes = True


class PaginatedPostsResponse(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int
    search: str | None = None
    posts: list[PostResponse]


# ============================================================
# COMMENT
# ============================================================

class CommentCreate(BaseModel):
    text: str = Field(
        min_length=1,
        max_length=1000
    )


class CommentResponse(BaseModel):
    id: int
    post_id: int
    user_id: int
    text: str
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# LIKE
# ============================================================

class LikeResponse(BaseModel):
    message: str


# ============================================================
# SUBSCRIPTION PLAN
# ============================================================

class SubscriptionPlanResponse(BaseModel):
    id: int
    name: str
    price: float

    max_posts: int | None
    max_images_per_post: int | None
    max_likes: int | None
    max_comments: int | None

    is_active: bool

    class Config:
        from_attributes = True


# ============================================================
# SUBSCRIPTION
# ============================================================

class SubscriptionResponse(BaseModel):
    id: int
    plan_name: str
    price: float
    start_date: datetime
    end_date: datetime
    transaction_id: str
    invoice_path: str | None = None
    status: str


# ============================================================
# BILLING HISTORY
# ============================================================

class BillingHistoryResponse(BaseModel):
    id: int
    plan_name: str
    price: float
    start_date: datetime
    end_date: datetime
    transaction_id: str
    invoice_path: str | None = None

    class Config:
        from_attributes = True


# ============================================================
# NOTIFICATION
# ============================================================

class NotificationResponse(BaseModel):
    id: int
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True