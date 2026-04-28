"""
Intelligence Service (P5)

Integrates with LLM APIs (Groq / OpenAI) to generate
natural-language insights from analysis results.

Also handles confidence scoring and insight validation.
"""

import json
import logging
import httpx
from typing import Optional
from app.config import settings

logger = logging.getLogger("veriskill.intelligence")


class IntelligenceService:
    """Generates AI-powered insights from analysis results using LLMs."""

    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()

    async def generate_insights(self, analysis_result: dict, skill_data: dict, experience_data: dict) -> str:
        """
        Generate comprehensive natural-language insights using an LLM.
        
        Args:
            analysis_result: Full analysis output
            skill_data: Skill classification result
            experience_data: Experience estimation result
            
        Returns:
            Formatted insight text
        """
        prompt = self._build_prompt(analysis_result, skill_data, experience_data)

        try:
            if self.provider == "groq":
                response = await self._call_groq(prompt)
            elif self.provider == "openai":
                response = await self._call_openai(prompt)
            else:
                logger.warning(f"Unknown LLM provider: {self.provider}, using fallback")
                response = self._generate_fallback_insights(analysis_result, skill_data, experience_data)

            if not response:
                response = self._generate_fallback_insights(analysis_result, skill_data, experience_data)

            return response

        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            return self._generate_fallback_insights(analysis_result, skill_data, experience_data)

    def _build_prompt(self, analysis: dict, skill: dict, experience: dict) -> str:
        """Build the LLM prompt with analysis context."""
        scores = analysis.get("scores", {})
        repo = analysis.get("repo_meta", {})
        metrics = analysis.get("metrics", {})

        # Extract key data points for the prompt
        behavior_stats = metrics.get("behavior", {}).get("stats", {})
        patterns = metrics.get("patterns", {})
        tech = patterns.get("technologies", {})
        practices = patterns.get("practices", {})
        ownership = metrics.get("ownership", {})

        context = f"""
REPOSITORY: {repo.get('full_name', 'Unknown')}
DESCRIPTION: {repo.get('description', 'No description')}
PRIMARY LANGUAGE: {repo.get('primary_language', 'Unknown')}
STARS: {repo.get('stars', 0)} | FORKS: {repo.get('forks', 0)}

ANALYSIS SCORES (0-100):
- Code Quality: {scores.get('code_quality_score', 'N/A')}
- Architecture: {scores.get('architecture_score', 'N/A')}
- Development Behavior: {scores.get('behavior_score', 'N/A')}
- Ownership Authenticity: {scores.get('authenticity_score', 'N/A')}
- Technical Patterns: {scores.get('pattern_score', 'N/A')}
- OVERALL: {analysis.get('overall_score', 'N/A')}

CLASSIFICATION:
- Skill Level: {skill.get('skill_level', 'Unknown')} (confidence: {skill.get('confidence', 0)}%)
- Estimated Experience: {experience.get('estimated_years', 'Unknown')} years

COMMIT STATISTICS:
- Total Commits: {behavior_stats.get('total_commits', 'N/A')}
- Commits/Week: {behavior_stats.get('commits_per_week', 'N/A')}
- Active Span: {behavior_stats.get('span_days', 'N/A')} days
- Unique Authors: {behavior_stats.get('unique_authors', 'N/A')}

TECHNOLOGIES DETECTED:
- Frameworks: {', '.join(tech.get('frameworks_detected', []))}
- Languages: {', '.join(list(tech.get('language_distribution', {}).keys())[:5])}

PRACTICES ADOPTED: {practices.get('adoption_count', 0)}/{len(practices.get('practices_detected', {}))}
RISK FLAGS: {', '.join(ownership.get('risk_flags', [])) or 'None'}
"""

        system_prompt = """You are VeriSkill AI, an expert developer evaluation assistant. 
Analyze the repository data below and produce a professional developer skill assessment report.

Your response should include these sections:
1. **Executive Summary** - 2-3 sentences summarizing the developer's capabilities
2. **Strengths** - 3-5 key strengths with specific evidence from the metrics
3. **Areas for Improvement** - 2-4 constructive suggestions
4. **Technical Profile** - Technologies, frameworks, and specializations
5. **Development Habits** - Observations about work patterns and practices
6. **Recommendations** - Specific actionable items for growth

Be specific, professional, and constructive. Reference actual scores and metrics.
Do NOT use generic boilerplate — tailor every insight to the data provided.
Keep the total response under 600 words."""

        return json.dumps({
            "system": system_prompt,
            "user": f"Please analyze this developer repository and generate insights:\n{context}"
        })

    async def _call_groq(self, prompt_json: str) -> Optional[str]:
        """Call the Groq API."""
        api_key = str(settings.GROQ_API_KEY).strip()
        if not api_key:
            logger.warning("GROQ_API_KEY not set, using fallback insights")
            return None

        prompt = json.loads(prompt_json)

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": prompt["system"]},
                        {"role": "user", "content": prompt["user"]},
                    ],
                    "temperature": 0.7,
                    "max_tokens": 1500,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def _call_openai(self, prompt_json: str) -> Optional[str]:
        """Call the OpenAI API."""
        api_key = str(settings.OPENAI_API_KEY).strip()
        if not api_key:
            logger.warning("OPENAI_API_KEY not set, using fallback insights")
            return None

        prompt = json.loads(prompt_json)

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": prompt["system"]},
                        {"role": "user", "content": prompt["user"]},
                    ],
                    "temperature": 0.7,
                    "max_tokens": 1500,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    def _generate_fallback_insights(self, analysis: dict, skill: dict, experience: dict) -> str:
        """Generate template-based insights when LLM is unavailable."""
        scores = analysis.get("scores", {})
        repo = analysis.get("repo_meta", {})
        overall = analysis.get("overall_score", 0)
        metrics = analysis.get("metrics", {})

        cq = scores.get("code_quality_score", 0)
        arch = scores.get("architecture_score", 0)
        beh = scores.get("behavior_score", 0)
        auth = scores.get("authenticity_score", 0)
        pat = scores.get("pattern_score", 0)

        # Build strengths
        strengths = []
        if cq >= 70:
            strengths.append(f"**Strong code quality** (score: {cq}/100) — demonstrates clean coding practices and maintainable code structure")
        if arch >= 70:
            strengths.append(f"**Well-designed architecture** (score: {arch}/100) — shows understanding of project organization and design patterns")
        if beh >= 70:
            strengths.append(f"**Consistent development behavior** (score: {beh}/100) — regular commits with quality messages indicate disciplined workflow")
        if auth >= 70:
            strengths.append(f"**Verified ownership** (score: {auth}/100) — authentic contributions with verified identity")

        # Build areas for improvement
        improvements = []
        if cq < 60:
            improvements.append("Improve code quality: focus on reducing complexity, adding documentation, and following naming conventions")
        if arch < 60:
            improvements.append("Enhance project architecture: adopt clearer directory structures and design patterns")
        if beh < 60:
            improvements.append("Develop consistent commit habits: aim for regular, well-documented commits")

        # Patterns info
        patterns = metrics.get("patterns", {})
        tech = patterns.get("technologies", {}) if patterns else {}
        frameworks = tech.get("frameworks_detected", [])

        skill_level = skill.get("skill_level", "Unknown")
        est_years = experience.get("estimated_years", "N/A")

        insight = f"""## Executive Summary

The repository **{repo.get('full_name', 'Unknown')}** demonstrates a **{skill_level.lower()}-level** developer profile with an overall score of **{overall}/100**. Based on the analysis, the developer has an estimated **{est_years} years** of practical experience.

## Strengths

{chr(10).join(f'- {s}' for s in strengths) if strengths else '- The codebase shows foundational understanding of software development'}

## Areas for Improvement

{chr(10).join(f'- {i}' for i in improvements) if improvements else '- Continue building on current strong practices'}

## Technical Profile

- **Primary Language:** {repo.get('primary_language', 'Not detected')}
- **Frameworks:** {', '.join(frameworks) if frameworks else 'Not detected'}
- **Skill Classification:** {skill_level} (confidence: {skill.get('confidence', 0)}%)

## Development Habits

- **Commit consistency score:** {beh}/100
- **Code documentation score:** {scores.get('code_quality_score', 0)}/100

## Recommendations

1. {'Focus on code documentation and inline comments' if cq < 70 else 'Maintain current code quality standards'}
2. {'Adopt testing practices and CI/CD pipelines' if pat < 60 else 'Continue leveraging modern development practices'}
3. {'Contribute to open-source projects to build a stronger portfolio' if overall < 60 else 'Consider mentoring others and contributing to the community'}
"""
        return insight.strip()

    def calculate_confidence(self, analysis_result: dict) -> dict:
        """Calculate overall confidence score for the analysis."""
        scores = analysis_result.get("scores", {})
        score_values = [v for v in scores.values() if v is not None]

        if not score_values:
            return {"confidence_score": 0, "warnings": ["No analysis data available"]}

        # Data quality factor
        metrics = analysis_result.get("metrics", {})
        behavior = metrics.get("behavior", {})
        total_commits = behavior.get("stats", {}).get("total_commits", 0)
        code_files = metrics.get("code_quality", {}).get("total_files_analyzed", 0)

        data_quality = 50
        if total_commits >= 50:
            data_quality += 20
        elif total_commits >= 20:
            data_quality += 10
        if code_files >= 10:
            data_quality += 20
        elif code_files >= 5:
            data_quality += 10

        # Score consistency
        avg = sum(score_values) / len(score_values)
        variance = sum((s - avg) ** 2 for s in score_values) / len(score_values)
        consistency = max(0, 100 - variance ** 0.5 * 2)

        # Overall confidence
        confidence = round(data_quality * 0.5 + consistency * 0.5, 1)

        warnings = []
        if total_commits < 10:
            warnings.append("Limited commit history — results may be less reliable")
        if code_files < 3:
            warnings.append("Very few code files analyzed")
        ownership = metrics.get("ownership", {})
        if ownership.get("risk_flags"):
            warnings.extend(ownership["risk_flags"])

        return {
            "confidence_score": min(confidence, 95),
            "data_quality_score": data_quality,
            "consistency_score": round(consistency, 1),
            "warnings": warnings,
        }
