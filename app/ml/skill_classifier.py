"""
ML Module - Skill Classification & Experience Estimation

Phase 1: Heuristic-based classification (rule-based).
Phase 2: Will be replaced with trained XGBoost / Random Forest models.
"""

import logging

logger = logging.getLogger("veriskill.ml")


class SkillClassifier:
    """
    Classifies developer skill level based on analysis metrics.
    
    Phase 1: Heuristic rules based on score thresholds.
    Phase 2: XGBoost classifier trained on historical data.
    """

    LEVELS = {
        "Expert": (85, 100),
        "Advanced": (70, 85),
        "Intermediate": (50, 70),
        "Beginner": (0, 50),
    }

    def classify(self, analysis_result: dict) -> dict:
        """
        Classify skill level from analysis results.
        
        Returns:
            Dict with skill_level, confidence, and reasoning
        """
        overall = analysis_result.get("overall_score", 0)
        scores = analysis_result.get("scores", {})

        # Primary classification based on overall score
        skill_level = "Beginner"
        for level, (low, high) in self.LEVELS.items():
            if low <= overall < high or (level == "Expert" and overall >= high - 15):
                skill_level = level
                break

        # Confidence based on score consistency across dimensions
        score_values = [v for v in scores.values() if v is not None]
        if score_values:
            avg = sum(score_values) / len(score_values)
            variance = sum((s - avg) ** 2 for s in score_values) / len(score_values)
            std_dev = variance ** 0.5
            # Lower variance = higher confidence
            confidence = max(50, min(95, 100 - std_dev))
        else:
            confidence = 30

        # Build reasoning
        reasoning = self._build_reasoning(skill_level, scores, overall)

        return {
            "skill_level": skill_level,
            "confidence": round(confidence, 1),
            "overall_score": overall,
            "reasoning": reasoning,
        }

    def _build_reasoning(self, level: str, scores: dict, overall: float) -> list[str]:
        """Build human-readable reasoning for the classification."""
        reasons = []

        cq = scores.get("code_quality_score", 0)
        arch = scores.get("architecture_score", 0)
        beh = scores.get("behavior_score", 0)
        auth = scores.get("authenticity_score", 0)

        if cq >= 80:
            reasons.append("Excellent code quality with strong practices")
        elif cq >= 60:
            reasons.append("Good code quality with room for improvement")
        elif cq < 40:
            reasons.append("Code quality needs significant improvement")

        if arch >= 80:
            reasons.append("Well-architected project with clear design patterns")
        elif arch >= 60:
            reasons.append("Reasonable project architecture")

        if beh >= 80:
            reasons.append("Consistent and disciplined development behavior")
        elif beh >= 60:
            reasons.append("Regular development activity")
        elif beh < 40:
            reasons.append("Irregular commit patterns")

        if auth >= 80:
            reasons.append("Strong ownership verification — authentic contributions")
        elif auth < 50:
            reasons.append("Ownership verification inconclusive")

        return reasons


class ExperienceEstimator:
    """
    Estimates years of experience based on analysis metrics.
    
    Phase 1: Heuristic mapping.
    Phase 2: Random Forest regression trained on labeled data.
    """

    def estimate(self, analysis_result: dict) -> dict:
        """
        Estimate years of experience.
        
        Returns:
            Dict with estimated_years, confidence, and factors
        """
        overall = analysis_result.get("overall_score", 0)
        scores = analysis_result.get("scores", {})
        metrics = analysis_result.get("metrics", {})

        # Base estimate from overall score
        if overall >= 90:
            base_years = 8
        elif overall >= 80:
            base_years = 6
        elif overall >= 70:
            base_years = 4
        elif overall >= 55:
            base_years = 2.5
        elif overall >= 40:
            base_years = 1.5
        else:
            base_years = 0.5

        # Adjust based on specific indicators
        adjustments = 0
        factors = []

        # Pattern maturity
        pattern_data = metrics.get("patterns", {})
        if pattern_data:
            maturity = pattern_data.get("maturity_indicators", {})
            maturity_score = maturity.get("maturity_score", 0)
            if maturity_score >= 70:
                adjustments += 1.5
                factors.append("High development maturity (+1.5yr)")
            elif maturity_score >= 40:
                adjustments += 0.5
                factors.append("Moderate development maturity (+0.5yr)")

        # Behavior span
        behavior_data = metrics.get("behavior", {})
        if behavior_data:
            stats = behavior_data.get("stats", {})
            span_days = stats.get("span_days", 0)
            if span_days > 365:
                adjustments += 1
                factors.append(f"Active for {span_days // 365}+ years (+1yr)")

        # Technology diversity
        tech = pattern_data.get("technologies", {}) if pattern_data else {}
        frameworks = tech.get("frameworks_detected", [])
        if len(frameworks) >= 3:
            adjustments += 1
            factors.append(f"Uses {len(frameworks)} frameworks (+1yr)")

        estimated = round(base_years + adjustments, 1)
        estimated = max(0.5, min(estimated, 20))  # Clamp to 0.5-20 years

        # Confidence
        confidence = 40 + min(overall * 0.4, 40)

        return {
            "estimated_years": estimated,
            "confidence": round(confidence, 1),
            "factors": factors,
            "base_estimate": base_years,
        }
