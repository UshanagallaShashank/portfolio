# 🧬 Code DNA Analyzer

An AI-powered codebase profiling tool that analyzes any repo and generates a beautiful HTML "DNA Report" — architectural patterns, code smells, complexity hotspots, tech debt scoring, developer style fingerprinting, and AI-generated recommendations.

## What makes it unique

This isn't a linter or a formatter. It's a **meta-analysis tool** that understands your codebase holistically:

- **Architecture Detection** — Identifies MVC, microservices, event-driven, layered, or other patterns
- **AI Pattern Analysis** — Detects design patterns AND anti-patterns with evidence and severity scores
- **Tech Debt Scoring** — AI scores tech debt 1-10 with specific actionable items
- **Complexity Hotspots** — Finds files with the highest cyclomatic complexity + function length
- **Developer Style Fingerprinting** — Analyzes git history to detect work patterns, commit habits, naming conventions
- **Dependency Intelligence** — Maps most-used libraries and identifies potential issues
- **Beautiful HTML Report** — Interactive charts (Chart.js), dark-themed, shareable

## Use Cases

- **Onboarding** — Understand a new codebase in minutes instead of days
- **Tech debt audits** — Get a prioritized list of what to fix
- **Code reviews** — Identify structural issues beyond surface-level bugs
- **Architecture documentation** — Auto-generate codebase overview for the team

## Tech Stack

- **CLI**: Python, Click
- **AI**: Anthropic SDK (Claude Opus 4.6) for pattern analysis
- **Static Analysis**: Python AST for complexity metrics
- **Git Analysis**: GitPython for contributor and activity patterns
- **Report**: Jinja2 templates + Chart.js

## Setup

```bash
git clone https://github.com/UshanagallaShashank/code-dna-analyzer
cd code-dna-analyzer

pip install -r requirements.txt

cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Usage

```bash
# Analyze current directory
python cli.py analyze .

# Analyze a specific repo
python cli.py analyze /path/to/your/project

# Custom output file + auto-open in browser
python cli.py analyze ./my-app --output my-app-dna.html --open

# Skip git analysis (for non-git directories)
python cli.py analyze ./src --no-git

# Limit files scanned (for large repos)
python cli.py analyze ./big-repo --max-files 100
```

## Report Contents

| Section | What you get |
|---|---|
| Overview | File count, line count, language breakdown |
| Language Distribution | Doughnut chart of languages |
| Code Composition | Code vs comments vs blank lines |
| AI Health Assessment | 2-3 sentence overall health summary |
| Strengths | What the codebase does well |
| Design Patterns | Detected architectural patterns |
| Anti-Patterns | Issues with evidence and severity |
| Tech Debt Items | Specific debt items to address |
| Complexity Hotspots | Most complex files ranked |
| Recommended Actions | Prioritized (high/medium/low) action items |
| Git Intelligence | Contributor stats, work patterns, most-changed files |

## Project Structure

```
code-dna-analyzer/
├── cli.py                     # Click CLI entry point
├── analyzer/
│   ├── code_scanner.py        # AST-based metrics, file scanning
│   ├── pattern_detector.py    # AI-powered pattern/anti-pattern analysis
│   ├── style_profiler.py      # Git history analysis, naming conventions
│   └── report_generator.py   # Jinja2 HTML report generation
├── templates/
│   └── report.html            # Report template (Chart.js, dark theme)
└── requirements.txt
```

---

Built with [Claude API](https://www.anthropic.com/api) by Shashank Ushanagalla
