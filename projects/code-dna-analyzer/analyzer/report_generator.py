from jinja2 import Environment, FileSystemLoader
from pathlib import Path
import json


def generate_html_report(
    repo_path: str,
    scan_result,
    ai_analysis: dict,
    git_summary: dict,
    naming_conventions: dict,
    output_path: str,
    hotspots: list,
    deps: dict,
) -> str:
    templates_dir = Path(__file__).parent.parent / "templates"
    env = Environment(loader=FileSystemLoader(str(templates_dir)))
    template = env.get_template("report.html")

    # Prepare language chart data
    lang_labels = list(scan_result.languages.keys())
    lang_values = list(scan_result.languages.values())

    # Code composition
    code_lines = scan_result.total_lines - scan_result.total_blank - scan_result.total_comments
    composition = [
        {"label": "Code", "value": code_lines, "pct": round(code_lines / max(scan_result.total_lines, 1) * 100)},
        {"label": "Comments", "value": scan_result.total_comments, "pct": round(scan_result.total_comments / max(scan_result.total_lines, 1) * 100)},
        {"label": "Blank", "value": scan_result.total_blank, "pct": round(scan_result.total_blank / max(scan_result.total_lines, 1) * 100)},
    ]

    html = template.render(
        repo_path=repo_path,
        scan=scan_result,
        ai=ai_analysis,
        git=git_summary,
        naming=naming_conventions,
        hotspots=hotspots,
        deps=deps,
        lang_labels=json.dumps(lang_labels),
        lang_values=json.dumps(lang_values),
        composition=composition,
        top_files=scan_result.top_files_by_size[:8],
    )

    Path(output_path).write_text(html, encoding="utf-8")
    return output_path
