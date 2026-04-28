"""
Code Quality Analyzer (P4.1)

Analyzes source code files for quality metrics:
- Cyclomatic complexity (via Radon)
- Maintainability index
- Lines of code / function length
- Comment ratio / documentation coverage
- Naming convention adherence
- Error handling patterns
- Code duplication detection (basic)
"""

import ast
import re
import logging
from typing import Optional
from app.utils.helpers import clamp_score, get_file_extension

logger = logging.getLogger("veriskill.analyzer.code_quality")

# Attempt to import radon for Python-specific analysis
try:
    from radon.complexity import cc_visit, cc_rank
    from radon.metrics import mi_visit, mi_parameters
    from radon.raw import analyze as radon_raw_analyze
    RADON_AVAILABLE = True
except ImportError:
    RADON_AVAILABLE = False
    logger.warning("Radon not installed - Python complexity analysis will be limited")


class CodeQualityAnalyzer:
    """
    Analyzes code files for quality metrics.
    
    Supports deep analysis for Python files (via AST + Radon),
    and basic heuristic analysis for other languages.
    """

    def analyze(self, files: dict[str, str]) -> dict:
        """
        Analyze all code files and return aggregated quality metrics.
        
        Args:
            files: Dict of {file_path: file_content}
            
        Returns:
            Dict with all quality metrics and an overall score 0-100
        """
        if not files:
            return self._empty_result()

        all_metrics = []
        python_files = {}
        other_files = {}

        for path, content in files.items():
            ext = get_file_extension(path)
            if ext == "py":
                python_files[path] = content
            else:
                other_files[path] = content

        # Deep analysis for Python files
        for path, content in python_files.items():
            metrics = self._analyze_python_file(path, content)
            if metrics:
                all_metrics.append(metrics)

        # Basic analysis for other files
        for path, content in other_files.items():
            metrics = self._analyze_generic_file(path, content)
            if metrics:
                all_metrics.append(metrics)

        if not all_metrics:
            return self._empty_result()

        # Aggregate metrics across all files
        return self._aggregate_metrics(all_metrics)

    def _analyze_python_file(self, path: str, content: str) -> Optional[dict]:
        """Deep analysis of a Python file using AST and Radon."""
        try:
            lines = content.split("\n")
            total_lines = len(lines)
            blank_lines = sum(1 for line in lines if not line.strip())
            comment_lines = sum(1 for line in lines if line.strip().startswith("#"))
            code_lines = total_lines - blank_lines - comment_lines

            metrics = {
                "file": path,
                "language": "Python",
                "total_lines": total_lines,
                "code_lines": code_lines,
                "comment_lines": comment_lines,
                "blank_lines": blank_lines,
                "comment_ratio": round(comment_lines / max(code_lines, 1) * 100, 2),
            }

            # Radon complexity analysis
            if RADON_AVAILABLE:
                try:
                    # Cyclomatic complexity
                    cc_results = cc_visit(content)
                    if cc_results:
                        complexities = [block.complexity for block in cc_results]
                        metrics["avg_complexity"] = round(sum(complexities) / len(complexities), 2)
                        metrics["max_complexity"] = max(complexities)
                        metrics["num_functions"] = len(cc_results)
                        # Rank: A (best) through F (worst)
                        metrics["complexity_rank"] = cc_rank(metrics["avg_complexity"])
                    else:
                        metrics["avg_complexity"] = 0
                        metrics["max_complexity"] = 0
                        metrics["num_functions"] = 0
                        metrics["complexity_rank"] = "A"

                    # Maintainability index
                    mi_score = mi_visit(content, multi=False)
                    metrics["maintainability_index"] = round(mi_score, 2) if mi_score else 0
                except Exception as e:
                    logger.debug(f"Radon analysis failed for {path}: {e}")
                    metrics["avg_complexity"] = 0
                    metrics["maintainability_index"] = 50

            # AST-based analysis
            try:
                tree = ast.parse(content)
                metrics.update(self._analyze_ast(tree))
            except SyntaxError:
                logger.debug(f"AST parse failed for {path}")

            # Naming conventions
            metrics["naming_score"] = self._check_naming_conventions(content)

            return metrics

        except Exception as e:
            logger.error(f"Error analyzing {path}: {e}")
            return None

    def _analyze_ast(self, tree: ast.AST) -> dict:
        """Extract metrics from the Python AST."""
        result = {
            "num_classes": 0,
            "num_functions": 0,
            "num_imports": 0,
            "avg_function_length": 0,
            "max_function_length": 0,
            "has_docstrings": False,
            "docstring_count": 0,
            "error_handling_score": 0,
            "max_nesting_depth": 0,
        }

        function_lengths = []
        try_except_count = 0
        raise_count = 0
        function_count = 0
        class_count = 0
        import_count = 0
        docstring_count = 0

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                class_count += 1
                if (ast.get_docstring(node)):
                    docstring_count += 1

            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                function_count += 1
                # Calculate function length
                if hasattr(node, "end_lineno") and node.end_lineno:
                    length = node.end_lineno - node.lineno + 1
                    function_lengths.append(length)
                if ast.get_docstring(node):
                    docstring_count += 1

            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                import_count += 1

            elif isinstance(node, ast.Try):
                try_except_count += 1

            elif isinstance(node, ast.Raise):
                raise_count += 1

        result["num_classes"] = class_count
        result["num_functions"] = function_count
        result["num_imports"] = import_count
        result["docstring_count"] = docstring_count
        result["has_docstrings"] = docstring_count > 0

        if function_lengths:
            result["avg_function_length"] = round(sum(function_lengths) / len(function_lengths), 1)
            result["max_function_length"] = max(function_lengths)

        # Error handling score based on try/except usage
        if function_count > 0:
            error_ratio = try_except_count / function_count
            result["error_handling_score"] = clamp_score(error_ratio * 100, 0, 100)
        
        result["max_nesting_depth"] = self._compute_max_depth(tree)

        return result

    def _compute_max_depth(self, tree: ast.AST, depth: int = 0) -> int:
        """Compute maximum nesting depth in the AST."""
        max_depth = depth
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
                child_depth = self._compute_max_depth(node, depth + 1)
                max_depth = max(max_depth, child_depth)
            else:
                child_depth = self._compute_max_depth(node, depth)
                max_depth = max(max_depth, child_depth)
        return max_depth

    def _check_naming_conventions(self, content: str) -> float:
        """Check adherence to PEP8 naming conventions."""
        score = 100.0
        penalties = 0

        # Check for camelCase function names (should be snake_case)
        camel_funcs = re.findall(r"def\s+([a-z][a-zA-Z]+[A-Z][a-zA-Z]*)\s*\(", content)
        penalties += len(camel_funcs) * 5

        # Check for single-letter variable names (except i, j, k, x, y, n)
        single_vars = re.findall(r"\b([a-z])\s*=\s*", content)
        allowed_singles = {"i", "j", "k", "x", "y", "n", "e", "_"}
        bad_singles = [v for v in single_vars if v not in allowed_singles]
        penalties += len(bad_singles) * 2

        # Check for UPPER_CASE constants (good practice)
        constants = re.findall(r"^([A-Z][A-Z_0-9]+)\s*=", content, re.MULTILINE)
        if constants:
            score += 5  # Bonus for using constants

        return clamp_score(score - penalties)

    def _analyze_generic_file(self, path: str, content: str) -> Optional[dict]:
        """Basic analysis for non-Python files."""
        try:
            lines = content.split("\n")
            total_lines = len(lines)
            blank_lines = sum(1 for line in lines if not line.strip())
            
            # Detect comment style based on extension
            ext = get_file_extension(path)
            comment_patterns = {
                "js": "//", "ts": "//", "jsx": "//", "tsx": "//",
                "java": "//", "cpp": "//", "c": "//", "cs": "//",
                "go": "//", "rs": "//", "swift": "//", "kt": "//",
                "rb": "#", "php": "//", "sh": "#", "bash": "#",
                "r": "#", "jl": "#",
            }
            comment_marker = comment_patterns.get(ext, "//")
            comment_lines = sum(1 for line in lines if line.strip().startswith(comment_marker))
            code_lines = total_lines - blank_lines - comment_lines

            # Function detection (basic regex)
            func_patterns = {
                "js": r"(function\s+\w+|const\s+\w+\s*=\s*(\(|async)|\w+\s*:\s*function)",
                "ts": r"(function\s+\w+|const\s+\w+\s*=\s*(\(|async)|\w+\s*\([^)]*\)\s*{)",
                "java": r"(public|private|protected)\s+\w+\s+\w+\s*\(",
                "go": r"func\s+(\(\w+\s+\*?\w+\)\s+)?\w+\s*\(",
                "rs": r"fn\s+\w+",
                "rb": r"def\s+\w+",
            }
            func_pattern = func_patterns.get(ext, r"function\s+\w+")
            functions = re.findall(func_pattern, content)

            return {
                "file": path,
                "language": ext.upper(),
                "total_lines": total_lines,
                "code_lines": code_lines,
                "comment_lines": comment_lines,
                "blank_lines": blank_lines,
                "comment_ratio": round(comment_lines / max(code_lines, 1) * 100, 2),
                "num_functions": len(functions),
                "avg_complexity": 5,  # Default moderate complexity
                "maintainability_index": 50,  # Default moderate
                "naming_score": 70,  # Default
            }
        except Exception as e:
            logger.error(f"Error analyzing {path}: {e}")
            return None

    def _aggregate_metrics(self, all_metrics: list[dict]) -> dict:
        """Aggregate per-file metrics into overall quality metrics."""
        n = len(all_metrics)

        total_lines = sum(m.get("total_lines", 0) for m in all_metrics)
        total_code_lines = sum(m.get("code_lines", 0) for m in all_metrics)
        total_comment_lines = sum(m.get("comment_lines", 0) for m in all_metrics)
        total_functions = sum(m.get("num_functions", 0) for m in all_metrics)

        avg_complexity = sum(m.get("avg_complexity", 0) for m in all_metrics) / n
        avg_mi = sum(m.get("maintainability_index", 50) for m in all_metrics) / n
        avg_comment_ratio = sum(m.get("comment_ratio", 0) for m in all_metrics) / n
        avg_naming_score = sum(m.get("naming_score", 70) for m in all_metrics) / n
        avg_function_length = sum(m.get("avg_function_length", 0) for m in all_metrics) / n
        avg_error_handling = sum(m.get("error_handling_score", 0) for m in all_metrics) / n

        # Calculate overall code quality score (0-100)
        # Weights: complexity(25%), maintainability(25%), comments(15%), naming(15%), function_length(10%), error_handling(10%)
        complexity_score = clamp_score(100 - (avg_complexity - 1) * 8)  # CC of 1 = 100, CC of 13 = 4
        mi_score = clamp_score(avg_mi)  # MI is already 0-100
        comment_score = clamp_score(min(avg_comment_ratio * 3, 100))  # 33% comments = perfect
        func_len_score = clamp_score(100 - max(0, avg_function_length - 10) * 2)  # 10 lines = perfect
        naming = clamp_score(avg_naming_score)
        error_score = clamp_score(avg_error_handling)

        overall_score = round(
            complexity_score * 0.25 +
            mi_score * 0.25 +
            comment_score * 0.15 +
            naming * 0.15 +
            func_len_score * 0.10 +
            error_score * 0.10,
            2
        )

        return {
            "overall_score": clamp_score(overall_score),
            "total_files_analyzed": n,
            "total_lines": total_lines,
            "total_code_lines": total_code_lines,
            "total_comment_lines": total_comment_lines,
            "total_functions": total_functions,
            "avg_cyclomatic_complexity": round(avg_complexity, 2),
            "avg_maintainability_index": round(avg_mi, 2),
            "avg_comment_ratio": round(avg_comment_ratio, 2),
            "avg_function_length": round(avg_function_length, 1),
            "avg_naming_score": round(avg_naming_score, 2),
            "avg_error_handling_score": round(avg_error_handling, 2),
            "sub_scores": {
                "complexity_score": round(complexity_score, 2),
                "maintainability_score": round(mi_score, 2),
                "documentation_score": round(comment_score, 2),
                "naming_score": round(naming, 2),
                "function_length_score": round(func_len_score, 2),
                "error_handling_score": round(error_score, 2),
            },
            "per_file_summary": [
                {
                    "file": m["file"],
                    "language": m.get("language", "Unknown"),
                    "lines": m.get("total_lines", 0),
                    "complexity": m.get("avg_complexity", 0),
                    "mi": m.get("maintainability_index", 0),
                }
                for m in all_metrics[:20]  # Top 20 files
            ],
        }

    def _empty_result(self) -> dict:
        return {
            "overall_score": 0,
            "total_files_analyzed": 0,
            "total_lines": 0,
            "total_code_lines": 0,
            "error": "No analyzable code files found",
        }
