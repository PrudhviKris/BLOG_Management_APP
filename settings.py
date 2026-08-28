import os

from dotenv import load_dotenv


load_dotenv()


SMTP_HOST = os.getenv(
    "SMTP_HOST",
    "sandbox.smtp.mailtrap.io"
)

SMTP_PORT = int(
    os.getenv(
        "SMTP_PORT",
        "2525"
    )
)

SMTP_USERNAME = os.getenv(
    "SMTP_USERNAME",
    ""
)

SMTP_PASSWORD = os.getenv(
    "SMTP_PASSWORD",
    ""
)

SMTP_FROM_EMAIL = os.getenv(
    "SMTP_FROM_EMAIL",
    "noreply@blogapp.com"
)

SMTP_FROM_NAME = os.getenv(
    "SMTP_FROM_NAME",
    "Blog Management System"
)