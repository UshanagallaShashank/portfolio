from pathlib import Path
from collections import defaultdict, Counter


def profile_git_repo(repo_path: str) -> dict:
    """Extract contributor style and activity patterns from git history."""
    try:
        import git
        repo = git.Repo(repo_path, search_parent_directories=True)
    except Exception:
        return {}

    commits = list(repo.iter_commits(max_count=200))
    if not commits:
        return {}

    contributor_stats = defaultdict(lambda: {"commits": 0, "lines_added": 0, "lines_deleted": 0})
    file_change_counts = Counter()
    message_words = []
    commit_times = []

    for commit in commits:
        author = commit.author.name or "Unknown"
        contributor_stats[author]["commits"] += 1
        commit_times.append(commit.authored_datetime.hour)

        words = commit.message.strip().split()
        if words:
            message_words.append(words[0].lower().rstrip(":").rstrip("("))

        try:
            for file_path, stats in commit.stats.files.items():
                file_change_counts[file_path] += 1
                contributor_stats[author]["lines_added"] += stats.get("insertions", 0)
                contributor_stats[author]["lines_deleted"] += stats.get("deletions", 0)
        except Exception:
            pass

    # Work hour pattern
    hour_counts = Counter(commit_times)
    peak_hour = hour_counts.most_common(1)[0][0] if hour_counts else 12
    if 6 <= peak_hour < 12:
        work_pattern = "morning coder (6am-12pm)"
    elif 12 <= peak_hour < 17:
        work_pattern = "afternoon coder (12pm-5pm)"
    elif 17 <= peak_hour < 22:
        work_pattern = "evening coder (5pm-10pm)"
    else:
        work_pattern = "night owl (10pm-6am)"

    # Message verb patterns
    verb_counts = Counter(message_words)
    top_verbs = [v for v, _ in verb_counts.most_common(10) if len(v) > 2]

    return {
        "commit_count": len(commits),
        "contributors": list(contributor_stats.keys()),
        "contributor_stats": {
            name: stats for name, stats in sorted(
                contributor_stats.items(),
                key=lambda x: x[1]["commits"],
                reverse=True
            )
        },
        "most_changed_files": [f for f, _ in file_change_counts.most_common(10)],
        "message_patterns": top_verbs[:8],
        "work_pattern": work_pattern,
        "peak_commit_hour": peak_hour,
    }


def detect_naming_conventions(file_metrics) -> dict:
    """Detect naming style from file paths."""
    snake_count = 0
    camel_count = 0
    kebab_count = 0

    for m in file_metrics:
        name = Path(m.path).stem
        if "_" in name:
            snake_count += 1
        elif "-" in name:
            kebab_count += 1
        elif name != name.lower() and name[0].islower():
            camel_count += 1

    total = snake_count + camel_count + kebab_count or 1
    dominant = max(
        [("snake_case", snake_count), ("camelCase", camel_count), ("kebab-case", kebab_count)],
        key=lambda x: x[1]
    )
    return {
        "dominant": dominant[0],
        "snake_case_pct": round(snake_count / total * 100),
        "camelCase_pct": round(camel_count / total * 100),
        "kebab_case_pct": round(kebab_count / total * 100),
    }
