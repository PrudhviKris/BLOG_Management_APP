from email_utils import send_email


send_email(
    "test@example.com",
    "Blog API Test Email",
    "This is a test email from the Blog Management API."
)

print("Test completed.")