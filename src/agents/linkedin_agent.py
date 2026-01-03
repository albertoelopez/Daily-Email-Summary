"""
LinkedIn Agent - Autonomous LinkedIn management using LangChain + Ollama
"""

try:
    from langchain.agents import AgentExecutor, create_react_agent
except ImportError:
    from langchain_core.agents import AgentExecutor
    from langchain.agents import create_react_agent

from langchain_ollama import ChatOllama
from langchain.prompts import PromptTemplate
from loguru import logger
import yaml
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.linkedin_tool import (
    linkedin_login_tool,
    linkedin_notifications_tool,
    linkedin_messages_tool
)
from skills.ollama_manager import get_ollama_manager


class LinkedInAgent:
    """Autonomous LinkedIn engagement agent"""

    def __init__(self, config_path: str = "src/config/settings.yaml"):
        self.name = "LinkedInAgent"

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        agent_config = self.config['agents']['linkedin_agent']
        ollama_config = self.config['ollama']

        # Initialize Ollama LLM
        self.llm = ChatOllama(
            model=ollama_config['model'],
            temperature=ollama_config['temperature'],
        )

        # Define tools
        self.tools = [
            linkedin_login_tool,
            linkedin_notifications_tool,
            linkedin_messages_tool,
        ]

        self.system_prompt = agent_config['system_prompt']

        # Create the agent
        self.agent_executor = self._create_agent()

        logger.info(f"✅ {self.name} initialized with {len(self.tools)} tools")

    def _create_agent(self) -> AgentExecutor:
        """Create the LangChain agent"""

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

        agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=10,
            handle_parsing_errors=True
        )

        return agent_executor

    def check_activity(self, email: str, password: str) -> str:
        """Check LinkedIn activity"""
        query = f"""First login to LinkedIn using email: {email} and the provided password.
        Then check notifications and messages.

        Provide a summary of:
        1. Important notifications
        2. New messages that need responses
        3. Any connection requests

        Be selective and highlight only important items."""

        try:
            result = self.agent_executor.invoke({"input": query})
            return result['output']
        except Exception as e:
            logger.error(f"Error checking LinkedIn: {e}")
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
    # Test the LinkedIn Agent
    from dotenv import load_dotenv
    load_dotenv()

    try:
        get_ollama_manager()
    except Exception as e:
        print(f"❌ {e}")
        exit(1)

    print("\n=== Testing LinkedIn Agent ===\n")
    agent = LinkedInAgent()

    email = os.getenv("LINKEDIN_EMAIL")
    password = os.getenv("LINKEDIN_PASSWORD")

    if email and password:
        print("\n--- Checking LinkedIn Activity ---")
        result = agent.check_activity(email, password)
        print(f"\nResult:\n{result}")
    else:
        print("Set LINKEDIN_EMAIL and LINKEDIN_PASSWORD in .env to test")
