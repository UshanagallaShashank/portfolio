import ast
import os
from pathlib import Path
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class FileMetrics:
    path: str
    language: str
    lines: int
    blank_lines: int
    comment_lines: int
    functions: int
    classes: int
    imports: list[str]
    avg_function_length: float
    max_function_length: int
    complexity_score: int  # Rough cyclomatic complexity proxy


@dataclass
class ScanResult:
    total_files: int = 0
    total_lines: int = 0
    total_blank: int = 0
    total_comments: int = 0
    languages: dict = field(default_factory=dict)
    file_metrics: list[FileMetrics] = field(default_factory=list)
    all_imports: list[str] = field(default_factory=list)
    top_files_by_size: list[str] = field(default_factory=list)
    largest_functions: list[dict] = field(default_factory=list)
    dependency_graph: dict = field(default_factory=dict)


LANG_MAP = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
    ".jsx": "React JSX", ".tsx": "React TSX", ".java": "Java",
    ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".php": "PHP",
    ".cs": "C#", ".cpp": "C++", ".c": "C", ".swift": "Swift",
    ".kt": "Kotlin", ".html": "HTML", ".css": "CSS",
    ".scss": "SCSS", ".sql": "SQL", ".sh": "Shell",
}

IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", ".next", ".nuxt", "target", "vendor",
    "coverage", ".pytest_cache", ".mypy_cache",
}


def _count_lines_generic(content: str):
    lines = content.splitlines()
    blank = sum(1 for l in lines if not l.strip())
    comment = sum(1 for l in lines if l.strip().startswith(("#", "//", "/*", "*", "<!--")))
    return len(lines), blank, comment


def _analyze_python_file(path: str, content: str) -> FileMetrics:
    total, blank, comments = _count_lines_generic(content)
    imports = []
    functions = 0
    classes = 0
    function_lengths = []
    complexity = 0

    try:
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module.split(".")[0])
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name.split(".")[0])
            elif isinstance(node, ast.FunctionDef):
                functions += 1
                end_line = getattr(node, "end_lineno", node.lineno + 10)
                function_lengths.append(end_line - node.lineno)
            elif isinstance(node, ast.ClassDef):
                classes += 1
            elif isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.ExceptHandler)):
                complexity += 1
    except SyntaxError:
        pass

    avg_fn = sum(function_lengths) / len(function_lengths) if function_lengths else 0
    max_fn = max(function_lengths) if function_lengths else 0

    return FileMetrics(
        path=path, language="Python", lines=total, blank_lines=blank,
        comment_lines=comments, functions=functions, classes=classes,
        imports=list(set(imports)), avg_function_length=avg_fn,
        max_function_length=max_fn, complexity_score=complexity
    )


def _analyze_generic_file(path: str, content: str, language: str) -> FileMetrics:
    total, blank, comments = _count_lines_generic(content)
    # Very rough function counting for JS/TS
    functions = content.count("function ") + content.count("=> {") + content.count("def ")
    classes = content.count("class ")
    return FileMetrics(
        path=path, language=language, lines=total, blank_lines=blank,
        comment_lines=comments, functions=functions, classes=classes,
        imports=[], avg_function_length=0, max_function_length=0, complexity_score=0
    )


def scan_directory(root_path: str, max_files: int = 200) -> ScanResult:
    result = ScanResult()
    lang_counts: dict[str, int] = defaultdict(int)
    file_sizes: list[tuple[int, str]] = []

    root = Path(root_path)
    files_processed = 0

    for file_path in root.rglob("*"):
        if files_processed >= max_files:
            break
        if file_path.is_dir():
            continue
        if any(part in IGNORE_DIRS for part in file_path.parts):
            continue

        suffix = file_path.suffix.lower()
        language = LANG_MAP.get(suffix)
        if not language:
            continue

        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        rel_path = str(file_path.relative_to(root))

        if language == "Python":
            metrics = _analyze_python_file(rel_path, content)
        else:
            metrics = _analyze_generic_file(rel_path, content, language)

        result.file_metrics.append(metrics)
        result.total_files += 1
        result.total_lines += metrics.lines
        result.total_blank += metrics.blank_lines
        result.total_comments += metrics.comment_lines
        result.all_imports.extend(metrics.imports)
        lang_counts[language] += 1
        file_sizes.append((metrics.lines, rel_path))
        files_processed += 1

    result.languages = dict(lang_counts)
    file_sizes.sort(reverse=True)
    result.top_files_by_size = [p for _, p in file_sizes[:10]]

    return result


def get_complexity_hotspots(result: ScanResult, top_n: int = 10) -> list[dict]:
    scored = [
        {
            "file": m.path,
            "language": m.language,
            "lines": m.lines,
            "functions": m.functions,
            "complexity": m.complexity_score,
            "max_fn_length": m.max_function_length,
            "score": m.complexity_score + m.lines // 50 + m.max_function_length // 10
        }
        for m in result.file_metrics
        if m.lines > 20
    ]
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_n]


def get_dependency_summary(result: ScanResult) -> dict:
    from collections import Counter
    count = Counter(result.all_imports)
    return dict(count.most_common(20))
