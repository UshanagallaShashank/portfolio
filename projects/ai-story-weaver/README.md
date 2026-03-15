# 📖 AI Story Weaver

A stateful interactive narrative engine powered by Claude. The AI generates branching stories where your choices persist across chapters, characters remember your actions, and the world changes based on your decisions.

## What makes it unique

This isn't a chatbot or a simple "generate a story" tool. It's a **persistent narrative engine** with real game state:

- **Character Memory** — NPCs remember every interaction with you. Betray someone in chapter 2, and they'll be hostile in chapter 6.
- **World State** — Threats, reputation, items, and resolved events accumulate across the entire story.
- **Consequence Propagation** — Every choice has a `hidden_consequence` stored and fed into the next chapter's context, creating genuine branching.
- **Consistency Enforcement** — The AI is prompted with the full world state, character memories, and choice history to prevent narrative drift.
- **Persistent Storage** — Stories are saved to SQLite so you can pause and continue later.

## Architecture

```
Player Choice → FastAPI → Story Engine (Claude) → SQLite State
                              ↓
                     World State Update
                     Character Memory Update
                     Next Chapter Generation (with full context)
```

Each chapter generation feeds in:
- Last 3 chapters of narrative
- All player choices and their actual consequences
- Character memory summaries
- Current world state (threats, reputation, items)

## Tech Stack

- **Backend**: Python, FastAPI, Anthropic SDK (Claude Opus 4.6)
- **Storage**: SQLite via `aiosqlite` (swappable to Postgres)
- **Frontend**: Vanilla HTML/CSS/JS — no framework needed

## Setup

```bash
git clone https://github.com/UshanagallaShashank/ai-story-weaver
cd ai-story-weaver

pip install -r requirements.txt

cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env

uvicorn main:app --reload
```

Open [http://localhost:8000](http://localhost:8000)

## How it works

1. **Configure** — Choose genre (Fantasy, Sci-Fi, Mystery, Horror, Adventure, Thriller) and tone
2. **Generate** — AI creates a unique world, premise, and 2-3 NPCs
3. **Play** — Each chapter ends with 3 choices (A, B, C — the third is always a wildcard)
4. **Watch the world change** — Your reputation, items, and threats update each chapter
5. **Reach chapter 8** — The finale reflects the cumulative weight of your choices

## Project Structure

```
ai-story-weaver/
├── main.py                    # FastAPI app
├── engine/
│   ├── story_engine.py        # Chapter generation, world state updates, choice application
│   └── state_manager.py       # SQLite CRUD for story state
├── models/
│   └── story.py               # Pydantic models: StoryState, Chapter, Choice, Character
├── static/
│   ├── index.html             # Story UI with world state bar
│   └── style.css              # Dark literary design
└── requirements.txt
```

---

Built with [Claude API](https://www.anthropic.com/api) by Shashank Ushanagalla
