"""
Email Agent - Autonomous email management using LangChain + Ollama
"""

try:
    from langchain.agents import AgentExecutor, create_react_agent
except ImportError:
    from langchain_core.agents import AgentExecutor
    from langchain.agents import create_react_agent

from langchain_ollama import ChatOllama
from langchain.prompts import PromptTemplate
try:
    from langchain.memory import ConversationBufferMemory
except ImportError:
    from langchain_core.memory import ConversationBufferMemory
from typing import List
from loguru import logger
import yaml
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.gmail_tool import fetch_emails_tool, send_email_tool
from skills.ollama_manager import get_ollama_manager


class EmailAgent:
    """Autonomous email management agent"""

    def __init__(self, config_path: str = "src/config/settings.yaml"):
        self.name = "EmailAgent"

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        agent_config = self.config['agents']['email_agent']
        ollama_config = self.config['ollama']

        # Initialize Ollama LLM
        self.llm = ChatOllama(
            model=ollama_config['model'],
            temperature=ollama_config['temperature'],
        )

        # Define tools available to this agent
        self.tools = [
            fetch_emails_tool,
            send_email_tool,
        ]

        # System prompt for the agent
        self.system_prompt = agent_config['system_prompt']

        # Create the agent
        self.agent_executor = self._create_agent()

        logger.info(f"✅ {self.name} initialized with {len(self.tools)} tools")

    def _create_agent(self) -> AgentExecutor:
        """Create the LangChain agent"""

        # ReAct prompt template
        template = '''Answer the following questions as best you can. You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

System Instructions: {system_prompt}

Begin!

Question: {input}
Thought: {agent_scratchpad}'''

        prompt = PromptTemplate.from_template(template)
        prompt = prompt.partial(system_prompt=self.system_prompt)

        # Create the agent
        agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        # Create executor
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=10,
            handle_parsing_errors=True
        )

        return agent_executor

    def process_emails(self) -> str:
        """Main task: Check and process emails"""
        query = """Check for new unread emails and:
        1. List all new emails with subject, sender, and a brief summary
        2. Categorize each email as: urgent, important, normal, or low_priority
        3. Identify any emails that require immediate action
        4. For any simple emails (like thank you notes or confirmations), draft a brief response

        Provide a clear summary of findings."""

        try:
            result = self.agent_executor.invoke({"input": query})
            return result['output']
        except Exception as e:
            logger.error(f"Error processing emails: {e}")
            return f"Error: {str(e)}"

    def generate_daily_summary(self) -> str:
        """Generate a summary of today's emails"""
        query = """Generate a daily email summary:
        1. Total number of emails received today
        2. Breakdown by category (urgent/important/normal/low)
        3. Key action items or follow-ups needed
        4. Any important senders or topics

        Make it concise but informative."""

        try:
            result = self.agent_executor.invoke({"input": query})
            return result['output']
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return f"Error: {str(e)}"

    def run_task(self, task: str) -> str:
        """Execute a custom task"""
        try:
            result = self.agent_executor.invoke({"input": task})
            return result['output']
        except Exception as e:
            logger.error(f"Error executing task: {e}")
            return f"Error: {str(e)}"


if __name__ == "__main__":
    # Test the Email Agent
    from dotenv import load_dotenv
    load_dotenv()

    # Ensure Ollama is running
    try:
        get_ollama_manager()
    except Exception as e:
        print(f"❌ {e}")
        print("Start Ollama with: ollama serve")
        exit(1)

    # Create and test the agent
    print("\n=== Testing Email Agent ===\n")
    agent = EmailAgent()

    print("\n--- Processing Emails ---")
    result = agent.process_emails()
    print(f"\nResult:\n{result}")
