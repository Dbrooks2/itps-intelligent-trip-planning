"""
Simple email checker - Check for your test email
"""
import imaplib
import ssl
import email
from datetime import datetime

def check_for_test_email():
    """Check for the test email you sent."""
    
    print("="*60)
    print("📧 CHECKING FOR YOUR TEST EMAIL")
    print("="*60)
    
    # Email settings from your config
    imap_server = 'imap.gmail.com'
    username = 'testsetcape@gmail.com'
    password = 'ntec mqgm ymra gslg'  # Your app password
    
    try:
        print(f"🔍 Connecting to {username}...")
        
        # Connect to Gmail
        context = ssl.create_default_context()
        with imaplib.IMAP4_SSL(imap_server, 993, ssl_context=context) as imap:
            imap.login(username, password)
            imap.select('INBOX')
            
            # Search for recent emails
            print("📬 Searching for recent emails...")
            status, messages = imap.search(None, 'ALL')
            
            if status == 'OK' and messages[0]:
                message_ids = messages[0].split()
                recent_count = min(5, len(message_ids))  # Check last 5 emails
                
                print(f"📨 Found {len(message_ids)} total emails, checking last {recent_count}...")
                
                for i, msg_id in enumerate(message_ids[-recent_count:], 1):
                    status, msg_data = imap.fetch(msg_id, '(RFC822)')
                    
                    if status == 'OK':
                        email_msg = email.message_from_bytes(msg_data[0][1])
                        
                        sender = email_msg.get('From', 'Unknown')
                        subject = email_msg.get('Subject', 'No Subject')
                        date = email_msg.get('Date', 'Unknown Date')
                        
                        print(f"\n📧 Email {i}:")
                        print(f"   From: {sender}")
                        print(f"   Subject: {subject}")
                        print(f"   Date: {date}")
                        
                        # Check if this might be the test email
                        if 'charter' in subject.lower() or 'test' in subject.lower():
                            print(f"   🎯 THIS LOOKS LIKE YOUR TEST EMAIL!")
                            
                            # Get email body
                            body = ""
                            if email_msg.is_multipart():
                                for part in email_msg.walk():
                                    if part.get_content_type() == "text/plain":
                                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                                        break
                            else:
                                body = email_msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                            
                            print(f"   Body preview: {body[:100]}...")
                
                print(f"\n✅ EMAIL CHECK COMPLETE!")
                print(f"📧 Your ITPS system would process these emails automatically")
                print(f"🌐 Visit http://localhost:8000 to see your running system")
                
            else:
                print("📭 No emails found in inbox")
                
    except Exception as e:
        print(f"❌ Error checking email: {e}")
        print("Make sure your Gmail app password is correct")

if __name__ == "__main__":
    check_for_test_email()
