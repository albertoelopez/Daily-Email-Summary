"""
Gmail Tool - LangChain tool for Gmail API operations
"""

from typing import Optional, List, Dict, Any
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from loguru import logger
import os.path
import base64
from email.mime.text import MIMEText
from datetime import datetime, timedelta


SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
          'https://www.googleapis.com/auth/gmail.send',
          'https://www.googleapis.com/auth/gmail.modify']


class GmailManager:
    """Handles Gmail API authentication and operations"""

    def __init__(
        self,
        credentials_path: str = "config/credentials.json",
        token_path: str = "config/token.json"
    ):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None

    def authenticate(self):
        """Authenticate with Gmail API"""
        creds = None

        if os.path.exists(self.token_path):
            creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"Credentials file not found at {self.credentials_path}\n"
                        "Download from: https://console.cloud.google.com/apis/credentials"
                    )

                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)

            with open(self.token_path, 'w') as token:
                token.write(creds.to_json())

        self.service = build('gmail', 'v1', credentials=creds)
        logger.info("✅ Gmail API authenticated successfully")

    def get_unread_emails(self, max_results: int = 10) -> List[Dict[str, Any]]:
        """Fetch unread emails"""
        try:
            if not self.service:
                self.authenticate()

            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])

            emails = []
            for msg in messages:
                email_data = self.get_email_detail(msg['id'])
                emails.append(email_data)

            return emails

        except HttpError as error:
            logger.error(f"Gmail API error: {error}")
            return []

    def get_emails_today(self, max_results: int = 50) -> List[Dict[str, Any]]:
        """Fetch emails from today"""
        try:
            if not self.service:
                self.authenticate()

            today = datetime.now().strftime('%Y/%m/%d')
            query = f'after:{today}'

            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])

            emails = []
            for msg in messages:
                email_data = self.get_email_detail(msg['id'])
                emails.append(email_data)

            return emails

        except HttpError as error:
            logger.error(f"Gmail API error: {error}")
            return []

    def get_email_detail(self, msg_id: str) -> Dict[str, Any]:
        """Get detailed information about an email"""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=msg_id,
                format='full'
            ).execute()

            headers = message['payload']['headers']

            def get_header(name):
                for header in headers:
                    if header['name'].lower() == name.lower():
                        return header['value']
                return ''

            # Extract body
            body = ''
            if 'parts' in message['payload']:
                for part in message['payload']['parts']:
                    if part['mimeType'] == 'text/plain':
                        body = base64.urlsafe_b64decode(
                            part['body']['data']
                        ).decode('utf-8')
                        break
            elif 'body' in message['payload'] and 'data' in message['payload']['body']:
                body = base64.urlsafe_b64decode(
                    message['payload']['body']['data']
                ).decode('utf-8')

            return {
                'id': msg_id,
                'subject': get_header('Subject'),
                'from': get_header('From'),
                'to': get_header('To'),
                'date': get_header('Date'),
                'body': body[:1000],  # Limit body length
                'snippet': message.get('snippet', ''),
                'labels': message.get('labelIds', [])
            }

        except HttpError as error:
            logger.error(f"Error getting email detail: {error}")
            return {}

    def send_email(self, to: str, subject: str, body: str) -> bool:
        """Send an email"""
        try:
            if not self.service:
                self.authenticate()

            message = MIMEText(body)
            message['to'] = to
            message['subject'] = subject

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            send_message = {'raw': raw}

            self.service.users().messages().send(
                userId='me',
                body=send_message
            ).execute()

            logger.info(f"✅ Email sent to {to}")
            return True

        except HttpError as error:
            logger.error(f"Failed to send email: {error}")
            return False

    def mark_as_read(self, msg_id: str) -> bool:
        """Mark an email as read"""
        try:
            self.service.users().messages().modify(
                userId='me',
                id=msg_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            return True
        except HttpError as error:
            logger.error(f"Failed to mark as read: {error}")
            return False


# Singleton instance
_gmail_manager: Optional[GmailManager] = None


def get_gmail_manager() -> GmailManager:
    """Get the global Gmail manager instance"""
    global _gmail_manager
    if _gmail_manager is None:
        _gmail_manager = GmailManager()
    return _gmail_manager


# ============================================================================
# LangChain Tools
# ============================================================================

class FetchEmailsInput(BaseModel):
    """Input for fetching emails"""
    max_results: int = Field(default=10, description="Maximum number of emails to fetch")
    unread_only: bool = Field(default=True, description="Fetch only unread emails")


class FetchEmailsTool(BaseTool):
    name: str = "fetch_emails"
    description: str = """Fetch emails from Gmail inbox.
    Use this to check for new emails. Returns email subject, sender, date, and preview."""
    args_schema: type[BaseModel] = FetchEmailsInput

    def _run(self, max_results: int = 10, unread_only: bool = True) -> str:
        """Fetch emails"""
        gmail = get_gmail_manager()

        if unread_only:
            emails = gmail.get_unread_emails(max_results)
        else:
            emails = gmail.get_emails_today(max_results)

        if not emails:
            return "No emails found."

        result = f"Found {len(emails)} emails:\n\n"
        for i, email in enumerate(emails, 1):
            result += f"{i}. From: {email.get('from', 'Unknown')}\n"
            result += f"   Subject: {email.get('subject', 'No subject')}\n"
            result += f"   Date: {email.get('date', 'Unknown')}\n"
            result += f"   Preview: {email.get('snippet', '')[:100]}...\n\n"

        return result


class SendEmailInput(BaseModel):
    """Input for sending email"""
    to: str = Field(description="Recipient email address")
    subject: str = Field(description="Email subject")
    body: str = Field(description="Email body content")


class SendEmailTool(BaseTool):
    name: str = "send_email"
    description: str = """Send an email via Gmail.
    Use this to send responses or new emails."""
    args_schema: type[BaseModel] = SendEmailInput

    def _run(self, to: str, subject: str, body: str) -> str:
        """Send email"""
        gmail = get_gmail_manager()

        success = gmail.send_email(to, subject, body)

        if success:
            return f"✅ Email sent successfully to {to}"
        else:
            return f"❌ Failed to send email to {to}"


class GetEmailDetailInput(BaseModel):
    """Input for getting email detail"""
    email_index: int = Field(description="Email index from the list (1-based)")


# Create tool instances
fetch_emails_tool = FetchEmailsTool()
send_email_tool = SendEmailTool()


if __name__ == "__main__":
    # Test Gmail connection
    from dotenv import load_dotenv
    load_dotenv()

    gmail = get_gmail_manager()
    gmail.authenticate()

    print("\n=== Testing Gmail API ===")
    emails = gmail.get_unread_emails(5)
    print(f"Unread emails: {len(emails)}")

    for email in emails:
        print(f"\nFrom: {email['from']}")
        print(f"Subject: {email['subject']}")
