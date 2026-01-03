"""
LinkedIn Tool - Playwright-based automation for LinkedIn
"""

from typing import Optional, List, Dict, Any
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
from playwright.sync_api import sync_playwright, Page, Browser
from loguru import logger
import os
import time


class LinkedInManager:
    """Manages LinkedIn automation using Playwright"""

    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.is_logged_in = False

    def start_browser(self, headless: bool = True):
        """Start the browser"""
        playwright = sync_playwright().start()
        self.browser = playwright.chromium.launch(headless=headless)
        context = self.browser.new_context()
        self.page = context.new_page()
        logger.info("Browser started")

    def login(self, email: str, password: str) -> bool:
        """Login to LinkedIn"""
        try:
            if not self.page:
                self.start_browser()

            self.page.goto("https://www.linkedin.com/login")
            time.sleep(2)

            # Fill login form
            self.page.fill('input[name="session_key"]', email)
            self.page.fill('input[name="session_password"]', password)
            self.page.click('button[type="submit"]')

            time.sleep(3)

            # Check if login was successful
            if "feed" in self.page.url or "mynetwork" in self.page.url:
                self.is_logged_in = True
                logger.info("✅ LinkedIn login successful")
                return True
            else:
                logger.error("❌ LinkedIn login failed")
                return False

        except Exception as e:
            logger.error(f"Login error: {e}")
            return False

    def get_notifications(self) -> List[Dict[str, str]]:
        """Get LinkedIn notifications"""
        try:
            if not self.is_logged_in:
                logger.warning("Not logged in to LinkedIn")
                return []

            self.page.goto("https://www.linkedin.com/notifications/")
            time.sleep(2)

            notifications = []
            notif_cards = self.page.query_selector_all('.notification-card')

            for card in notif_cards[:10]:  # Limit to 10
                try:
                    text = card.inner_text()
                    notifications.append({
                        'text': text[:200],
                        'timestamp': 'recent'
                    })
                except:
                    continue

            logger.info(f"Found {len(notifications)} notifications")
            return notifications

        except Exception as e:
            logger.error(f"Error getting notifications: {e}")
            return []

    def get_messages(self) -> List[Dict[str, str]]:
        """Get LinkedIn messages"""
        try:
            if not self.is_logged_in:
                logger.warning("Not logged in to LinkedIn")
                return []

            self.page.goto("https://www.linkedin.com/messaging/")
            time.sleep(3)

            messages = []
            # This is a simplified version - actual selectors may vary
            msg_items = self.page.query_selector_all('.msg-conversation-listitem')

            for item in msg_items[:10]:
                try:
                    name = item.query_selector('.msg-conversation-listitem__participant-names')
                    preview = item.query_selector('.msg-conversation-listitem__message-snippet')

                    if name and preview:
                        messages.append({
                            'from': name.inner_text(),
                            'preview': preview.inner_text()[:100]
                        })
                except:
                    continue

            logger.info(f"Found {len(messages)} messages")
            return messages

        except Exception as e:
            logger.error(f"Error getting messages: {e}")
            return []

    def send_message(self, recipient_url: str, message: str) -> bool:
        """Send a LinkedIn message (simplified)"""
        try:
            if not self.is_logged_in:
                logger.warning("Not logged in to LinkedIn")
                return False

            # This is a placeholder - actual implementation would be more complex
            logger.info(f"Would send message to {recipient_url}: {message[:50]}...")
            return True

        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False

    def close(self):
        """Close the browser"""
        if self.browser:
            self.browser.close()
            logger.info("Browser closed")


# Singleton instance
_linkedin_manager: Optional[LinkedInManager] = None


def get_linkedin_manager() -> LinkedInManager:
    """Get the global LinkedIn manager instance"""
    global _linkedin_manager
    if _linkedin_manager is None:
        _linkedin_manager = LinkedInManager()
    return _linkedin_manager


# ============================================================================
# LangChain Tools
# ============================================================================

class LinkedInLoginInput(BaseModel):
    """Input for LinkedIn login"""
    email: str = Field(description="LinkedIn email")
    password: str = Field(description="LinkedIn password")


class LinkedInLoginTool(BaseTool):
    name: str = "linkedin_login"
    description: str = """Login to LinkedIn.
    Must be called before using other LinkedIn tools."""
    args_schema: type[BaseModel] = LinkedInLoginInput

    def _run(self, email: str, password: str) -> str:
        """Login to LinkedIn"""
        linkedin = get_linkedin_manager()
        success = linkedin.login(email, password)

        if success:
            return "✅ Successfully logged in to LinkedIn"
        else:
            return "❌ Failed to login to LinkedIn"


class LinkedInNotificationsTool(BaseTool):
    name: str = "get_linkedin_notifications"
    description: str = """Get LinkedIn notifications.
    Returns recent notifications and activity."""
    args_schema: type[BaseModel] = BaseModel

    def _run(self) -> str:
        """Get notifications"""
        linkedin = get_linkedin_manager()

        if not linkedin.is_logged_in:
            return "Error: Not logged in. Use linkedin_login first."

        notifications = linkedin.get_notifications()

        if not notifications:
            return "No new notifications."

        result = f"Found {len(notifications)} notifications:\n\n"
        for i, notif in enumerate(notifications, 1):
            result += f"{i}. {notif['text']}\n\n"

        return result


class LinkedInMessagesTool(BaseTool):
    name: str = "get_linkedin_messages"
    description: str = """Get LinkedIn messages.
    Returns recent unread or important messages."""
    args_schema: type[BaseModel] = BaseModel

    def _run(self) -> str:
        """Get messages"""
        linkedin = get_linkedin_manager()

        if not linkedin.is_logged_in:
            return "Error: Not logged in. Use linkedin_login first."

        messages = linkedin.get_messages()

        if not messages:
            return "No new messages."

        result = f"Found {len(messages)} messages:\n\n"
        for i, msg in enumerate(messages, 1):
            result += f"{i}. From: {msg['from']}\n"
            result += f"   Preview: {msg['preview']}\n\n"

        return result


# Create tool instances
linkedin_login_tool = LinkedInLoginTool()
linkedin_notifications_tool = LinkedInNotificationsTool()
linkedin_messages_tool = LinkedInMessagesTool()


if __name__ == "__main__":
    # Test LinkedIn connection (requires credentials)
    from dotenv import load_dotenv
    load_dotenv()

    email = os.getenv("LINKEDIN_EMAIL")
    password = os.getenv("LINKEDIN_PASSWORD")

    if email and password:
        linkedin = get_linkedin_manager()
        linkedin.start_browser(headless=False)  # Visible browser for testing
        linkedin.login(email, password)

        print("\n=== Testing LinkedIn ===")
        notifications = linkedin.get_notifications()
        print(f"Notifications: {len(notifications)}")

        messages = linkedin.get_messages()
        print(f"Messages: {len(messages)}")

        linkedin.close()
    else:
        print("Set LINKEDIN_EMAIL and LINKEDIN_PASSWORD in .env to test")
