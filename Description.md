# VeriSkill — Developer Intelligence & Verification System

VeriSkill is a sophisticated, AI-driven platform designed to provide objective, data-driven evaluations of a developer's skills and professional profile by analyzing their GitHub repositories. Unlike traditional resumes, VeriSkill looks at the actual code, development patterns, and historical behavior to build an authentic developer profile.

---

## 🚀 How the Project Works

VeriSkill operates as a full-stack asynchronous pipeline. When a user inputs a GitHub repository URL, the system triggers a multi-stage analysis process that combines static code analysis, behavioral heuristics, and Large Language Models (LLMs) to produce a comprehensive intelligence report.

### 1. Data Acquisition Phase
- **GitHub API Integration**: The system uses the `GitHubService` to communicate with GitHub's REST API v3. 
- **Recursive Tree Fetching**: It doesn't just fetch the root; it recursively scans the entire file tree to understand the full project structure.
- **Selective Content Loading**: To optimize performance and respect rate limits, only relevant code files (based on extension) are fetched and processed.

### 2. Preprocessing Phase
- **Data Sanitization**: The `PreprocessingService` cleans raw GitHub data, stripping away noise and formatting it into a unified internal schema.
- **Contributor Mapping**: Identifies all unique contributors and their specific activity levels to set a baseline for the ownership analysis.

### 3. Analysis Pipeline
The **Analysis Service** orchestrates five specialized modules. Each module is a standalone unit of logic located in `app/analyzers/`.

### 4. Intelligence & AI Generation
- **Heuristic Classification**: The `SkillClassifier` uses a weighted scoring model to determine the developer's seniority level.
- **LLM Insights**: The `IntelligenceService` uses prompt engineering to feed the gathered metrics into Groq or OpenAI, generating a human-readable professional assessment.

---

## 🛠️ Complete Feature Breakdown (Technical Detail)

### 1. 📊 Code Quality Analysis (`app/analyzers/code_quality.py`)
This feature evaluates the technical "health" of the codebase using several metrics:
- **Complexity Analysis**: Uses heuristics to detect "God Files" and overly complex functions that would be difficult to maintain.
- **Documentation Ratio**: Calculates the percentage of code that is covered by docstrings and inline comments.
- **File Length Management**: Penalizes extremely long files, which often indicate poor separation of concerns.
- **Naming Conventions**: Scans for standard naming patterns (camelCase, snake_case) relevant to the primary language detected.
- **Tech Used**: Python `ast` parsing logic and regex-based pattern matching.

### 2. 🏗️ Architecture & Project Organization (`app/analyzers/architecture.py`)
This feature looks at the "big picture" of the project:
- **Project Structure**: Analyzes the directory depth and organization to see if it follows standard conventions (e.g., separating source, tests, and config).
- **Modularity Score**: Evaluates how well the code is decoupled. High scores are given for projects with clear internal API boundaries.
- **Design Pattern Detection**: Scans for common architectural patterns like MVC (Model-View-Controller), Factory, Singleton, and Middleware.
- **Dependency Analysis**: Examines `package.json`, `requirements.txt`, or `go.mod` to evaluate how the developer manages third-party libraries.
- **Tech Used**: Recursive tree traversal algorithms and structural signature matching.

### 3. 📈 Development Behavior & Discipline (`app/analyzers/behavior.py`)
This feature analyzes the developer's "work habits" through their commit history:
- **Commit Velocity**: Measures how frequently the developer pushes code.
- **Work Consistency**: Uses a "consistency coefficient" to detect steady development vs. sporadic bursts.
- **Commit Message Quality**: Uses regex and length analysis to distinguish between professional messages ("Refactor auth middleware") and poor ones ("fix", "update", "asdf").
- **Activity Span**: Calculates the "longevity" of the developer's involvement in the project.
- **Tech Used**: Python `datetime` math and statistical variance calculations.

### 4. 🔐 Authenticity & Ownership Verification (`app/analyzers/ownership.py`)
One of the most critical features, ensuring the developer actually wrote what they claim:
- **Author Identity Matching**: Cross-references commit emails and GitHub logins with the repository owner's profile.
- **Contribution Ratio**: Calculates exactly what percentage of the codebase was authored by the developer being analyzed.
- **Risk Flagging**: Identifies anomalies like "Massive single-day additions" which often indicate a cloned repository or a boilerplate copy-paste.
- **Multi-Author Detection**: Determines if the developer can work in a team or is primarily a solo contributor.
- **Tech Used**: Identity resolution logic and historical data cross-referencing.

### 5. 🎯 Technical Pattern Detection (`app/analyzers/patterns.py`)
Determines the developer's "Modernity" and specialization:
- **Framework Fingerprinting**: Detects the use of modern frameworks like React, Vue, FastAPI, Django, Spring Boot, etc.
- **Development Practices**: Scans for the presence of professional tools like:
    - **CI/CD**: `.github/workflows`, `.gitlab-ci.yml`
    - **Containerization**: `Dockerfile`, `docker-compose.yml`
    - **Testing**: `pytest`, `jest`, `junit` directories.
    - **Environment**: `.env.example`, `config.yaml`
- **Language Diversity**: Analyzes the distribution of different programming languages across the repository.
- **Tech Used**: Extension mapping and file-signature detection.

---

## ⛓️ Technical Workflow & Dataflow

1.  **Request**: The `AnalysisRouter` receives a GitHub URL.
2.  **Fetch**: `GitHubService` makes parallel async requests to the GitHub API.
3.  **Clean**: `PreprocessingService` organizes the JSON response into a Pythonic Data Model.
4.  **Analyze**: The `AnalysisService` runs all 5 analyzers (Code Quality, Architecture, Behavior, Ownership, Patterns).
5.  **Score**: Scores are aggregated using a **Weighted Average Algorithm** (e.g., Code Quality is weighted higher than Pattern Detection).
6.  **Classify**: The `SkillClassifier` determines the Level (Expert, Advanced, etc.).
7.  **Enrich**: The `IntelligenceService` calls the LLM (Groq/OpenAI) to turn raw numbers into a professional text report.
8.  **Persist**: The result is saved to the SQLite database via `RepositoryService`.
9.  **Display**: The Frontend (Vanilla JS) fetches the result and renders it using **Chart.js**.

---

## 💻 Tech Stack & Feature Integration

| Technology | How it works with Features |
| :--- | :--- |
| **FastAPI** | Orchestrates the entire async flow and handles API routing for analysis. |
| **Httpx** | Enables fast, non-blocking data fetching from GitHub API for all modules. |
| **SQLAlchemy** | Manages the "History" feature, allowing users to revisit past analyses. |
| **Groq / OpenAI** | Powers the "AI Insights" feature, providing human-like reasoning for scores. |
| **Vanilla CSS** | Provides the "Clean Professional UI" with high-contrast light mode styling. |
| **Chart.js** | Renders the Skill Radar and Score Doughnuts on the Dashboard. |
| **Python AST** | (Internal) Used by the Code Quality analyzer to "read" and evaluate code structure. |

---

## 📋 System Requirements
- **Python 3.9+**
- **GitHub Personal Access Token** (Required for repo analysis)
- **Groq API Key** (Default LLM provider) or **OpenAI API Key**
