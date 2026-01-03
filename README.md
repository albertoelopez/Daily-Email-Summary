# 🤖 Personal AI Assistant

**100% Free, Local, Autonomous** email and LinkedIn automation using Ollama + LangChain.

## Features

✅ **Autonomous Email Management**
- Automatically checks Gmail inbox
- Categorizes emails (urgent/important/normal/low)
- Drafts responses to common patterns
- Generates daily summaries
- Identifies action items

✅ **LinkedIn Automation**
- Monitors notifications and messages
- Professional engagement
- Connection request management

✅ **Completely Free**
- Uses Ollama (local LLM)
- Gmail API (free tier)
- No API costs, runs 24/7 on your machine

✅ **Autonomous Operation**
- Background scheduling
- Runs as Windows service/daemon
- Auto-generates summaries

## Architecture

```
┌─────────────────────────────────────┐
│  LangChain Agent Framework          │
├─────────────────────────────────────┤
│  ┌──────────┐    ┌──────────────┐  │
│  │  Email   │    │  LinkedIn    │  │
│  │  Agent   │    │  Agent       │  │
│  └────┬─────┘    └──────┬───────┘  │
│       │                 │           │
│  ┌────┴─────────────────┴───────┐  │
│  │  Ollama (Local LLM)          │  │
│  │  - llama3.1 / mistral        │  │
│  │  - 100% Free                 │  │
│  └──────────────────────────────┘  │
│                                     │
│  ┌──────────┐    ┌──────────────┐  │
│  │ Gmail    │    │ Playwright   │  │
│  │ API      │    │ (LinkedIn)   │  │
│  └──────────┘    └──────────────┘  │
└─────────────────────────────────────┘
```

## Prerequisites

### 1. Install Ollama

**Windows:**
```bash
# Download from: https://ollama.com/download/windows
# Or use winget:
winget install Ollama.Ollama
```

**Linux/WSL:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### 2. Pull a Model

```bash
# Start Ollama
ollama serve

# In another terminal, pull a model:
ollama pull llama3.1
# Or: ollama pull mistral
```

### 3. Python 3.10+

```bash
python --version  # Should be 3.10 or higher
```

## Installation

### 1. Clone/Navigate to Project

```bash
cd /mnt/d/AI_Projects/daily_summary_emails
```

### 2. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv

# Activate
# Windows:
venv\Scripts\activate
# Linux/WSL:
source venv/bin/activate

# Install packages
pip install -r requirements.txt
```

### 3. Install Playwright Browsers

```bash
playwright install chromium
```

### 4. Setup Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download `credentials.json`
6. Save as `config/credentials.json`

**Detailed Guide:** https://developers.google.com/gmail/api/quickstart/python

### 5. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your settings
# Windows:
notepad .env
# Linux:
nano .env
```

Required settings:
```env
OLLAMA_MODEL=llama3.1
GMAIL_CREDENTIALS_PATH=config/credentials.json

# Optional (for LinkedIn):
LINKEDIN_EMAIL=your_email@example.com
LINKEDIN_PASSWORD=your_password
```

## Usage

### First Run (Model Selection + Gmail Authentication)

```bash
python main.py
```

**Step 1: Select Your Ollama Model**

On first run, you'll see a model selector:

- **Windows**: GUI dropdown with all available models
- **Linux/WSL**: Terminal menu with arrow keys

The system will remember your choice!

**Step 2: Gmail Authentication**

- Browser window opens for Gmail OAuth
- Grant permissions
- Token saved to `config/token.json`
- Subsequent runs won't require browser auth

### Command Line Options

```bash
# Use specific model directly
python main.py --model llama3.1

# Force model selection dialog
python main.py --select-model

# Use terminal UI instead of GUI (Linux-style)
python main.py --no-gui

# Combine options
python main.py --select-model --no-gui
```

### Background Operation

**Option 1: Run in Terminal**
```bash
python main.py
```

**Option 2: Windows Service (Background)**

Create `start_agent.bat`:
```batch
@echo off
cd /d D:\AI_Projects\daily_summary_emails
call venv\Scripts\activate
python main.py
```

Add to Windows Task Scheduler:
1. Open Task Scheduler
2. Create Task
3. Trigger: At system startup
4. Action: Run `start_agent.bat`
5. Run whether user is logged on or not

**Option 3: Linux/WSL Systemd Service**

Create `/etc/systemd/system/ai-assistant.service`:
```ini
[Unit]
Description=Personal AI Assistant
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/mnt/d/AI_Projects/daily_summary_emails
ExecStart=/mnt/d/AI_Projects/daily_summary_emails/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable ai-assistant
sudo systemctl start ai-assistant
sudo systemctl status ai-assistant
```

## Schedule

Default schedule (configurable in `src/config/settings.yaml`):

- **Email checks:** Every 5 minutes
- **LinkedIn checks:** Every 10 minutes
- **Daily summary:** 6:00 PM

## Output Files

All summaries saved to `data/`:

- `email_summary.txt` - Latest email check results
- `linkedin_summary.txt` - Latest LinkedIn activity
- `daily_summary.txt` - Consolidated daily report

## Configuration

### Model Selection

The system automatically detects available Ollama models:

```bash
# See available models
ollama list

# Pull additional models
ollama pull mistral
ollama pull mixtral
ollama pull codellama

# Switch models
python main.py --select-model
```

Recommended models:
- **llama3.1** (8B) - Best balance of speed and quality
- **mistral** (7B) - Fast, good for simple tasks
- **mixtral** (47B) - High quality, slower
- **codellama** - Specialized for code

### Agent Configuration

Edit `src/config/settings.yaml` to customize:

- Check intervals
- Email categories
- Agent prompts
- Auto-response patterns
- Temperature and token limits

## Troubleshooting

### Ollama not connecting

```bash
# Check if Ollama is running:
curl http://localhost:11434

# If not, start it:
ollama serve

# Check available models:
ollama list
```

### Gmail API errors

```bash
# Delete token and re-authenticate:
rm config/token.json
python main.py
```

### LinkedIn not working

- Ensure Playwright is installed: `playwright install chromium`
- LinkedIn may block automation - use at your own risk
- Set `headless: false` in code to see browser for debugging

## Costs

**$0/month** - Completely free!

- Ollama: Free (runs locally)
- Gmail API: Free (generous quota)
- Playwright: Free (open source)
- LangChain: Free (MIT license)

**Only cost:** Your electricity to run Ollama (~10-20W)

## Extending

### Add New Tools

Create a new tool in `src/skills/`:

```python
from langchain.tools import BaseTool

class MyCustomTool(BaseTool):
    name = "my_tool"
    description = "What this tool does"

    def _run(self, query: str) -> str:
        # Your logic here
        return "result"
```

Add to agent in `src/agents/`:

```python
from skills.my_custom_tool import MyCustomTool

self.tools = [
    fetch_emails_tool,
    MyCustomTool(),  # Add your tool
]
```

### Add New Agents

1. Create `src/agents/my_agent.py`
2. Follow pattern from `email_agent.py`
3. Add to orchestrator in `main.py`

## Security Notes

- Gmail credentials stored locally in `config/`
- LinkedIn credentials in `.env` (not committed to git)
- All processing happens locally
- No data sent to external APIs (except Gmail)

## Contributing

This is a personal project, but feel free to:
- Report issues
- Suggest features
- Fork and customize

## License

MIT - Use freely for personal or commercial projects

## Acknowledgments

- [Ollama](https://ollama.com) - Local LLM runtime
- [LangChain](https://langchain.com) - Agent framework
- [Anthropic](https://anthropic.com) - Inspiration from Claude
- Gmail API - Email access
- Playwright - Browser automation

---

**Built with ❤️ using 100% free, open-source tools**

No API costs. No subscriptions. Total control.
