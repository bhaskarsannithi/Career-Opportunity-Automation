import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

def send_email(subject, html_content, to_email, from_email, app_password):
    """Sends an HTML email using Gmail SMTP.
    
    Args:
        subject: Email subject.
        html_content: HTML email body.
        to_email: Recipient's email address.
        from_email: Sender's Gmail address.
        app_password: Gmail App Password.
        
    Returns:
        bool: True if sent successfully, False otherwise.
    """
    if not from_email or not app_password:
        print("Error: SMTP sender credentials missing (GMAIL_EMAIL or GMAIL_APP_PASSWORD not set).")
        return False
        
    try:
        # Create message container
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = from_email
        msg["To"] = to_email

        # Record the MIME types of text/html
        part = MIMEText(html_content, "html", "utf-8")
        msg.attach(part)

        print(f"Connecting to Gmail SMTP server to send email to {to_email}...")
        # Create SMTP session
        server = smtplib.SMTP("smtp.gmail.com", 587, timeout=15)
        server.starttls() # Enable security/encryption
        
        # Login
        server.login(from_email, app_password)
        
        # Send email
        server.sendmail(from_email, to_email, msg.as_string())
        server.quit()
        
        print("Email sent successfully!")
        return True
        
    except Exception as e:
        print(f"SMTP Error: Failed to send email. Details: {e}")
        return False
