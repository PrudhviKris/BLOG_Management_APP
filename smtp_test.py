import smtplib

from settings import (
    SMTP_HOST,
    SMTP_PORT,
    SMTP_USERNAME,
    SMTP_PASSWORD
)

print("Host:", SMTP_HOST)
print("Port:", SMTP_PORT)
print("Username configured:", bool(SMTP_USERNAME))
print("Password configured:", bool(SMTP_PASSWORD))

try:
    server = smtplib.SMTP(
        SMTP_HOST,
        SMTP_PORT,
        timeout=30
    )

    
    server.ehlo()
    server.starttls()
    server.ehlo()

    server.login(
        SMTP_USERNAME.strip(),
        SMTP_PASSWORD.strip()
    )

    print("LOGIN SUCCESSFUL")

    server.quit()

except Exception as e:
    print("FAILED:", type(e).__name__)
    print("DETAIL:", e)