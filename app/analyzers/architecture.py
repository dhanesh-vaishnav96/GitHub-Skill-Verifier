"""
Architecture Analyzer (P4.2)

Evaluates project structure and design quality:
- Directory hierarchy and organization
- Separation of concerns
- Design pattern detection
- Dependency management
- Modularity scoring
- Configuration management
"""

import re
import logging
from collections import Counter, defaultdict
from typing import Optional
from app.utils.helpers import clamp_score, get_file_extension

logger = logging.getLogger("veriskill.analyzer.architecture")


class ArchitectureAnalyzer:
    """Analyzes project architecture and structure quality."""

    # Common well-structured directory names
    GOOD_DIRECTORIES = {
        "src", "lib", "app", "core", "api", "models", "views", "controllers",
        "services", "utils", "helpers", "config", "tests", "test", "docs",
        "static", "templates", "public", "assets", "components", "routes",
        "middleware", "schemas", "migrations", "scripts", "data",
        "repositories", "interfaces", "types", "constants", "hooks",
    }

    # Config file indicators
    CONFIG_FILES = {
        "package.json", "requirements.txt", "setup.py", "pyproject.toml",
        "Makefile", "Dockerfile", "docker-compose.yml", ".env.example",
        "tsconfig.json", "webpack.config.js", "vite.config.js",
        ".eslintrc", ".prettierrc", "Cargo.toml", "go.mod", "pom.xml",
        "build.gradle", "Gemfile", "composer.json",
    }

    # Design pattern indicators in code
    PATTERN_INDICATORS = {
        "singleton": [r"_instance\s*=\s*None", r"getInstance", r"__new__\s*\("],
        "factory": [r"create_\w+", r"Factory", r"build_\w+"],
        "observer": [r"on_\w+", r"addEventListener", r"subscribe", r"emit"],
        "strategy": [r"Strategy", r"set_strategy", r"policy"],
        "decorator": [r"@\w+", r"Decorator", r"wrapper"],
        "repository": [r"Repository", r"_repo", r"dao"],
        "mvc": [r"Controller", r"View", r"Model"],
        "dependency_injection": [r"Depends\(", r"inject", r"@inject"],
    }

    def analyze(self, file_tree: list[dict], files: dict[str, str], repo_meta: dict) -> dict:
        """
        Analyze the project architecture.
        
        Args:
            file_tree: List of {path, type, size} dicts from GitHub
            files: Dict of {path: content} for code files
            repo_meta: Repository metadata
            
        Returns:
            Dict with architecture metrics and overall score (0-100)
        """
        if not file_tree:
            return {"overall_score": 0, "error": "No file tree available"}

        structure_score = self._analyze_structure(file_tree)
        pattern_score = self._detect_patterns(files)
        dependency_score = self._analyze_dependencies(file_tree, files)
        modularity_score = self._analyze_modularity(file_tree, files)
        config_score = self._analyze_config_management(file_tree)

        # Weighted overall: structure(25%), patterns(25%), dependencies(20%), modularity(20%), config(10%)
        overall = round(
            structure_score * 0.25 +
            pattern_score * 0.25 +
            dependency_score * 0.20 +
            modularity_score * 0.20 +
            config_score * 0.10,
            2
        )

        return {
            "overall_score": clamp_score(overall),
            "structure_score": round(structure_score, 2),
            "pattern_score": round(pattern_score, 2),
            "dependency_score": round(dependency_score, 2),
            "modularity_score": round(modularity_score, 2),
            "config_score": round(config_score, 2),
            "details": {
                "structure": self._get_structure_details(file_tree),
                "patterns_detected": self._list_detected_patterns(files),
                "config_files_found": self._list_config_files(file_tree),
                "directory_depth": self._max_depth(file_tree),
                "total_directories": sum(1 for f in file_tree if f["type"] == "tree"),
                "total_files": sum(1 for f in file_tree if f["type"] == "blob"),
            },
        }

    def _analyze_structure(self, file_tree: list[dict]) -> float:
        """Score the project directory structure."""
        score = 50.0  # Start at baseline

        directories = set()
        for item in file_tree:
            if item["type"] == "tree":
                directories.add(item["path"].split("/")[0])
            elif "/" in item["path"]:
                directories.add(item["path"].split("/")[0])

        # Bonus for well-named top-level directories
        good_dirs = directories & self.GOOD_DIRECTORIES
        score += len(good_dirs) * 5

        # Penalty for too flat structure (everything in root)
        root_files = sum(1 for f in file_tree if f["type"] == "blob" and "/" not in f["path"])
        total_files = sum(1 for f in file_tree if f["type"] == "blob")
        if total_files > 5 and root_files / max(total_files, 1) > 0.7:
            score -= 15  # Too many files in root

        # Bonus for reasonable depth (2-4 levels)
        max_depth = self._max_depth(file_tree)
        if 2 <= max_depth <= 5:
            score += 10
        elif max_depth > 8:
            score -= 10  # Too deep

        # Bonus for having tests
        has_tests = any(
            "test" in f["path"].lower() or "spec" in f["path"].lower()
            for f in file_tree if f["type"] == "blob"
        )
        if has_tests:
            score += 10

        # Bonus for having docs
        has_docs = any(
            f["path"].lower() in ("readme.md", "readme.rst", "docs/", "documentation/")
            or f["path"].lower().startswith("docs/")
            for f in file_tree
        )
        if has_docs:
            score += 5

        return clamp_score(score)

    def _detect_patterns(self, files: dict[str, str]) -> float:
        """Detect design patterns in the codebase."""
        score = 40.0  # Baseline
        all_content = "\n".join(files.values())

        patterns_found = []
        for pattern_name, indicators in self.PATTERN_INDICATORS.items():
            for regex in indicators:
                if re.search(regex, all_content):
                    patterns_found.append(pattern_name)
                    break

        # Each pattern found adds to the score
        unique_patterns = set(patterns_found)
        score += len(unique_patterns) * 8

        return clamp_score(score)

    def _analyze_dependencies(self, file_tree: list[dict], files: dict[str, str]) -> float:
        """Analyze dependency management quality."""
        score = 50.0

        file_names = {f["path"].split("/")[-1] for f in file_tree if f["type"] == "blob"}

        # Check for dependency management files
        dep_files = {
            "requirements.txt", "Pipfile", "pyproject.toml", "setup.py",
            "package.json", "Cargo.toml", "go.mod", "pom.xml",
            "build.gradle", "Gemfile", "composer.json",
        }
        found_dep_files = file_names & dep_files
        if found_dep_files:
            score += 15

        # Check for lock files (pinned dependencies)
        lock_files = {
            "Pipfile.lock", "poetry.lock", "package-lock.json", "yarn.lock",
            "Cargo.lock", "go.sum", "Gemfile.lock", "composer.lock",
        }
        if file_names & lock_files:
            score += 10

        # Check for circular imports (Python files only)
        python_imports = self._extract_python_imports(files)
        has_circular = self._detect_circular_deps(python_imports)
        if has_circular:
            score -= 20

        return clamp_score(score)

    def _analyze_modularity(self, file_tree: list[dict], files: dict[str, str]) -> float:
        """Assess code modularity and separation of concerns."""
        score = 50.0

        # Check for __init__.py files (Python packages)
        init_files = sum(1 for f in file_tree if f["path"].endswith("__init__.py"))
        if init_files > 0:
            score += min(init_files * 3, 15)

        # Check average file size (prefer smaller, focused files)
        file_sizes = [len(content.split("\n")) for content in files.values()]
        if file_sizes:
            avg_size = sum(file_sizes) / len(file_sizes)
            if avg_size < 200:
                score += 15  # Well-decomposed
            elif avg_size < 500:
                score += 5
            else:
                score -= 10  # Files too large

        # Check for separation by checking directory diversity
        directories = set()
        for path in files.keys():
            if "/" in path:
                directories.add(path.rsplit("/", 1)[0])
        if len(directories) >= 3:
            score += 10

        return clamp_score(score)

    def _analyze_config_management(self, file_tree: list[dict]) -> float:
        """Assess configuration management practices."""
        score = 40.0
        file_paths = {f["path"] for f in file_tree}
        file_names = {f["path"].split("/")[-1] for f in file_tree if f["type"] == "blob"}

        # Config files present
        found_configs = file_names & self.CONFIG_FILES
        score += len(found_configs) * 5

        # .gitignore present
        if ".gitignore" in file_names:
            score += 10

        # .env.example present (not .env itself — good practice)
        if ".env.example" in file_names or ".env.sample" in file_names:
            score += 10

        # README present
        readme_files = {"README.md", "README.rst", "README.txt", "readme.md"}
        if file_names & readme_files:
            score += 10

        # LICENSE present
        license_files = {"LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE"}
        if file_names & license_files:
            score += 5

        return clamp_score(score)

    def _extract_python_imports(self, files: dict[str, str]) -> dict[str, set]:
        """Extract import relationships from Python files."""
        imports = defaultdict(set)
        for path, content in files.items():
            if not path.endswith(".py"):
                continue
            module = path.replace("/", ".").replace(".py", "")
            for line in content.split("\n"):
                line = line.strip()
                if line.startswith("from ") and " import " in line:
                    imported = line.split("from ")[1].split(" import")[0].strip()
                    imports[module].add(imported)
                elif line.startswith("import "):
                    imported = line.split("import ")[1].split(",")[0].strip().split(" as ")[0]
                    imports[module].add(imported)
        return imports

    def _detect_circular_deps(self, imports: dict[str, set]) -> bool:
        """Simple circular dependency detection."""
        for module, deps in imports.items():
            for dep in deps:
                if dep in imports and module in imports.get(dep, set()):
                    return True
        return False

    def _max_depth(self, file_tree: list[dict]) -> int:
        """Calculate maximum directory depth."""
        if not file_tree:
            return 0
        return max(f["path"].count("/") for f in file_tree)

    def _get_structure_details(self, file_tree: list[dict]) -> dict:
        """Get summary of directory structure."""
        top_dirs = set()
        for item in file_tree:
            parts = item["path"].split("/")
            if len(parts) > 1:
                top_dirs.add(parts[0])
        return {
            "top_level_directories": sorted(top_dirs),
            "max_depth": self._max_depth(file_tree),
        }

    def _list_detected_patterns(self, files: dict[str, str]) -> list[str]:
        """List all detected design patterns."""
        all_content = "\n".join(files.values())
        found = []
        for name, indicators in self.PATTERN_INDICATORS.items():
            for regex in indicators:
                if re.search(regex, all_content):
                    found.append(name)
                    break
        return found

    def _list_config_files(self, file_tree: list[dict]) -> list[str]:
        """List config files found in the project."""
        file_names = {f["path"].split("/")[-1] for f in file_tree if f["type"] == "blob"}
        return sorted(file_names & self.CONFIG_FILES)
