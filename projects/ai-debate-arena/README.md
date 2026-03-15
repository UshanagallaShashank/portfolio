# ⚔️ AI Debate Arena

A multi-agent adversarial debate system where Claude AI agents argue opposing positions on any topic — with a third Judge agent scoring the winner.

## What makes it unique

Unlike simple chatbots, this system orchestrates **three distinct AI agents** in an adversarial setting:

- **Debater FOR** — argues in favor of the motion with a configurable persona and style
- **Debater AGAINST** — argues against the motion with a different persona and style
- **Judge Agent** — evaluates all arguments, scores each debater (0-10), and delivers a reasoned verdict

The debate follows a structured format:
1. **Opening Statements** — each debater presents their core thesis
2. **First Rebuttals** — direct attacks on the opponent's arguments
3. **Second Rebuttals** — counter-defense and deeper analysis
4. **Closing Statements** — final summation and appeal
5. **Verdict** — judge scores, declares winner, highlights key moments

Arguments stream in real-time via **Server-Sent Events (SSE)**.

## Tech Stack

- **Backend**: Python, FastAPI, Anthropic SDK (Claude Opus 4.6)
- **Frontend**: Vanilla HTML/CSS/JS with SSE streaming
- **AI**: Multi-agent orchestration via Claude API

## Setup

```bash
# Clone the repo
git clone https://github.com/UshanagallaShashank/ai-debate-arena
cd ai-debate-arena

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and add your Anthropic API key

# Run
uvicorn main:app --reload
```

Then open [http://localhost:8000](http://localhost:8000)

## Usage

1. Enter a debate motion (e.g., *"Remote work is better than office work"*)
2. Customize debater names, backgrounds, and argumentation styles
3. Click **Start Debate** and watch the agents clash in real time
4. See the judge's scored verdict with strengths, key moments, and reasoning

## Example Topics

- "Social media does more harm than good"
- "Universal Basic Income should be implemented globally"
- "Space exploration should be prioritized over ocean exploration"
- "Artificial intelligence will eliminate more jobs than it creates"
- "Democracy is the worst form of government, except for all the others"

## Project Structure

```
ai-debate-arena/
├── main.py              # FastAPI app + SSE streaming orchestration
├── agents/
│   ├── debater.py       # Debater agent — persona-driven argumentation
│   └── judge.py         # Judge agent — structured verdict with JSON output
├── models/
│   └── debate.py        # Pydantic models for type-safe debate state
├── static/
│   ├── index.html       # Live streaming debate UI
│   └── style.css        # Dark arena-themed design
└── requirements.txt
```

## Architecture

```
User Input → FastAPI → [Debater FOR Agent] ──┐
                     → [Debater AGAINST]  ──┤→ Judge Agent → Verdict
                                             └→ SSE Stream → Browser
```

Each debater receives the full debate history as context, enabling genuine response to the opponent's points rather than independent monologues.

---

Built with [Claude API](https://www.anthropic.com/api) by Shashank Ushanagalla
