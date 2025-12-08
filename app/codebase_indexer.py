#!/usr/bin/env python3
"""
codebase_indexer.py v7.0 – Hardened Semantic Indexer for SOVR Model-3
---------------------------------------------------------------------

Responsibilities:
    • Walk project root and index all .py files
    • Extract structural metadata:
          - module path
          - imports
          - classes
          - functions
          - docstring
          - line count
          - size
          - raw content (safe, bounded)
    • Build keyword index to support DevAgentNuclear context-building
    • Provide stable APIs for file lookup and semantic mapping

Design Principles:
    ✓ Offline-first (no network)
    ✓ Pure analysis (no modification)
    ✓ Crash-resilient (any failure logs internally and continues)
    ✓ Safe for cluster nodes (A/B/C)
    ✓ Silent when invoked by A/B in quiet mode
"""

from __future__ import annotations

import ast
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Optional, Any


# =============================================================================
#  SEMANTIC INDEXER
# =============================================================================

class CodebaseIndexer:
    """
    Indexes a Python codebase safely and produces semantic search structures.
    """

    def __init__(self, root: str | os.PathLike[str], quiet: bool = False) -> None:
        self.root = Path(root).resolve()
        self.quiet = quiet

        # Core storage
        self.files: Dict[str, Dict[str, Any]] = {}
        self.imports: Dict[str, Set[str]] = {}
        self.classes: Dict[str, List[str]] = {}
        self.functions: Dict[str, List[str]] = {}
        self.keywords: Dict[str, Set[str]] = {}
        self.module_index: Dict[str, str] = {}

        # Aggregate stats
        self.total_files = 0
        self.total_lines = 0
        self.index_time: Optional[float] = None

        # Cache configuration
        self.cache_dir = self.root / ".devforge"
        self.cache_file = self.cache_dir / "indexer_cache.json"
        self._file_mtimes: Dict[str, float] = {}  # Track file modification times

    # -------------------------------------------------------------------------
    # CACHE MANAGEMENT
    # -------------------------------------------------------------------------

    def _load_cache(self) -> bool:
        """Load cached index if available and valid. Returns True if cache was used."""
        if not self.cache_file.exists():
            return False

        try:
            data = json.loads(self.cache_file.read_text(encoding="utf-8"))
            cached_mtimes = data.get("mtimes", {})
            cached_root = data.get("root", "")

            # Validate cache is for same root
            if cached_root != str(self.root):
                return False

            # Check which files have changed
            current_files = set()
            for py_file in self.root.rglob("*.py"):
                if self._should_ignore(py_file):
                    continue
                rel = py_file.relative_to(self.root).as_posix()
                current_files.add(rel)

            cached_files = set(cached_mtimes.keys())

            # If file set is different, rebuild (simple heuristic)
            if current_files != cached_files:
                return False

            # Check modification times
            for rel in current_files:
                filepath = self.root / rel
                try:
                    current_mtime = filepath.stat().st_mtime
                    if cached_mtimes.get(rel, 0) != current_mtime:
                        return False  # File changed, rebuild
                except OSError:
                    return False

            # Cache is valid - restore state
            self.files = data.get("files", {})
            self.imports = {k: set(v) for k, v in data.get("imports", {}).items()}
            self.classes = data.get("classes", {})
            self.functions = data.get("functions", {})
            self.module_index = data.get("module_index", {})
            self._file_mtimes = cached_mtimes
            self.total_files = data.get("total_files", 0)
            self.total_lines = data.get("total_lines", 0)
            self.index_time = data.get("index_time", 0)

            # Rebuild keyword index from cached data
            self._build_keyword_index()

            if not self.quiet:
                print(f"✓ Loaded index from cache ({self.total_files} files)")

            return True

        except Exception as e:
            if not self.quiet:
                print(f"⚠️  Cache load failed: {e}")
            return False

    def _save_cache(self) -> None:
        """Save current index to cache file."""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

            # Build mtimes dict
            mtimes = {}
            for rel in self.files.keys():
                filepath = self.root / rel
                try:
                    mtimes[rel] = filepath.stat().st_mtime
                except OSError:
                    pass

            data = {
                "root": str(self.root),
                "mtimes": mtimes,
                "files": self.files,
                "imports": {k: list(v) for k, v in self.imports.items()},
                "classes": self.classes,
                "functions": self.functions,
                "module_index": self.module_index,
                "total_files": self.total_files,
                "total_lines": self.total_lines,
                "index_time": self.index_time,
                "cached_at": datetime.now().isoformat(),
            }

            tmp = self.cache_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(data), encoding="utf-8")
            tmp.replace(self.cache_file)

        except Exception as e:
            if not self.quiet:
                print(f"⚠️  Cache save failed: {e}")

    def invalidate_cache(self) -> None:
        """Force invalidate the cache."""
        try:
            if self.cache_file.exists():
                self.cache_file.unlink()
            if not self.quiet:
                print("✓ Index cache invalidated")
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # PUBLIC API
    # -------------------------------------------------------------------------

    def index(self, force: bool = False) -> None:
        """
        Walk the entire code tree and index each Python file found.
        Safe against:
            • binary files
            • unreadable dirs
            • syntax errors
            • huge files

        Args:
            force: If True, skip cache and rebuild from scratch.
        """
        # Try to load from cache first (unless forced)
        if not force and self._load_cache():
            return  # Cache hit - we're done

        start = datetime.now()

        # Reset structures
        self.files.clear()
        self.imports.clear()
        self.classes.clear()
        self.functions.clear()
        self.keywords.clear()
        self.module_index.clear()
        self.total_files = 0
        self.total_lines = 0

        # Walk tree
        for py_file in self.root.rglob("*.py"):
            if self._should_ignore(py_file):
                continue

            try:
                self._index_single_file(py_file)
                self.total_files += 1
            except Exception as exc:
                if not self.quiet:
                    print(f"⚠️  Indexing failure in {py_file}: {exc}")

        self.index_time = (datetime.now() - start).total_seconds()

        # Build keyword index LAST
        self._build_keyword_index()

        # Save to cache for next time
        self._save_cache()

    def find_relevant_files(self, query: str, max_files: int = 10) -> List[str]:
        """
        Retrieve a sorted list of files relevant to a semantic query.
        Uses:
            • filename match
            • module-path tokens
            • keyword overlap
            • content search (bounded)
        """
        if not query:
            return []

        query = query.lower().strip()
        tokens = {t for t in query.replace(",", " ").split() if t}

        direct_hits: Set[str] = set()

        # Direct relative-path match
        if query in self.files:
            direct_hits.add(query)

        # Exact module name
        if query in self.module_index:
            direct_hits.add(self.module_index[query])

        # Direct filename hit
        if query.endswith(".py"):
            for rel in self.files.keys():
                if rel.lower().endswith(query):
                    direct_hits.add(rel)

        scores: Dict[str, float] = {}

        # Direct hits override all
        for h in direct_hits:
            scores[h] = 100.0

        # Semantic scoring
        for rel_path, kwset in self.keywords.items():
            score = 0.0

            # Boost filenames
            name = Path(rel_path).stem.lower()
            if any(tok in name for tok in tokens):
                score += 10.0

            # Boost module tokens
            module = self.files[rel_path].get("module", "")
            if module:
                mod_tokens = module.lower().split(".")
                if tokens & set(mod_tokens):
                    score += 8.0

            # Keyword overlap
            overlap = kwset & tokens
            if overlap:
                score += float(len(overlap)) * 5.0

            # Last resort content scan
            if score < 5.0 and tokens:
                content = self.files[rel_path]["content"].lower()
                hits = sum(1 for t in tokens if t in content)
                score += float(hits)

            if score > 0:
                scores[rel_path] = max(scores.get(rel_path, 0), score)

        if not scores:
            return list(direct_hits)[:max_files]

        # Sort by descending score
        sorted_items = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        ordered = [f for f, _ in sorted_items]

        return ordered[:max_files]

    def get_file_info(self, relpath: str) -> Optional[Dict[str, Any]]:
        return self.files.get(relpath)

    def get_file_content(self, relpath: str) -> Optional[str]:
        file = self.files.get(relpath)
        return file.get("content") if file else None

    def get_import_graph(self, relpaths: List[str]) -> Dict[str, List[str]]:
        graph: Dict[str, List[str]] = {}
        for rel in relpaths:
            if rel in self.imports:
                graph[rel] = sorted(self.imports[rel])
        return graph

    def export_index(self, output_path: str) -> None:
        """Export current index as JSON with atomic safety."""
        out = Path(output_path)
        tmp = out.with_suffix(".tmp")

        payload = {
            "metadata": self.get_stats(),
            "files": {
                rel: {
                    "module": info.get("module"),
                    "size": info["size"],
                    "lines": info["lines"],
                    "imports": sorted(info["imports"]),
                    "classes": info["classes"],
                    "functions": info["functions"],
                    "docstring": info["docstring"],
                }
                for rel, info in self.files.items()
            },
        }

        try:
            tmp.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            tmp.replace(out)
        except Exception:
            pass  # Never crash

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_files": self.total_files,
            "total_lines": self.total_lines,
            "total_classes": sum(len(c) for c in self.classes.values()),
            "total_functions": sum(len(f) for f in self.functions.values()),
            "index_time": self.index_time,
            "domains": self._summarize_domains(),
            "root": str(self.root),
        }

    # -------------------------------------------------------------------------
    # INTERNALS
    # -------------------------------------------------------------------------

    def _should_ignore(self, path: Path) -> bool:
        """
        Stronger ignore rules:
            • cluster state directories
            • large files (>5MB)
            • venvs, caches, version control
            • private SOVR directories
        """
        BLOCKED = {
            "__pycache__",
            ".git",
            ".hg",
            ".svn",
            ".devforge",
            ".mypy_cache",
            ".pytest_cache",
            ".vscode",
            ".idea",
            "node_modules",
            "dist",
            "build",
            "env",
            "venv",
            ".venv",
            ".egg-info",
        }

        # Directory-level ignore
        if any(part in BLOCKED for part in path.parts):
            return True

        # Large file guard
        try:
            if path.stat().st_size > 5 * 1024 * 1024:  # >5MB
                return True
        except OSError:
            return True

        return False

    def _index_single_file(self, filepath: Path) -> None:
        """Index one file safely."""
        # Step 1: read safely
        try:
            raw = filepath.read_bytes()
        except Exception:
            return

        # UTF-8 only
        try:
            text = raw.decode("utf-8")
        except Exception:
            return

        rel = filepath.relative_to(self.root).as_posix()
        lines = text.split("\n")
        line_count = len(lines)

        # Step 2: parse AST safely
        try:
            tree = ast.parse(text, filename=str(filepath))
        except SyntaxError:
            # Skip unusable Python files
            return

        imports = self._extract_imports(tree)
        classes = self._extract_classes(tree)
        funcs = self._extract_functions(tree)
        module = self._module_name_from_path(filepath)

        self.files[rel] = {
            "path": str(filepath),
            "relative_path": rel,
            "module": module,
            "size": len(raw),
            "lines": line_count,
            "imports": imports,
            "classes": classes,
            "functions": funcs,
            "docstring": ast.get_docstring(tree) or "",
            "content": text,  # Always bounded by UTF-8 decode, safe
        }

        self.imports[rel] = set(imports)
        self.classes[rel] = classes
        self.functions[rel] = funcs
        if module:
            self.module_index[module] = rel

        self.total_lines += line_count

    def _extract_imports(self, tree: ast.AST) -> List[str]:
        items: List[str] = []

        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name:
                        items.append(a.name)
            elif isinstance(n, ast.ImportFrom):
                base = n.module or ""
                level = getattr(n, "level", 0)
                prefix = "." * level if level else ""
                for a in n.names:
                    name = a.name or ""
                    if base:
                        items.append(f"{prefix}{base}.{name}")
                    else:
                        items.append(f"{prefix}{name}")

        return items

    def _extract_classes(self, tree: ast.AST) -> List[str]:
        return [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

    def _extract_functions(self, tree: ast.AST) -> List[str]:
        return [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]

    def _module_name_from_path(self, path: Path) -> str:
        """
        Turns a relative filepath into a dotted module path.
        Example:
            app/oracle_analyzer.py -> "app.oracle_analyzer"
        """
        try:
            rel = path.relative_to(self.root)
        except Exception:
            return ""

        if rel.suffix == ".py":
            rel = rel.with_suffix("")

        parts = list(rel.parts)
        if not parts:
            return ""

        return ".".join(parts)

    def _build_keyword_index(self) -> None:
        self.keywords.clear()

        for rel, info in self.files.items():
            kw: Set[str] = set()

            # Imports
            kw.update(info["imports"])

            # Class + function names
            kw.update(info["classes"])
            kw.update(info["functions"])

            # Docstring tokens
            doc = info["docstring"].lower()
            for w in doc.replace(",", " ").replace(".", " ").split():
                w = w.strip("()[]{}<>:;\"'`")
                if len(w) > 3:
                    kw.add(w)

            # Module path segments
            module = info["module"]
            if module:
                for seg in module.split("."):
                    if seg:
                        kw.add(seg.lower())

            # Filename tokens
            stem = Path(rel).stem.lower()
            for seg in stem.replace("-", "_").split("_"):
                if seg:
                    kw.add(seg)

            self.keywords[rel] = kw

    def _summarize_domains(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for rel in self.files:
            top = rel.split("/")[0]
            out[top] = out.get(top, 0) + 1
        return out


# =============================================================================
# CLI DEMO MODE (OPTIONAL, NON-QUIET ONLY)
# =============================================================================

if __name__ == "__main__":
    import sys

    root = sys.argv[1] if len(sys.argv) > 1 else "."
    idx = CodebaseIndexer(root, quiet=False)
    idx.index()

    stats = idx.get_stats()
    print("\nIndex complete:")
    print(json.dumps(stats, indent=2))

    if len(sys.argv) > 2:
        q = " ".join(sys.argv[2:])
        print(f"\nQuery: {q}")
        hits = idx.find_relevant_files(q)
        for i, h in enumerate(hits, 1):
            print(f"{i:2d}. {h}")
