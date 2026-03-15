import anthropic
import json
import re
from analyzer.code_scanner import ScanResult, get_complexity_hotspots, get_dependency_summary


def build_analysis_prompt(
    repo_path: str,
    result: ScanResult,
    git_summary: dict,
    sample_files: list[dict],
) -> str:
    lang_str = ", ".join(f"{lang} ({count} files)" for lang, count in result.languages.items())
    deps = get_dependency_summary(result)
    hotspots = get_complexity_hotspots(result, top_n=5)

    samples_text = ""
    for sf in sample_files[:3]:
        samples_text += f"\n\n--- {sf['path']} ({sf['language']}, {sf['lines']} lines) ---\n{sf['content'][:600]}..."

    git_text = ""
    if git_summary:
        git_text = f"""
Git History:
- Total commits: {git_summary.get('commit_count', 'N/A')}
- Contributors: {', '.join(git_summary.get('contributors', [])[:5])}
- Active files: {', '.join(git_summary.get('most_changed_files', [])[:5])}
- Commit message patterns: {', '.join(git_summary.get('message_patterns', [])[:5])}
"""

    return f"""You are a senior software architect performing a deep codebase DNA analysis.

Repo: {repo_path}
Total files: {result.total_files} | Total lines: {result.total_lines:,}
Languages: {lang_str}
Code/blank/comment ratio: {result.total_lines - result.total_blank - result.total_comments}/{result.total_blank}/{result.total_comments}

Top dependencies: {json.dumps(deps, indent=2)}
Complexity hotspots: {json.dumps(hotspots[:3], indent=2)}
{git_text}

Sample file contents:{samples_text}

Perform a comprehensive DNA analysis and respond ONLY with valid JSON:
{{
  "architecture_style": "<e.g. MVC, microservices, monolith, event-driven, layered, etc.>",
  "design_patterns": ["<pattern 1>", "<pattern 2>", "<pattern 3>"],
  "anti_patterns": [
    {{"name": "<anti-pattern>", "evidence": "<what you see that indicates this>", "severity": "<low|medium|high>"}}
  ],
  "tech_debt_score": <integer 1-10, 10 is severe>,
  "tech_debt_items": ["<debt item 1>", "<debt item 2>", "<debt item 3>"],
  "strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "code_health_summary": "<2-3 sentence overall health assessment>",
  "onboarding_difficulty": "<easy|moderate|hard|very hard>",
  "dominant_paradigm": "<OOP|functional|procedural|reactive|mixed>",
  "key_observations": ["<observation 1>", "<observation 2>", "<observation 3>"],
  "recommended_actions": [
    {{"priority": "<high|medium|low>", "action": "<specific actionable recommendation>"}}
  ]
}}"""


def analyze_with_ai(
    client: anthropic.Anthropic,
    repo_path: str,
    result: ScanResult,
    git_summary: dict,
    sample_files: list[dict],
) -> dict:
    prompt = build_analysis_prompt(repo_path, result, git_summary, sample_files)

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = message.content[0].text.strip()

    json_match = re.search(r"\{[\s\S]+\}", raw)
    if not json_match:
        raise ValueError(f"AI returned invalid JSON: {raw[:200]}")

    return json.loads(json_match.group())


def get_sample_files(result, root_path: str, n: int = 5) -> list[dict]:
    from pathlib import Path
    samples = []
    # Pick a mix of large and medium files
    sorted_metrics = sorted(result.file_metrics, key=lambda m: m.lines, reverse=True)
    picked = sorted_metrics[:n]
    for m in picked:
        try:
            content = Path(root_path, m.path).read_text(encoding="utf-8", errors="ignore")
            samples.append({"path": m.path, "language": m.language, "lines": m.lines, "content": content})
        except Exception:
            pass
    return samples
