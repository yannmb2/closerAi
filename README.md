# 🚀 CloserAI - AI-Powered Sales Outreach CoPilot

> **Transform cold outreach into warm conversations with AI-powered personalization**

CloserAI is a sophisticated multi-agent system that generates highly personalized outreach emails by intelligently cross-referencing your product documentation with deep research on your target prospects. Using LangGraph's human-in-the-loop workflow, you maintain full control while AI handles the heavy lifting.

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Multi-Agent System](#-multi-agent-system)
- [Human-in-the-Loop Workflow](#-human-in-the-loop-workflow)
- [Installation Guide](#-installation-guide)
- [Configuration](#-configuration)
- [Usage Guide](#-usage-guide)
- [Project Structure](#-project-structure)
- [Technology Stack](#-technology-stack)
- [API Integrations](#-api-integrations)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)

---

## 🎯 Overview

CloserAI solves the challenge of scaling personalized outreach without sacrificing quality. Instead of generic templates, it:

1. **Researches** your target's online presence (LinkedIn, website, blog posts)
2. **Analyzes** their interests, pain points, and recent activities
3. **Matches** relevant features from your product documentation
4. **Generates** a conversational, human-like email with talking points
5. **Reviews** quality and personalization score automatically
6. **Enables** human feedback for iterative refinement before sending

---

## ✨ Key Features

### 🧠 **Session-Scoped Proposal RAG**
- Upload proposals/pitch decks that are automatically chunked and vectorized
- Stored in Pinecone with session-specific namespaces (`proposal_session_{thread_id}`)
- Intelligent matching of proposal points with prospect's interests
- Automatic cleanup after email send to prevent data accumulation

### 🤝 **Connection Context**
- Specify how you know the target person ("We met at TechCrunch 2024", "Mutual friend John Smith")
- AI uses this context prominently in opening lines for authentic communication
- Transforms cold emails into warm introductions

### 🔍 **Multi-Source Research**
- **LinkedIn**: Profile data, recent posts, and activities (via Apify)
- **Website**: Company information, about pages, blog content
- **Web Search**: Recent news, press releases, and public mentions (via Serper)
- **Blog Posts**: Thought leadership and content analysis

### 🎨 **Conversational Email Generation**
- GPT-4o-mini powered for natural, human-like tone
- No corporate jargon or marketing buzzwords
- Dynamic personalization based on research insights
- Smart signature handling prevents duplication during iterations

### 👤 **Human-in-the-Loop (HITL)**
- Review generated emails before sending
- Provide feedback for regeneration ("make it shorter", "focus more on X")
- Iterative refinement while maintaining context
- Full control over final output

### 📊 **Quality Scoring**
- Automatic personalization score (0.0 - 1.0)
- Identifies weak spots in email quality
- Suggests improvements based on talking points
- Ensures emails meet quality threshold before human review

### 🔄 **Smart State Management**
- LangGraph state persistence with MemorySaver
- Thread-based conversation tracking
- Maintains context across feedback iterations
- Graceful error handling and recovery

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (Flask)                       │
│  • Web UI for input (target info, proposal upload)         │
│  • Real-time status updates via SSE                        │
│  • Human review interface with feedback                    │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              LangGraph Workflow Orchestrator                │
│  • StateGraph with checkpointing                           │
│  • Interrupt before human review                           │
│  • Conditional routing based on quality/approval           │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┬──────────────┐
        ▼              ▼              ▼              ▼
   ┌─────────┐   ┌─────────┐   ┌──────────┐   ┌─────────┐
   │Research │   │Analysis │   │  Email   │   │ Review  │
   │ Agent   │   │ Agent   │   │  Writer  │   │ Agent   │
   └────┬────┘   └────┬────┘   └────┬─────┘   └────┬────┘
        │             │              │              │
        └─────────────┴──────────────┴──────────────┘
                       │
        ┌──────────────┼──────────────┬──────────────┐
        ▼              ▼              ▼              ▼
   ┌─────────┐   ┌─────────┐   ┌──────────┐   ┌─────────┐
   │LinkedIn │   │  Web    │   │ Pinecone │   │ Serper  │
   │Scraper  │   │Scraper  │   │  Vector  │   │ Search  │
   │(Apify)  │   │ Tool    │   │  Store   │   │  Tool   │
   └─────────┘   └─────────┘   └──────────┘   └─────────┘
```

---

## 🤖 Multi-Agent System

### 1️⃣ **Research Agent** (`src/agents/research_agent.py`)

**Purpose**: Gather comprehensive information about the target prospect

**Responsibilities**:
- Scrape LinkedIn profile (headline, bio, experience, posts)
- Extract website content (company info, about page, team)
- Search recent activities and news mentions
- Collect blog posts and thought leadership content

**Tools Used**:
- `LinkedInScraperTool`: Apify-powered LinkedIn data extraction
- `WebScraperTool`: Trafilatura-based website content extraction
- `SearchTool`: Serper API for web search

**Output**:
```python
{
    "linkedin_data": {...},
    "website_content": "...",
    "recent_activities": [...],
    "blog_posts": [...]
}
```

---

### 2️⃣ **Analysis Agent** (`src/agents/analysis_agent.py`)

**Purpose**: Extract actionable talking points and match with product features

**Responsibilities**:
- Parse research data to identify interests and pain points
- Query proposal content from Pinecone RAG
- Query product documentation from Pinecone
- Generate prioritized talking points with relevance scores
- Match prospect needs with product capabilities

**Tools Used**:
- `VectorStoreTool`: Pinecone RAG for proposals and product docs
- GPT-4o-mini for insight extraction

**Output**:
```python
{
    "talking_points": [
        {
            "insight": "Target recently posted about scaling challenges",
            "source": "LinkedIn post from 5 days ago",
            "relevance_score": 0.92,
            "suggested_talking_point": "Our automation reduces manual work by 70%"
        },
        ...
    ],
    "product_matches": [...]
}
```

---

### 3️⃣ **Email Writer Agent** (`src/agents/email_writer_agent.py`)

**Purpose**: Generate highly personalized, conversational emails

**Responsibilities**:
- Create natural opening based on connection context
- Weave talking points into conversational narrative
- Reference specific prospect activities and interests
- Incorporate relevant product features naturally
- Add custom signature from `email_signature.txt`
- Handle feedback iterations with clean regeneration

**Key Features**:
- **Signature Management**: 
  - `_remove_signature()`: Strips existing signature before LLM processing
  - `_add_signature()`: Always removes first to prevent duplication
- **Feedback Handling**: 
  - `_generate_email_with_feedback()`: Receives clean email without signature
  - Maintains context while incorporating user feedback
- **Conversational Prompts**: No corporate jargon, friendly tone, specific references

**Output**:
```python
{
    "email_draft": "Hey [Name],\n\nI saw your recent post...",
    "email_subject": "Quick thought on [specific topic]",
    "personalization_score": 0.85
}
```

---

### 4️⃣ **Review Agent** (`src/agents/review_agent.py`)

**Purpose**: Evaluate email quality and suggest improvements

**Responsibilities**:
- Assess personalization depth and authenticity
- Verify talking points are well-integrated
- Check for generic language or templates
- Calculate personalization score
- Determine if automatic retry is needed (score < 0.7)

**Output**:
```python
{
    "review_feedback": "Strong opening with specific reference...",
    "personalization_score": 0.85,
    "should_retry": False
}
```

---

## 🔄 Human-in-the-Loop Workflow

The workflow is orchestrated by **LangGraph** with built-in human review checkpoints:

### Workflow Stages

```
1. RESEARCH
   ├─ LinkedIn scraping
   ├─ Website extraction
   ├─ Web search
   └─ Blog analysis
        ↓
2. ANALYSIS
   ├─ Extract talking points
   ├─ Query proposal RAG
   ├─ Query product docs
   └─ Match features to needs
        ↓
3. EMAIL GENERATION
   ├─ Build context with connection
   ├─ Generate conversational draft
   ├─ Calculate personalization score
   └─ Add signature
        ↓
4. REVIEW
   ├─ Auto-evaluation
   ├─ Quality scoring
   └─ Decide: retry vs human review
        ↓
5. HUMAN REVIEW (⚠️ INTERRUPT POINT)
   ├─ Display draft to user
   ├─ Collect approval/feedback
   └─ Decision:
       • APPROVE → Send email
       • FEEDBACK → Regenerate (back to step 3)
        ↓
6. EMAIL SEND (if approved)
   ├─ Send via SMTP
   ├─ Cleanup Pinecone session namespace
   └─ Return final email
```

### Interrupt Configuration

```python
workflow.compile(
    checkpointer=self.memory,
    interrupt_before=["human_review"]  # Pauses here for user input
)
```

### State Persistence

- **MemorySaver**: Stores workflow state in memory
- **Thread ID**: Unique identifier for each session
- **Checkpointing**: Enables resuming from interruption points
- **Feedback Loop**: Maintains context across iterations

### Human Feedback Examples

```
User: "Make it shorter and focus more on the automation benefits"
→ Email regenerates with emphasis on automation

User: "Too formal, make it more casual"
→ Email regenerates with friendlier tone

User: "Reference their recent blog post about AI"
→ Email regenerates with specific blog mention
```

---

## 📦 Installation Guide

### Prerequisites

- **Python 3.9 - 3.12** (3.13 works but some dependencies may have compatibility issues)
- **pip** package manager
- **Virtual environment** (recommended)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yannmb2/closerAi.git
cd closerAi
```

### Step 2: Create Virtual Environment

```bash
# Using venv
python3 -m venv venv

# Activate on macOS/Linux
source venv/bin/activate

# Activate on Windows
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Install Playwright (for web scraping)

```bash
playwright install
playwright install-deps
```

### Step 5: Set Up Environment Variables

```bash
# Copy example .env file
cp .env.example .env

# Edit .env with your API keys (see Configuration section)
nano .env  # or use your preferred editor
```

### Step 6: Create Email Signature File

```bash
# Create signature file in project root
cat > email_signature.txt << 'EOF'
Best regards,
[Your Name]
[Your Title] at [Your Company]

📧 your.email@company.com
📱 +1 (555) 123-4567
🌐 www.yourcompany.com
🔗 linkedin.com/in/yourprofile
EOF
```

### Step 7: Load Product Documentation

```bash
# Place your product docs in docs/product/
mkdir -p docs/product
# Copy your markdown files there

# Load into Pinecone
python scripts/load_product_docs.py
```

### Step 8: Run the Application

```bash
python app.py
```

The app will start on `http://localhost:5000`

---

## ⚙️ Configuration

### Required API Keys (`.env` file)

```env
# OpenAI API (Required)
OPENAI_API_KEY=sk-proj-your-key-here
OPENAI_MODEL=gpt-4o-mini

# Pinecone Vector Database (Required)
PINECONE_API_KEY=your-pinecone-key
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=closerai

# Serper Search API (Required for web search)
SERPER_API_KEY=your-serper-key

# Apify LinkedIn Scraper (Optional - requires paid plan for API access)
# Free plan only works via UI, not API
# APIFY_API_TOKEN=apify_api_your-token

# Email Sending (Optional - for direct sending)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=your.email@gmail.com
SMTP_PASSWORD=your-app-password  # Gmail app password (16 chars)

# Application Settings
LOG_LEVEL=INFO
MAX_RETRIES=3
TIMEOUT_SECONDS=30
```

### Getting API Keys

#### OpenAI
1. Visit https://platform.openai.com/api-keys
2. Create new secret key
3. Copy to `.env`

#### Pinecone
1. Visit https://app.pinecone.io/
2. Sign up for free tier
3. Create project and get API key
4. Note your environment region (e.g., `us-east-1`)

#### Serper
1. Visit https://serper.dev/
2. Sign up for free tier (2,500 free searches)
3. Get API key from dashboard

#### Apify (Optional)
1. Visit https://apify.com/
2. Free tier available but API access requires paid plan ($49/month)
3. For LinkedIn scraping via API

#### Gmail SMTP (Optional)
1. Enable 2FA on your Google account
2. Go to https://myaccount.google.com/apppasswords
3. Generate 16-character app password
4. Use this password in `.env`

---

## 🚦 Usage Guide

### Web Interface

1. **Start the Server**
   ```bash
   python app.py
   ```

2. **Open Browser**
   Navigate to `http://localhost:5000`

3. **Fill Input Form**
   - **Target Name**: "Andrew Ng"
   - **Target Company**: "DeepLearning.AI"
   - **LinkedIn URL**: "https://www.linkedin.com/in/andrewyng/"
   - **Website URL**: "https://www.deeplearning.ai/"
   - **How You Know Them**: "We met at NeurIPS 2024" or "Mutual friend Yann LeCun"
   - **Upload Proposal**: Select PDF/DOCX file (optional)

4. **Submit and Wait**
   - Research phase: ~30 seconds
   - Analysis phase: ~20 seconds
   - Email generation: ~15 seconds
   - Review: ~10 seconds

5. **Human Review**
   - Email draft appears with subject line
   - Personalization score displayed
   - Options:
     - **Approve**: Sends email and returns final version
     - **Provide Feedback**: Enter text like "make it shorter" → regenerates
     - **Edit Manually**: Copy to your email client

### Programmatic Usage

```python
from src.workflow import OutreachWorkflow
import asyncio

async def main():
    input_data = {
        "target_name": "Andrew Ng",
        "target_company": "DeepLearning.AI",
        "target_linkedin_url": "https://www.linkedin.com/in/andrewyng/",
        "target_website": "https://www.deeplearning.ai/",
        "connection_context": "We met at NeurIPS 2024",
        "product_docs_query": "AI education platforms"
    }
    
    workflow = OutreachWorkflow()
    result = await workflow.run(input_data)
    
    print(f"Subject: {result['final_subject']}")
    print(result['final_email'])
    print(f"Score: {result['personalization_score']}")

asyncio.run(main())
```

---

## 📂 Project Structure

```
closerAi/
├── app.py                      # Flask web server
├── main.py                     # CLI entry point
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (create from .env.example)
├── email_signature.txt         # Your email signature
│
├── src/
│   ├── __init__.py
│   │
│   ├── agents/                 # Multi-agent system
│   │   ├── __init__.py
│   │   ├── base_agent.py       # Abstract base class
│   │   ├── research_agent.py   # LinkedIn, website, blog research
│   │   ├── analysis_agent.py   # Talking points extraction + RAG
│   │   ├── email_writer_agent.py  # Email generation + feedback
│   │   └── review_agent.py     # Quality evaluation
│   │
│   ├── tools/                  # External integrations
│   │   ├── __init__.py
│   │   ├── linkedin_scraper.py # Apify LinkedIn API
│   │   ├── web_scraper.py      # Trafilatura website extraction
│   │   ├── search_tool.py      # Serper web search
│   │   ├── vector_store.py     # Pinecone RAG operations
│   │   ├── email_sender.py     # SMTP email sending
│   │   └── document_parser.py  # PDF/DOCX parsing
│   │
│   ├── workflow/               # LangGraph orchestration
│   │   ├── __init__.py
│   │   └── outreach_workflow.py  # StateGraph + HITL logic
│   │
│   ├── state/                  # State management
│   │   ├── __init__.py
│   │   └── agent_state.py      # TypedDict definitions
│   │
│   └── config/                 # Configuration
│       ├── __init__.py
│       └── settings.py         # Pydantic settings
│
├── templates/                  # Web UI
│   └── index.html             # Frontend interface
│
├── scripts/                    # Utility scripts
│   ├── __init__.py
│   └── load_product_docs.py   # Populate Pinecone with docs
│
├── docs/                       # Documentation
│   ├── product/               # Product docs (load into Pinecone)
│   ├── ARCHITECTURE.md
│   ├── TECHNOLOGY_STACK.md
│   └── API_ALTERNATIVES.md
│
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── test_workflow.py
│   └── test_full_workflow.py
│
└── logs/                       # Application logs
```

---

## 🛠️ Technology Stack

### Core Framework
- **LangGraph 0.2.16**: Multi-agent workflow orchestration with HITL
- **LangChain 0.2.16**: LLM abstraction and tooling
- **Flask 3.0.0**: Web server and API

### AI & ML
- **OpenAI GPT-4o-mini**: Email generation and analysis
- **OpenAI text-embedding-3-small**: Vector embeddings
- **Pinecone**: Vector database for RAG

### Data Processing
- **PyPDF 4.2.0**: PDF parsing for proposals
- **python-docx 1.1.2**: DOCX parsing
- **BeautifulSoup4**: HTML parsing
- **Trafilatura**: Article extraction

### Web Scraping
- **Playwright**: Browser automation
- **Selenium**: Backup web driver
- **Apify Client**: LinkedIn scraping API

### APIs & Integrations
- **Serper**: Google search API
- **SMTP**: Email sending
- **Redis**: Caching (optional)

### Utilities
- **Pydantic**: Settings validation
- **Loguru**: Structured logging
- **Tenacity**: Retry logic
- **python-dotenv**: Environment management

---

## 🔌 API Integrations

### 1. OpenAI API
- **Model**: `gpt-4o-mini`
- **Usage**: Email generation, analysis, review
- **Cost**: ~$0.001 per email
- **Embeddings**: `text-embedding-3-small`

### 2. Pinecone Vector Database
- **Namespaces**:
  - `product_docs`: Your product documentation
  - `proposal_session_{thread_id}`: Session-scoped proposals
- **Dimension**: 1536 (OpenAI embeddings)
- **Metric**: Cosine similarity

### 3. Serper Search API
- **Purpose**: Web search for target research
- **Free Tier**: 2,500 searches/month
- **Fallback**: If Apify LinkedIn fails

### 4. Apify LinkedIn Scraper (Optional)
- **Actor**: `apify/linkedin-profile-scraper`
- **Limitation**: Free plan only works via UI, not API
- **Alternative**: Web search fallback

### 5. SMTP Email Sending (Optional)
- **Provider**: Gmail (or any SMTP)
- **Ports**: 465 (SSL) or 587 (TLS)
- **Auth**: App password required for Gmail

---

## 🐛 Troubleshooting

### Common Issues

#### 1. **Pinecone "0 relevant documents" error**
```bash
# Load product docs first
python scripts/load_product_docs.py
```

#### 2. **Apify authentication error**
- Free plan blocks API access
- Either upgrade to paid plan or disable Apify
- System works fine with web search fallback

#### 3. **SMTP port blocked**
```env
# Try port 465 instead of 587
SMTP_PORT=465
```

#### 4. **Import errors with Python 3.13**
```bash
# Use Python 3.9-3.12 instead
pyenv install 3.11
pyenv local 3.11
```

#### 5. **Playwright not installed**
```bash
playwright install
playwright install-deps
```

#### 6. **Memory errors with large PDFs**
- Reduce proposal file size
- Use text-only documents instead of scanned PDFs

---

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

---

## 📄 License

This project is proprietary software developed for Albert School.

---

## 🙏 Acknowledgments

- **LangChain/LangGraph**: Framework for multi-agent systems
- **OpenAI**: GPT-4o-mini and embeddings
- **Pinecone**: Vector database infrastructure
- **Albert School**: Project sponsor and guidance

---

## 📧 Support

For issues or questions:
- Open an issue on GitHub
- Contact: maribi@albertschool.com

---

**Built with ❤️ by the CloserAI Team**
