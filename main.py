"""
Main Orchestrator - Runs all agents in background
100% Free, Local, Autonomous AI Assistant
"""

import asyncio
import schedule
import time
from datetime import datetime
from loguru import logger
from dotenv import load_dotenv
import os
import sys
import argparse

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from agents.email_agent import EmailAgent
from agents.linkedin_agent import LinkedInAgent
from skills.ollama_manager import get_ollama_manager
from ui.model_selector import get_selected_model


# Configure logging
logger.add(
    "logs/agent.log",
    rotation="10 MB",
    retention="30 days",
    level="INFO"
)


class AgentOrchestrator:
    """Orchestrates all autonomous agents"""

    def __init__(self):
        self.email_agent = None
        self.linkedin_agent = None

        # LinkedIn credentials from env
        self.linkedin_email = os.getenv("LINKEDIN_EMAIL")
        self.linkedin_password = os.getenv("LINKEDIN_PASSWORD")

    def initialize(self, selected_model: str = None):
        """Initialize all agents

        Args:
            selected_model: Pre-selected model name (from selector)
        """
        logger.info("=" * 60)
        logger.info("Starting AI Assistant System")
        logger.info("=" * 60)

        # Check Ollama connection
        try:
            ollama = get_ollama_manager(model=selected_model)
            logger.info(f"✅ Ollama connected: {ollama.model}")
        except Exception as e:
            logger.error(f"❌ Ollama not available: {e}")
            logger.error("Start Ollama with: ollama serve")
            sys.exit(1)

        # Initialize agents
        try:
            self.email_agent = EmailAgent()
            logger.info("✅ EmailAgent initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize EmailAgent: {e}")

        try:
            self.linkedin_agent = LinkedInAgent()
            logger.info("✅ LinkedInAgent initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize LinkedInAgent: {e}")

    def run_email_check(self):
        """Scheduled email check task"""
        logger.info("\n" + "=" * 60)
        logger.info(f"[{datetime.now()}] Running Email Check")
        logger.info("=" * 60)

        try:
            result = self.email_agent.process_emails()

            # Save to file
            with open("data/email_summary.txt", "w") as f:
                f.write(f"Generated: {datetime.now()}\n\n")
                f.write(result)

            logger.info("✅ Email check completed")
            logger.info(f"Summary saved to data/email_summary.txt")

        except Exception as e:
            logger.error(f"❌ Email check failed: {e}")

    def run_linkedin_check(self):
        """Scheduled LinkedIn check task"""
        logger.info("\n" + "=" * 60)
        logger.info(f"[{datetime.now()}] Running LinkedIn Check")
        logger.info("=" * 60)

        if not self.linkedin_email or not self.linkedin_password:
            logger.warning("LinkedIn credentials not configured, skipping")
            return

        try:
            result = self.linkedin_agent.check_activity(
                self.linkedin_email,
                self.linkedin_password
            )

            # Save to file
            with open("data/linkedin_summary.txt", "w") as f:
                f.write(f"Generated: {datetime.now()}\n\n")
                f.write(result)

            logger.info("✅ LinkedIn check completed")
            logger.info(f"Summary saved to data/linkedin_summary.txt")

        except Exception as e:
            logger.error(f"❌ LinkedIn check failed: {e}")

    def run_daily_summary(self):
        """Generate daily summary"""
        logger.info("\n" + "=" * 60)
        logger.info(f"[{datetime.now()}] Generating Daily Summary")
        logger.info("=" * 60)

        try:
            email_summary = self.email_agent.generate_daily_summary()

            # Combine summaries
            with open("data/daily_summary.txt", "w") as f:
                f.write(f"Daily Summary - {datetime.now().strftime('%Y-%m-%d')}\n")
                f.write("=" * 60 + "\n\n")
                f.write("EMAIL SUMMARY\n")
                f.write("-" * 60 + "\n")
                f.write(email_summary + "\n\n")

                # Add LinkedIn summary if available
                if os.path.exists("data/linkedin_summary.txt"):
                    f.write("LINKEDIN SUMMARY\n")
                    f.write("-" * 60 + "\n")
                    with open("data/linkedin_summary.txt", "r") as linkedin_file:
                        f.write(linkedin_file.read())

            logger.info("✅ Daily summary generated")
            logger.info(f"Summary saved to data/daily_summary.txt")

        except Exception as e:
            logger.error(f"❌ Daily summary failed: {e}")

    def schedule_tasks(self):
        """Schedule all tasks"""
        # Email checks every 5 minutes
        schedule.every(5).minutes.do(self.run_email_check)

        # LinkedIn checks every 10 minutes
        schedule.every(10).minutes.do(self.run_linkedin_check)

        # Daily summary at 6 PM
        schedule.every().day.at("18:00").do(self.run_daily_summary)

        logger.info("\n📅 Scheduled Tasks:")
        logger.info("   - Email check: Every 5 minutes")
        logger.info("   - LinkedIn check: Every 10 minutes")
        logger.info("   - Daily summary: 6:00 PM")
        logger.info("")

    def run(self, selected_model: str = None):
        """Main run loop

        Args:
            selected_model: Pre-selected model name
        """
        self.initialize(selected_model=selected_model)
        self.schedule_tasks()

        # Run initial checks
        logger.info("\n🚀 Running initial checks...\n")
        self.run_email_check()

        if self.linkedin_email and self.linkedin_password:
            self.run_linkedin_check()

        # Main loop
        logger.info("\n✅ System running. Press Ctrl+C to stop.\n")

        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("\n\n👋 Shutting down AI Assistant System...")
            logger.info("Goodbye!\n")


def main():
    """Entry point"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Personal AI Assistant - Autonomous email and LinkedIn automation"
    )
    parser.add_argument(
        '--select-model',
        action='store_true',
        help='Force model selection dialog'
    )
    parser.add_argument(
        '--model',
        type=str,
        help='Specify model directly (e.g., llama3.1, mistral)'
    )
    parser.add_argument(
        '--no-gui',
        action='store_true',
        help='Use terminal interface instead of GUI for model selection'
    )

    args = parser.parse_args()

    # Load environment variables
    load_dotenv()

    # Create necessary directories
    os.makedirs("logs", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    os.makedirs("config", exist_ok=True)
    os.makedirs("src/ui", exist_ok=True)

    # Model selection
    selected_model = None

    if args.model:
        # Model specified via command line
        selected_model = args.model
        logger.info(f"Using model from command line: {selected_model}")
    else:
        # Interactive model selection
        try:
            use_gui = not args.no_gui and os.name == 'nt'  # GUI on Windows by default
            selected_model = get_selected_model(
                force_reselect=args.select_model,
                use_gui=use_gui
            )

            if not selected_model:
                logger.warning("No model selected, using default")
                selected_model = "llama3.1"

        except Exception as e:
            logger.warning(f"Model selection failed: {e}, using default")
            selected_model = "llama3.1"

    # Update environment variable for agents to use
    os.environ['OLLAMA_MODEL'] = selected_model

    # Run orchestrator
    orchestrator = AgentOrchestrator()
    orchestrator.run(selected_model=selected_model)


if __name__ == "__main__":
    main()
