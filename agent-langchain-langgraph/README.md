# AI Agents with MongoDB Skill

This repository contains code for an AI Agent that can:

- Answer questions about MongoDB using the MongoDB documentation as a knowledge base
- Summarize content from MongoDB documentation pages

## Project Structure

You can either:

- Use the combined, documented [`agent.ipynb`](./agent.ipynb) notebook for data ingestion and agent execution, or
- Run the existing `data.py` and `main.py` scripts separately, or
- Follow the step-by-step implementation in the `lessons` directory

Each lesson builds upon the previous one, providing a gradual learning experience. If working through the lessons, copy the `key_param.py` file to each lesson directory (`lessons/02-*/`, `lessons/03-*/`, etc.) as you progress.

## Prerequisites

- Python 3.8 or higher
- [MongoDB Atlas account](https://www.mongodb.com/cloud/atlas/register) with a cluster, or [self-managed](https://www.mongodb.com/docs/atlas/cli/current/atlas-cli-deploy-local/) Atlas cluster
- API Keys:
  - [Google Gemini API key](https://ai.google.dev/gemini-api/docs/api-key) for embeddings and the language model

> [!NOTE]
> This demo uses Gemini for both embedding generation and generative responses.

## Setup Instructions

> **Notebook workflow:** [`agent.ipynb`](./agent.ipynb) combines dataset loading, Gemini embedding generation, MongoDB ingestion, vector search tools, and the LangGraph agent. Ingestion and agent execution are disabled by default in the notebook to prevent unintentional API calls or database writes. Enable the respective `RUN_INGESTION` or `RUN_AGENT` flag when you are ready.

### Step 1: Navigate to the Project Directory

First, make sure you're in the correct directory:

```bash
cd AI-Agents-with-MongoDB/01-Building-AI-Agents-with-MongoDB
```

### Step 2: Configure Your API Keys

Create a `.env` file in the project root with your API credentials:

```dotenv
GOOGLE_API_KEY=your_google_api_key_here
MONGODB_URI=your_mongodb_connection_string_here
```

> **Important:** Replace the placeholder values with your actual API keys and MongoDB connection string.

### Step 3: Install the `uv` Package Manager

**Windows (PowerShell - run as Administrator if needed):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS/Linux:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Verify installation:**
```bash
uv --version
```

### Step 4: Set Up Python Environment

**Initialize the project (run these commands one by one):**

**Windows (PowerShell):**
```powershell
# Initialize uv project
uv init

# Create virtual environment
uv venv

# Activate the environment
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
# Initialize uv project  
uv init

# Create virtual environment
uv venv

# Activate the environment
source .venv/bin/activate
```

**Verify your environment is active:** You should see `(.venv)` in your terminal prompt.

### Step 5: Install Dependencies

From the repository root, install the locked dependencies:

```bash
uv sync
```

**Verify installation:**
```bash
uv pip list
```

### Step 6: Use the Combined Notebook

Open [`agent.ipynb`](./agent.ipynb). The notebook combines data ingestion and agent setup in documented Markdown/Python cells. The ingestion and question cells are disabled by default; set `RUN_INGESTION = True` to load documents, create embeddings and create the vector index. Wait for the index to become **Ready** before using the agent.

> Ingestion consumes Gemini quota and writes to MongoDB. The notebook documents a dataset-count dry run that does not make API calls or database writes.

## Running the Agent from the CLI

The original `data.py` and `main.py` scripts remain available as an alternative to the notebook.

1. Load and index data:

   ```bash
   uv run agent-langchain-langgraph/data.py
   ```

2. Run the agent:

   ```bash
   uv run agent-langchain-langgraph/main.py
   ```

## Troubleshooting

### Common Issues and Solutions

**Problem: `ModuleNotFoundError: No module named 'datasets'`**
- **Solution:** Make sure you installed all dependencies including `datasets`: 
  ```bash
  uv add datasets
  ```

**Problem: `sh : The term 'sh' is not recognized` (Windows)**
- **Solution:** Use the PowerShell installation command instead:
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

**Problem: `No pyproject.toml found in current directory`**
- **Solution:** Make sure you're in the correct directory and run `uv init` first:
  ```bash
  cd AI-Agents-with-MongoDB/01-Building-AI-Agents-with-MongoDB
  uv init
  ```

**Problem: API key errors**
- **Solution:** Verify your API keys are correctly set in `.env`:
  - Google Gemini API key: Get from [Google AI Studio](https://aistudio.google.com/apikey)
  - MongoDB URI: Get from your MongoDB Atlas cluster

**Problem: MongoDB connection issues**
- **Solution:** 
  - Ensure your MongoDB Atlas cluster is accessible from your IP address
  - Check that your connection string includes the correct username/password
  - Verify your cluster is running and network access is configured

**Problem: Data loading takes too long or fails**
- **Solution:**
  - Ensure stable internet connection for downloading datasets
  - Check that your Atlas cluster has sufficient storage space
  - Verify the Gemini API key is valid and has sufficient quota

> [!NOTE]
> This project uses the [`uv`](https://docs.astral.sh/uv/) package manager. If you prefer `pip` or `pipenv`, you'll need to adapt the installation commands.

## Attribution

### Datasets

- **MongoDB/mongodb-docs** by MongoDB, Inc.  
  License: CC BY 3.0  
  <https://huggingface.co/datasets/MongoDB/mongodb-docs>  
- **MongoDB/mongodb-docs-embedded** by MongoDB, Inc.  
  License: CC BY 3.0  
  <https://huggingface.co/datasets/MongoDB/mongodb-docs-embedded>  

### Models & APIs

- **Google Gemini** (`gemini-embedding-001` embeddings and `gemini-3.1-flash-lite` generation)  
  <https://ai.google.dev/>
- **MongoDB Atlas** (for database hosting)  
  <https://www.mongodb.com/cloud/atlas>
