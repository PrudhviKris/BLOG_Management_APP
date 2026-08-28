import smtplib
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from datetime import datetime

from settings import (
    SMTP_HOST,
    SMTP_PORT,
    SMTP_USERNAME,
    SMTP_PASSWORD,
    SMTP_FROM_EMAIL,
    SMTP_FROM_NAME
)


# ============================================================
# EMAIL SENDING FUNCTION
# ============================================================

def send_email(
    recipient_email: str,
    subject: str,
    body: str
):
    message = EmailMessage()

    message["From"] = (
        f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
    )

    message["To"] = recipient_email
    message["Subject"] = subject

    # Standard email headers
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid()

    # Plain-text email body
    message.set_content(body)

    try:
        with smtplib.SMTP(
            SMTP_HOST,
            SMTP_PORT,
            timeout=30
        ) as server:

            server.ehlo()

            # Secure SMTP connection
            server.starttls()

            server.ehlo()

            # Authenticate with Mailtrap
            server.login(
                SMTP_USERNAME.strip(),
                SMTP_PASSWORD.strip()
            )

            # Send email
            server.send_message(message)

            print(
                f"Email sent successfully to {recipient_email}"
            )

    except smtplib.SMTPAuthenticationError as e:
        print(f"SMTP authentication failed: {e}")

    except smtplib.SMTPServerDisconnected as e:
        print(f"SMTP server disconnected: {e}")

    except smtplib.SMTPException as e:
        print(f"SMTP error: {e}")

    except Exception as e:
        print(
            f"Email sending failed: "
            f"{type(e).__name__}: {e}"
        )


# ============================================================
# COMMENT NOTIFICATION
# ============================================================

def send_comment_notification(
    post_author_email: str,
    commenter_username: str,
    post_title: str,
    timestamp: datetime | None = None
):

    if timestamp is None:
        timestamp = datetime.now()

    subject = "New Comment on Your Blog Post"

    body = f"""
Hello,

You have received a new comment on your blog post.

----------------------------------------
POST DETAILS
----------------------------------------

Post Title:
{post_title}

Commented By:
{commenter_username}

Comment Time:
{timestamp.strftime("%d-%m-%Y %I:%M %p")}

----------------------------------------

Someone has interacted with your content.

Please log in to your Blog Management System
to view the comment.

Regards,
Blog Management System
"""

    send_email(
        recipient_email=post_author_email,
        subject=subject,
        body=body
    )


# ============================================================
# LIKE NOTIFICATION
# ============================================================

def send_like_notification(
    post_author_email: str,
    liker_username: str,
    post_title: str,
    timestamp: datetime | None = None
):

    if timestamp is None:
        timestamp = datetime.now()

    subject = "Someone Liked Your Blog Post"

    body = f"""
Hello,

Someone liked your blog post.

----------------------------------------
POST DETAILS
----------------------------------------

Post Title:
{post_title}

Liked By:
{liker_username}

Like Time:
{timestamp.strftime("%d-%m-%Y %I:%M %p")}

----------------------------------------

Your content is getting attention!

Please log in to your Blog Management System
to see the activity.

Regards,
Blog Management System
"""

    send_email(
        recipient_email=post_author_email,
        subject=subject,
        body=body
    )