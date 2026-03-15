#!/usr/bin/env python3
"""
code-dna-analyzer — AI-powered codebase DNA profiler

Usage:
    python cli.py analyze ./my-project
    python cli.py analyze /path/to/repo --output report.html
    python cli.py analyze . --no-git
"""

import os
import sys
from pathlib import Path
import click
from dotenv import load_dotenv

load_dotenv()


@click.group()
def cli():
    """🧬 Code DNA Analyzer — AI-powered codebase profiling"""
    pass


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--output", "-o", default="dna_report.html", help="Output HTML report path")
@click.option("--no-git", is_flag=True, default=False, help="Skip git history analysis")
@click.option("--max-files", default=200, help="Max files to scan (default: 200)")
@click.option("--open", "open_report", is_flag=True, default=False, help="Open report in browser after generation")
def analyze(path: str, output: str, no_git: bool, max_files: int, open_report: bool):
    """Analyze a codebase and generate an AI-powered DNA report."""
    import anthropic
    from analyzer.code_scanner import scan_directory, get_complexity_hotspots, get_dependency_summary
    from analyzer.pattern_detector import analyze_with_ai, get_sample_files
    from analyzer.style_profiler import profile_git_repo, detect_naming_conventions
    from analyzer.report_generator import generate_html_report

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        click.echo("❌ Error: ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.", err=True)
        sys.exit(1)

    repo_path = str(Path(path).resolve())
    click.echo(f"\n🧬 Code DNA Analyzer")
    click.echo(f"   Repo: {repo_path}")
    click.echo(f"   Output: {output}\n")

    # Step 1: Scan files
    click.echo("📂 Scanning files...")
    scan_result = scan_directory(repo_path, max_files=max_files)
    click.echo(f"   Found {scan_result.total_files} files, {scan_result.total_lines:,} lines across {len(scan_result.languages)} languages")

    if not scan_result.file_metrics:
        click.echo("❌ No supported code files found.", err=True)
        sys.exit(1)

    # Step 2: Git analysis
    git_summary = {}
    if not no_git:
        click.echo("📊 Analyzing git history...")
        git_summary = profile_git_repo(repo_path)
        if git_summary:
            click.echo(f"   {git_summary.get('commit_count', 0)} commits, {len(git_summary.get('contributors', []))} contributors")
        else:
            click.echo("   (no git repo found or no commits)")

    # Step 3: Naming conventions
    naming = detect_naming_conventions(scan_result.file_metrics)

    # Step 4: Sample files for AI
    click.echo("🤖 Running AI analysis (this may take 15-30 seconds)...")
    client = anthropic.Anthropic(api_key=api_key)
    sample_files = get_sample_files(scan_result, repo_path, n=5)

    ai_analysis = analyze_with_ai(client, repo_path, scan_result, git_summary, sample_files)
    click.echo(f"   Architecture: {ai_analysis.get('architecture_style', 'unknown')}")
    click.echo(f"   Tech Debt Score: {ai_analysis.get('tech_debt_score', '?')}/10")
    click.echo(f"   Patterns: {', '.join(ai_analysis.get('design_patterns', []))}")

    # Step 5: Generate report
    click.echo("📝 Generating HTML report...")
    hotspots = get_complexity_hotspots(scan_result)
    deps = get_dependency_summary(scan_result)

    report_path = generate_html_report(
        repo_path=repo_path,
        scan_result=scan_result,
        ai_analysis=ai_analysis,
        git_summary=git_summary,
        naming_conventions=naming,
        output_path=output,
        hotspots=hotspots,
        deps=deps,
    )

    click.echo(f"\n✅ Report generated: {report_path}")

    if open_report:
        import webbrowser
        webbrowser.open(f"file://{Path(report_path).resolve()}")
        click.echo("   Opened in browser.")

    click.echo()


if __name__ == "__main__":
    cli()
