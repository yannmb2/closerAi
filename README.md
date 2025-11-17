# CloserAI - Multi-Agent Personalized Outreach System

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![LangChain](https://img.shields.io/badge/LangChain-0.2+-green.svg)](https://github.com/langchain-ai/langchain)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange.svg)](https://github.com/langchain-ai/langgraph)

A sophisticated multi-agent system built with **LangGraph** and **LangChain** that generates highly personalized outreach emails by cross-referencing product documentation with public information about targets (websites, LinkedIn, blogs).

## 🎯 Purpose

This school project demonstrates how to build an intelligent, multi-agent system that:

- Researches target information from multiple sources
- Analyzes data to extract relevant talking points
- Matches product features to target needs using RAG
- Generates personalized outreach emails
- Reviews and refines output for quality

## 🏗️ Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        INPUT                                     │
│  (Target Name, Company, LinkedIn, Website, Product Query)        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    RESEARCH AGENT                                │
│  • Web Scraping (Trafilatura, BeautifulSoup)                    │
│  • LinkedIn Data (Apify API)                                     │
│  • Search API (Serper/Google)                                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ANALYSIS AGENT                                │
│  • Extract Talking Points (LLM)                                  │
│  • Identify Pain Points                                          │
│  • Match Product Features (RAG + Pinecone)                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                EMAIL WRITER AGENT                                │
│  • Generate Personalized Email (GPT-4)                           │
│  • Create Subject Line                                           │
│  • Calculate Personalization Score                               │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REVIEW AGENT                                  │
│  • Evaluate Email Quality                                        │
│  • Provide Improvement Feedback                                  │
│  • Retry if Score < Threshold                                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   FINAL OUTPUT                                   │
│  (Personalized Email + Subject + Score)                          │
└─────────────────────────────────────────────────────────────────┘
```

### Technology Stack

#### Core Framework

- **LangChain**: LLM orchestration and chains
- **LangGraph**: Multi-agent workflow orchestration with state graphs
- **OpenAI GPT-4**: Language model for generation and analysis

#### RAG & Vector Store

- **Pinecone**: Cloud-native vector database for product documentation
- **OpenAI Embeddings**: Text embeddings for semantic search

#### Data Collection

- **Trafilatura**: Web content extraction
- **BeautifulSoup4**: HTML parsing
- **Selenium/Playwright**: Dynamic content scraping
- **Apify**: LinkedIn profile scraping (professional API)
- **Serper API**: Google search integration

#### Data Processing

- **Pandas**: Data manipulation
- **Pydantic**: Data validation and settings management
- **Python-dotenv**: Environment configuration

#### Infrastructure

- **Redis**: Caching layer (optional)
- **Loguru**: Advanced logging
- **Tenacity**: Retry logic

#### Testing & Quality

- **Pytest**: Testing framework
- **Black**: Code formatting
- **Flake8**: Linting
- **Mypy**: Type checking

## 📁 Project Structure

```
closerAi/
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py              # Configuration management
│   ├── state/
│   │   ├── __init__.py
│   │   └── agent_state.py           # LangGraph state definitions
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py            # Base agent class
│   │   ├── research_agent.py        # Target research
│   │   ├── analysis_agent.py        # Data analysis & RAG
│   │   ├── email_writer_agent.py    # Email generation
│   │   └── review_agent.py          # Quality review
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── web_scraper.py           # Web scraping utilities
│   │   ├── linkedin_scraper.py      # LinkedIn data extraction
│   │   ├── vector_store.py          # Pinecone RAG operations
│   │   └── search_tool.py           # Search API integration
│   └── workflow/
│       ├── __init__.py
│       └── outreach_workflow.py     # LangGraph workflow
├── scripts/
│   ├── __init__.py
│   └── load_product_docs.py         # Load docs to Pinecone
├── tests/
│   ├── __init__.py
│   └── test_workflow.py             # Unit tests
├── docs/
│   └── product/
│       └── overview.md              # Sample product docs
├── main.py                          # Entry point
├── requirements.txt                 # Python dependencies
├── pyproject.toml                   # Project configuration
├── .env.example                     # Environment variables template
├── .gitignore
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- OpenAI API key
- Pinecone account and API key
- Apify API token (for LinkedIn scraping)
- (Optional) Serper API key for search

### Installation

1. **Clone the repository:**

   ```bash
   git clone <repository-url>
   cd closerAi
   ```

2. **Create a virtual environment:**

   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment:**

   - Windows PowerShell:
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - Windows CMD:
     ```cmd
     .\venv\Scripts\activate.bat
     ```
   - Linux/Mac:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

5. **Configure environment variables:**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your API keys:

   ```env
   OPENAI_API_KEY=your_openai_api_key
   PINECONE_API_KEY=your_pinecone_api_key
   PINECONE_ENVIRONMENT=your_pinecone_environment
   PINECONE_INDEX_NAME=outreach-knowledge-base
   APIFY_API_TOKEN=your_apify_api_token
   SERPER_API_KEY=your_serper_api_key (optional)
   ```

   **Get API Keys:**

   - OpenAI: https://platform.openai.com/api-keys
   - Pinecone: https://app.pinecone.io/
   - Apify: https://apify.com/ (Sign up → Settings → API)
   - Serper: https://serper.dev/ (Optional, 2,500 free searches)

### Load Product Documentation

Before running the workflow, load your product documentation into Pinecone:

```bash
python scripts/load_product_docs.py
```

This will:

- Create a Pinecone index (if it doesn't exist)
- Load sample product documentation
- Index documents for RAG queries

### Run the Application

```bash
python main.py
```

## 💡 Usage

### Basic Usage

Edit `main.py` to customize the input:

```python
input_data = {
    "target_name": "John Doe",
    "target_company": "TechCorp Inc.",
    "target_linkedin_url": "https://www.linkedin.com/in/johndoe",
    "target_website": "https://www.techcorp.com",
    "product_docs_query": "automation tools for sales teams"
}

workflow = OutreachWorkflow()
result = await workflow.run(input_data)

print(f"Subject: {result['final_subject']}")
print(result['final_email'])
```

### Advanced Configuration

Customize agent behavior in `src/config/settings.py`:

```python
class Settings(BaseSettings):
    openai_model: str = "gpt-4-turbo-preview"
    temperature: float = 0.7
    max_iterations: int = 10
    # ... more settings
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test
python tests/test_workflow.py
```

## 🔧 Key Features

### 1. Multi-Agent Architecture (LangGraph)

- **State Graph**: Orchestrates agent execution flow
- **Conditional Edges**: Dynamic routing based on quality scores
- **Retry Logic**: Automatically retries email generation if quality is low

### 2. RAG with Pinecone

- **Vector Indexing**: Product docs embedded and indexed
- **Semantic Search**: Matches target needs to product features
- **Context-Aware**: Uses retrieved context for personalization

### 3. Intelligent Research

- **Multi-Source**: Combines LinkedIn, website, blog, and search data
- **Web Scraping**: Extracts clean content from target sources
- **Activity Tracking**: Analyzes recent posts and activities

### 4. Quality Assurance

- **Review Agent**: Evaluates email quality
- **Personalization Score**: Quantifies personalization level
- **Iterative Improvement**: Refines output based on feedback

### 5. Modular Design

- **Pluggable Agents**: Easy to add/modify agents
- **Tool Abstraction**: Swappable data sources
- **State Management**: Clean state transitions

## 🔑 API Keys and Services

### Required

- **OpenAI**: GPT-4 for language generation ($50-100/month typical)
- **Pinecone**: Vector database for RAG ($70/month starter, free tier available)
- **Apify**: LinkedIn profile scraping ($5-10/month for ~100 profiles, $5 free credits)

### Optional (Enhances functionality)

- **Serper API**: Better search results (2,500 free searches/month, then $5/1000)
- **Redis**: Caching for performance (free if self-hosted)

### Free Alternatives

- **DuckDuckGo Search**: Free alternative to Serper (see `docs/API_ALTERNATIVES.md`)
- **ChromaDB**: Local vector database alternative to Pinecone for development

**📚 See `docs/API_ALTERNATIVES.md` for detailed comparison and migration guides!**

## 🎓 Educational Value

This project demonstrates:

1. **Multi-Agent Systems**: Coordinating specialized agents
2. **LangGraph**: State-based workflow orchestration
3. **RAG Architecture**: Retrieval-augmented generation
4. **LLM Integration**: Practical GPT-4 usage
5. **Web Scraping**: Ethical data collection
6. **Async Python**: Modern async/await patterns
7. **Type Safety**: Pydantic models and type hints
8. **Testing**: Pytest for agent testing
9. **Configuration Management**: Environment-based config
10. **Production Patterns**: Logging, retry logic, error handling

## 📊 Output Example

```
Subject: Your recent post on sales automation caught my attention

Hi John,

I noticed your recent LinkedIn post about the challenges of scaling
personalized outreach at TechCorp. Your point about maintaining quality
while increasing volume resonates deeply—it's something we've helped
several enterprise SaaS teams solve.

Our AI-powered platform might align well with what you're building.
We use natural language processing to analyze prospect data and generate
contextually relevant messages, helping teams like yours increase response
rates by 3x while saving 10+ hours per week.

Would you be open to a quick 15-minute call next week to explore if
there's a fit?

Best regards,
[Your Name]

---
Personalization Score: 0.87
```

## 🛠️ Customization

### Add New Data Sources

Create a new tool in `src/tools/`:

```python
class CustomScraperTool:
    async def scrape(self, url: str) -> Dict:
        # Your implementation
        pass
```

### Add New Agents

Create a new agent in `src/agents/`:

```python
class CustomAgent(BaseAgent):
    async def execute(self, state: AgentState) -> Dict:
        # Your logic
        return {"key": "value"}
```

Update the workflow to include your agent.

## 🤝 Contributing

This is a school project, but suggestions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📝 License

This project is created for educational purposes.

## 🙏 Acknowledgments

- **LangChain** team for the excellent framework
- **LangGraph** for multi-agent orchestration
- **Pinecone** for vector database infrastructure
- OpenAI for GPT-4 API

## 📧 Contact

For questions or collaboration:

- GitHub: [yannmb2](https://github.com/yannmb2)
- Project: [closerAi](https://github.com/yannmb2/closerAi)

---

**Built with ❤️ using LangGraph, LangChain, and Pinecone**
