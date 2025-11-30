#!/usr/bin/env python3
"""
impact_analyzer.py - Business Impact Intelligence
Maps code changes to business outcomes, revenue, and risk
"""

import ast
from pathlib import Path
from typing import List, Dict, Optional, Set
from dataclasses import dataclass
from datetime import datetime
import re


@dataclass
class ImpactReport:
    """Impact analysis report for proposed changes"""
    file_path: str
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    affected_functions: List[str]
    affected_tests: List[str]
    business_features: List[str]
    estimated_users_affected: str
    revenue_risk: str
    deployment_strategy: str
    rollback_plan: str
    dependencies: List[str]
    recommendations: List[str]


@dataclass
class BusinessFeature:
    """Business feature mapping"""
    name: str
    code_locations: List[str]
    importance: str  # LOW, MEDIUM, HIGH, CRITICAL
    user_facing: bool
    revenue_impact: bool


class ImpactAnalyzer:
    """Analyze business impact of code changes"""

    def __init__(self, project_root: str):
        self.root = Path(project_root).resolve()
        self.cache_dir = self.root / ".devforge" / "impact_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Build dependency graph
        self.dependencies: Dict[str, Set[str]] = {}
        self.reverse_dependencies: Dict[str, Set[str]] = {}
        
        # Map business features
        self.business_features: Dict[str, BusinessFeature] = {}
        
        self._build_dependency_graph()
        self._map_business_features()
    
    # ================================================================
    # DEPENDENCY GRAPH
    # ================================================================
    
    def _build_dependency_graph(self):
        """Build complete dependency graph of project"""
        for py_file in self.root.rglob("*.py"):
            if self._should_ignore(py_file):
                continue
            
            try:
                with open(py_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    tree = ast.parse(content, filename=str(py_file))
            except (SyntaxError, UnicodeDecodeError):
                continue
            
            rel_path = str(py_file.relative_to(self.root))
            
            # Extract imports
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.add(node.module)
            
            self.dependencies[rel_path] = imports
            
            # Build reverse dependencies
            for imported in imports:
                if imported not in self.reverse_dependencies:
                    self.reverse_dependencies[imported] = set()
                self.reverse_dependencies[imported].add(rel_path)
    
    def _find_all_dependents(self, file_path: str) -> Set[str]:
        """Find all files that depend on this file (transitive)"""
        dependents = set()
        to_check = {file_path}
        checked = set()
        
        while to_check:
            current = to_check.pop()
            checked.add(current)
            
            # Get direct dependents
            module_name = current.replace("/", ".").replace(".py", "")
            direct = self.reverse_dependencies.get(module_name, set())
            
            for dep in direct:
                if dep not in checked:
                    dependents.add(dep)
                    to_check.add(dep)
        
        return dependents
    
    # ================================================================
    # BUSINESS FEATURE MAPPING
    # ================================================================
    
    def _map_business_features(self):
        """Map code to business features using heuristics"""
        # Common feature indicators
        feature_patterns = {
            "authentication": ["auth", "login", "signup", "password", "token", "session"],
            "payment": ["payment", "checkout", "billing", "stripe", "transaction"],
            "api": ["api", "endpoint", "route", "handler"],
            "database": ["database", "db", "model", "orm", "query"],
            "ui": ["ui", "view", "template", "render", "component"],
            "notification": ["notification", "email", "alert", "message"],
            "search": ["search", "query", "filter", "index"],
            "analytics": ["analytics", "tracking", "metrics", "stats"],
        }
        
        for py_file in self.root.rglob("*.py"):
            if self._should_ignore(py_file):
                continue
            
            rel_path = str(py_file.relative_to(self.root))
            file_lower = rel_path.lower()
            
            for feature_name, keywords in feature_patterns.items():
                if any(kw in file_lower for kw in keywords):
                    if feature_name not in self.business_features:
                        self.business_features[feature_name] = BusinessFeature(
                            name=feature_name.title(),
                            code_locations=[],
                            importance=self._assess_importance(feature_name),
                            user_facing=feature_name in ["ui", "api", "authentication"],
                            revenue_impact=feature_name in ["payment", "checkout"]
                        )
                    
                    self.business_features[feature_name].code_locations.append(rel_path)
    
    def _assess_importance(self, feature_name: str) -> str:
        """Assess feature importance"""
        critical_features = ["authentication", "payment", "database"]
        high_features = ["api", "security"]
        
        if feature_name in critical_features:
            return "CRITICAL"
        elif feature_name in high_features:
            return "HIGH"
        else:
            return "MEDIUM"
    
    # ================================================================
    # IMPACT ANALYSIS
    # ================================================================
    
    def analyze_change(self, file_path: str, change_description: str = "") -> ImpactReport:
        """Analyze impact of changing a file"""
        # Normalize path
        if Path(file_path).is_absolute():
            file_path = str(Path(file_path).relative_to(self.root))
        
        # Find all affected files
        dependents = self._find_all_dependents(file_path)
        
        # Find affected functions
        affected_functions = self._extract_functions(file_path)
        
        # Find affected tests
        affected_tests = self._find_tests_for_file(file_path)
        
        # Map to business features
        business_features = self._map_to_business_features(file_path)
        
        # Assess risk
        risk_level = self._assess_risk_level(file_path, dependents, business_features)
        
        # Estimate user impact
        user_impact = self._estimate_user_impact(business_features)
        
        # Calculate revenue risk
        revenue_risk = self._calculate_revenue_risk(business_features)
        
        # Generate deployment strategy
        deployment_strategy = self._generate_deployment_strategy(risk_level)
        
        # Generate rollback plan
        rollback_plan = self._generate_rollback_plan(risk_level)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            risk_level, business_features, len(dependents)
        )
        
        report = ImpactReport(
            file_path=file_path,
            risk_level=risk_level,
            affected_functions=affected_functions,
            affected_tests=affected_tests,
            business_features=business_features,
            estimated_users_affected=user_impact,
            revenue_risk=revenue_risk,
            deployment_strategy=deployment_strategy,
            rollback_plan=rollback_plan,
            dependencies=list(dependents),
            recommendations=recommendations
        )
        
        return report
    
    def _extract_functions(self, file_path: str) -> List[str]:
        """Extract function names from file"""
        full_path = self.root / file_path
        
        if not full_path.exists():
            return []
        
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                content = f.read()
                tree = ast.parse(content, filename=str(full_path))
        except (SyntaxError, UnicodeDecodeError):
            return []
        
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append(node.name)
        
        return functions
    
    def _find_tests_for_file(self, file_path: str) -> List[str]:
        """Find test files that test this file"""
        base_name = Path(file_path).stem
        tests = []
        
        # Common test patterns
        test_patterns = [
            f"test_{base_name}.py",
            f"{base_name}_test.py",
            f"test_{base_name}_*.py"
        ]
        
        test_dir = self.root / "tests"
        if test_dir.exists():
            for test_file in test_dir.rglob("*.py"):
                test_name = test_file.name
                if any(pat.replace("*", "") in test_name for pat in test_patterns):
                    tests.append(str(test_file.relative_to(self.root)))
        
        return tests
    
    def _map_to_business_features(self, file_path: str) -> List[str]:
        """Map file to business features"""
        features = []
        
        for feature_name, feature in self.business_features.items():
            if file_path in feature.code_locations:
                features.append(f"{feature.name} ({feature.importance})")
        
        return features
    
    def _assess_risk_level(self, file_path: str, dependents: Set[str], features: List[str]) -> str:
        """Assess overall risk level"""
        score = 0
        
        # Number of dependents
        if len(dependents) > 10:
            score += 3
        elif len(dependents) > 5:
            score += 2
        elif len(dependents) > 0:
            score += 1
        
        # Business features
        if any("CRITICAL" in f for f in features):
            score += 4
        elif any("HIGH" in f for f in features):
            score += 2
        elif any("MEDIUM" in f for f in features):
            score += 1
        
        # File location indicators
        file_lower = file_path.lower()
        if any(kw in file_lower for kw in ["core", "base", "main", "init"]):
            score += 2
        
        if score >= 6:
            return "CRITICAL"
        elif score >= 4:
            return "HIGH"
        elif score >= 2:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _estimate_user_impact(self, features: List[str]) -> str:
        """Estimate number of users affected"""
        if any("CRITICAL" in f for f in features):
            return "ALL USERS (100%)"
        elif any("HIGH" in f for f in features):
            return "MAJORITY (60-90%)"
        elif any("MEDIUM" in f for f in features):
            return "SUBSET (20-60%)"
        else:
            return "MINIMAL (<20%)"
    
    def _calculate_revenue_risk(self, features: List[str]) -> str:
        """Calculate potential revenue impact"""
        feature_str = " ".join(features).lower()
        
        if "payment" in feature_str or "checkout" in feature_str:
            return "HIGH - Direct payment functionality"
        elif "authentication" in feature_str:
            return "MEDIUM - User access affected"
        elif "api" in feature_str:
            return "MEDIUM - Service availability affected"
        else:
            return "LOW - No direct revenue impact"
    
    def _generate_deployment_strategy(self, risk_level: str) -> str:
        """Generate deployment strategy based on risk"""
        if risk_level == "CRITICAL":
            return (
                "1. Deploy to staging\n"
                "2. Extensive testing (24-48 hours)\n"
                "3. Canary release to 1% of traffic\n"
                "4. Monitor for 2 hours\n"
                "5. Gradually increase to 5%, 25%, 50%, 100%\n"
                "6. Monitor each stage for 1 hour"
            )
        elif risk_level == "HIGH":
            return (
                "1. Deploy to staging\n"
                "2. Testing (12 hours)\n"
                "3. Canary release to 5% of traffic\n"
                "4. Monitor for 1 hour\n"
                "5. Gradually increase to 50%, 100%"
            )
        elif risk_level == "MEDIUM":
            return (
                "1. Deploy to staging\n"
                "2. Basic testing (2-4 hours)\n"
                "3. Deploy to 50% of production\n"
                "4. Monitor for 30 minutes\n"
                "5. Deploy to 100%"
            )
        else:
            return (
                "1. Deploy to staging\n"
                "2. Quick smoke test\n"
                "3. Deploy to production\n"
                "4. Monitor for 15 minutes"
            )
    
    def _generate_rollback_plan(self, risk_level: str) -> str:
        """Generate rollback plan"""
        if risk_level in ["CRITICAL", "HIGH"]:
            return (
                "1. Keep previous version running in parallel\n"
                "2. Automated health checks every 30 seconds\n"
                "3. Automatic rollback if error rate >0.1%\n"
                "4. Manual rollback command: git revert [commit]\n"
                "5. Expected rollback time: <2 minutes"
            )
        else:
            return (
                "1. Standard rollback via git revert\n"
                "2. Rollback if error rate >1%\n"
                "3. Expected rollback time: 5-10 minutes"
            )
    
    def _generate_recommendations(self, risk_level: str, features: List[str], num_dependents: int) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if risk_level == "CRITICAL":
            recommendations.append("🚨 Schedule change during low-traffic window")
            recommendations.append("🚨 Have rollback personnel on standby")
            recommendations.append("🚨 Prepare incident response plan")
        
        if num_dependents > 10:
            recommendations.append(f"⚠️  {num_dependents} files depend on this - update tests comprehensively")
        
        if any("payment" in f.lower() for f in features):
            recommendations.append("💰 Test payment flows end-to-end before deploying")
        
        if any("authentication" in f.lower() for f in features):
            recommendations.append("🔐 Verify user sessions aren't invalidated")
        
        if not recommendations:
            recommendations.append("✅ Low-risk change - standard deployment process")
        
        return recommendations
    
    # ================================================================
    # FORMATTING
    # ================================================================
    
    def format_report(self, report: ImpactReport) -> str:
        """Format impact report as readable text"""
        lines = []
        
        lines.append("=" * 70)
        lines.append(f"IMPACT ANALYSIS: {report.file_path}")
        lines.append("=" * 70)
        lines.append("")
        
        # Risk level with color
        risk_emoji = {
            "LOW": "✅",
            "MEDIUM": "⚠️ ",
            "HIGH": "🔶",
            "CRITICAL": "🚨"
        }
        
        lines.append(f"{risk_emoji.get(report.risk_level, '❓')} RISK LEVEL: {report.risk_level}")
        lines.append("")
        
        if report.business_features:
            lines.append("🎯 BUSINESS FEATURES AFFECTED:")
            for feature in report.business_features:
                lines.append(f"  - {feature}")
            lines.append("")
        
        lines.append(f"👥 ESTIMATED USERS AFFECTED: {report.estimated_users_affected}")
        lines.append(f"💰 REVENUE RISK: {report.revenue_risk}")
        lines.append("")
        
        if report.affected_functions:
            lines.append(f"⚙️  AFFECTED FUNCTIONS ({len(report.affected_functions)}):")
            for func in report.affected_functions[:5]:
                lines.append(f"  - {func}")
            if len(report.affected_functions) > 5:
                lines.append(f"  ... and {len(report.affected_functions) - 5} more")
            lines.append("")
        
        if report.dependencies:
            lines.append(f"🔗 DEPENDENT FILES ({len(report.dependencies)}):")
            for dep in report.dependencies[:5]:
                lines.append(f"  - {dep}")
            if len(report.dependencies) > 5:
                lines.append(f"  ... and {len(report.dependencies) - 5} more")
            lines.append("")
        
        if report.affected_tests:
            lines.append("🧪 TESTS TO RUN:")
            for test in report.affected_tests:
                lines.append(f"  - {test}")
            lines.append("")
        else:
            lines.append("⚠️  NO TESTS FOUND - Consider adding tests")
            lines.append("")
        
        lines.append("📋 DEPLOYMENT STRATEGY:")
        for line in report.deployment_strategy.split("\n"):
            lines.append(f"  {line}")
        lines.append("")
        
        lines.append("🔄 ROLLBACK PLAN:")
        for line in report.rollback_plan.split("\n"):
            lines.append(f"  {line}")
        lines.append("")
        
        if report.recommendations:
            lines.append("💡 RECOMMENDATIONS:")
            for rec in report.recommendations:
                lines.append(f"  {rec}")
            lines.append("")
        
        lines.append("=" * 70)
        
        return "\n".join(lines)
    
    # ================================================================
    # UTILITIES
    # ================================================================
    
    def _should_ignore(self, path: Path) -> bool:
        """Check if path should be ignored"""
        ignore_patterns = {
            "__pycache__", ".git", ".venv", "venv", "env",
            "build", "dist", ".egg-info", ".patcher_backups",
            "node_modules", ".devforge"
        }
        
        for pattern in ignore_patterns:
            if pattern in path.parts:
                return True
        
        return False
    
    def get_stats(self) -> Dict:
        """Get impact analyzer statistics"""
        return {
            "total_files": len(self.dependencies),
            "total_dependencies": sum(len(deps) for deps in self.dependencies.values()),
            "business_features": len(self.business_features),
            "critical_features": len([f for f in self.business_features.values() if f.importance == "CRITICAL"])
        }


if __name__ == "__main__":
    import sys
    
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    
    print("📊 Initializing Impact Analyzer...")
    analyzer = ImpactAnalyzer(repo)
    
    stats = analyzer.get_stats()
    print(f"✅ Analyzed {stats['total_files']} files")
    print(f"✅ Mapped {stats['business_features']} business features")
    print(f"✅ Identified {stats['critical_features']} critical features")
    
    if len(sys.argv) > 2:
        file_to_analyze = sys.argv[2]
        print(f"\n📊 Analyzing impact of changes to: {file_to_analyze}")
        
        report = analyzer.analyze_change(file_to_analyze)
        print("\n" + analyzer.format_report(report))