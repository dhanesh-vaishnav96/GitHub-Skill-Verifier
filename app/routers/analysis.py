"""
Analysis Router - Core API endpoints for repository analysis.

POST /api/analyze       — Start a new analysis
GET  /api/analysis/:id  — Get analysis status/result
GET  /api/report/:id    — Get full report
"""

import time
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.analysis import AnalysisRequest, AnalysisResponse, AnalysisScores
from app.utils.validators import parse_github_input
from app.services.github_service import GitHubService
from app.services.preprocessing_service import PreprocessingService
from app.services.analysis_service import AnalysisService
from app.services.intelligence_service import IntelligenceService
from app.services.report_service import ReportService
from app.ml.skill_classifier import SkillClassifier, ExperienceEstimator
from app.utils.visualizer import generate_radar_chart, generate_doughnut_chart
from app.models.repository import Repository
from app.models.analysis import AnalysisResult, AnalysisLog
from app.models.report import Report

logger = logging.getLogger("veriskill.api.analysis")
router = APIRouter(tags=["Analysis"])


async def run_analysis_pipeline(analysis_id: int, owner: str, repo: str, db_url: str):
    """
    Background task: runs the full analysis pipeline.
    
    Steps:
    1. Fetch data from GitHub
    2. Preprocess data
    3. Run 5 analysis modules
    4. Classify skill & estimate experience
    5. Generate AI insights
    6. Compile and store report
    """
    from app.database import SessionLocal

    db = SessionLocal()
    start_time = time.time()

    try:
        # Update status to running
        analysis = db.query(AnalysisResult).filter(AnalysisResult.analysis_id == analysis_id).first()
        if not analysis:
            return
        analysis.status = "running"
        db.commit()

        _log(db, analysis_id, "pipeline_start", "Analysis pipeline started")

        # Step 1: Fetch from GitHub
        _log(db, analysis_id, "github_fetch", "Fetching repository data from GitHub...")
        github = GitHubService()
        repo_meta = await github.fetch_repository(owner, repo)
        commits = await github.fetch_commits(owner, repo)
        languages = await github.fetch_languages(owner, repo)
        default_branch = repo_meta.get("default_branch", "main")
        file_tree = await github.fetch_file_tree(owner, repo, default_branch)
        code_files = await github.fetch_code_files(owner, repo, file_tree)
        contributors = await github.fetch_contributors(owner, repo)
        owner_info = await github.fetch_user_info(owner)
        _log(db, analysis_id, "github_fetch_done",
             f"Fetched: {len(commits)} commits, {len(code_files)} files, {len(languages)} languages",
             status="success")

        # Store/update repository record
        existing_repo = db.query(Repository).filter(
            Repository.github_repo_id == repo_meta["github_repo_id"]
        ).first()
        if not existing_repo:
            existing_repo = Repository(
                github_repo_id=repo_meta["github_repo_id"],
                repo_name=repo_meta["repo_name"],
                repo_url=repo_meta["repo_url"],
                owner_login=repo_meta["owner_login"],
                owner_id=repo_meta.get("owner_id"),
                description=repo_meta.get("description", ""),
                primary_language=repo_meta.get("primary_language"),
                stars=repo_meta.get("stars", 0),
                forks=repo_meta.get("forks", 0),
                watchers=repo_meta.get("watchers", 0),
                is_fork=repo_meta.get("is_fork", False),
                last_fetched_at=datetime.now(timezone.utc),
            )
            db.add(existing_repo)
            db.commit()
            db.refresh(existing_repo)

        analysis.repo_id = existing_repo.repo_id
        db.commit()

        # Step 2: Preprocess
        _log(db, analysis_id, "preprocessing", "Preprocessing data...")
        preprocessor = PreprocessingService()
        preprocessed = preprocessor.preprocess({
            "repo_meta": repo_meta,
            "commits": commits,
            "file_tree": file_tree,
            "code_files": code_files,
            "languages": languages,
            "contributors": contributors,
            "owner_info": owner_info,
        })
        _log(db, analysis_id, "preprocessing_done", "Preprocessing complete", status="success")

        # Step 3: Run analysis
        _log(db, analysis_id, "analysis", "Running 5-module analysis engine...")
        analyzer = AnalysisService()
        analysis_result = analyzer.run_full_analysis(preprocessed)
        _log(db, analysis_id, "analysis_done",
             f"Analysis complete. Overall: {analysis_result['overall_score']}",
             status="success")

        # Step 4: Skill classification & experience estimation
        _log(db, analysis_id, "classification", "Classifying skill level...")
        classifier = SkillClassifier()
        skill_data = classifier.classify(analysis_result)

        estimator = ExperienceEstimator()
        experience_data = estimator.estimate(analysis_result)
        _log(db, analysis_id, "classification_done",
             f"Classified: {skill_data['skill_level']}, ~{experience_data['estimated_years']} years",
             status="success")

        # Step 5: AI insights
        _log(db, analysis_id, "ai_insights", "Generating AI-powered insights...")
        intelligence = IntelligenceService()
        ai_insights = await intelligence.generate_insights(analysis_result, skill_data, experience_data)
        confidence = intelligence.calculate_confidence(analysis_result)
        _log(db, analysis_id, "ai_insights_done", "AI insights generated", status="success")

        # Step 6: Store results
        scores = analysis_result.get("scores", {})
        analysis.code_quality_score = scores.get("code_quality_score")
        analysis.architecture_score = scores.get("architecture_score")
        analysis.behavior_score = scores.get("behavior_score")
        analysis.authenticity_score = scores.get("authenticity_score")
        analysis.overall_score = analysis_result.get("overall_score")
        analysis.skill_level = skill_data.get("skill_level")
        analysis.experience_years = experience_data.get("estimated_years")
        analysis.confidence_score = confidence.get("confidence_score")
        analysis.metrics_json = analysis_result.get("metrics")
        analysis.patterns_detected = analysis_result.get("metrics", {}).get("patterns")
        analysis.analysis_duration_seconds = round(time.time() - start_time)
        analysis.status = "completed"
        db.commit()

        # Step 7: Create report
        _log(db, analysis_id, "report", "Compiling report...")
        report_service = ReportService()
        report_service.create_report(
            db, analysis_id, analysis_result,
            ai_insights, skill_data, experience_data, confidence,
        )
        _log(db, analysis_id, "pipeline_complete",
             f"Pipeline complete in {round(time.time() - start_time)}s",
             status="success")

    except Exception as e:
        logger.error(f"Analysis pipeline failed: {e}", exc_info=True)
        try:
            analysis = db.query(AnalysisResult).filter(AnalysisResult.analysis_id == analysis_id).first()
            if analysis:
                analysis.status = "failed"
                analysis.error_message = str(e)[:1000]
                db.commit()
            _log(db, analysis_id, "pipeline_error", str(e), status="error")
        except Exception:
            pass
    finally:
        db.close()


def _log(db: Session, analysis_id: int, event: str, desc: str, status: str = "info"):
    """Helper to create an analysis log entry."""
    log = AnalysisLog(
        analysis_id=analysis_id,
        event_type=event,
        event_description=desc,
        status=status,
    )
    db.add(log)
    db.commit()


@router.post("/analyze")
async def start_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Start analysis of a GitHub repository.
    
    Accepts a GitHub URL, validates it, creates an analysis record,
    and kicks off the background analysis pipeline.
    """
    # Parse and validate GitHub URL
    try:
        owner, repo = parse_github_input(request.github_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Create analysis record
    analysis = AnalysisResult(status="pending")
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    # Start background pipeline
    background_tasks.add_task(
        run_analysis_pipeline,
        analysis.analysis_id,
        owner,
        repo,
        "",
    )

    return {
        "analysis_id": analysis.analysis_id,
        "status": "pending",
        "message": f"Analysis started for {owner}/{repo}",
        "owner": owner,
        "repo": repo,
    }


@router.get("/analysis/{analysis_id}")
async def get_analysis_status(analysis_id: int, db: Session = Depends(get_db)):
    """Get the status and results of an analysis."""
    analysis = db.query(AnalysisResult).filter(
        AnalysisResult.analysis_id == analysis_id
    ).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Get logs for progress tracking
    logs = db.query(AnalysisLog).filter(
        AnalysisLog.analysis_id == analysis_id
    ).order_by(AnalysisLog.timestamp.desc()).limit(5).all()

    latest_log = logs[0].event_description if logs else "Initializing..."

    result = {
        "analysis_id": analysis.analysis_id,
        "status": analysis.status,
        "progress": latest_log,
        "error_message": analysis.error_message,
    }

    if analysis.status == "completed":
        # Include scores
        result.update({
            "overall_score": float(analysis.overall_score) if analysis.overall_score else None,
            "code_quality_score": float(analysis.code_quality_score) if analysis.code_quality_score else None,
            "architecture_score": float(analysis.architecture_score) if analysis.architecture_score else None,
            "behavior_score": float(analysis.behavior_score) if analysis.behavior_score else None,
            "authenticity_score": float(analysis.authenticity_score) if analysis.authenticity_score else None,
            "skill_level": analysis.skill_level,
            "experience_years": float(analysis.experience_years) if analysis.experience_years else None,
            "confidence_score": float(analysis.confidence_score) if analysis.confidence_score else None,
            "duration_seconds": analysis.analysis_duration_seconds,
        })

    return result


@router.get("/report/{analysis_id}")
async def get_report(analysis_id: int, db: Session = Depends(get_db)):
    """Get the full report for a completed analysis."""
    report = db.query(Report).filter(Report.analysis_id == analysis_id).first()

    if not report:
        raise HTTPException(status_code=404, detail="Report not found. Analysis may still be in progress.")

    # Generate Python charts on the fly for the response
    report_data = report.report_content
    scores = report_data.get("scores", {})
    tech_data = report_data.get("detailed_metrics", {}).get("patterns", {}).get("technologies", {})
    lang_distribution = tech_data.get("language_distribution", {})

    charts = {
        "radar": generate_radar_chart(scores),
        "doughnut": generate_doughnut_chart(lang_distribution)
    }

    return {
        "report_id": report.report_id,
        "analysis_id": report.analysis_id,
        "title": report.report_title,
        "content": report.report_content,
        "ai_insights": report.ai_insights,
        "charts": charts,
        "generated_at": report.generated_at.isoformat() if report.generated_at else None,
        "share_token": report.share_token,
    }


@router.get("/history")
async def get_analysis_history(db: Session = Depends(get_db)):
    """Get list of all past analyses."""
    analyses = db.query(AnalysisResult).order_by(
        AnalysisResult.created_at.desc()
    ).limit(50).all()

    results = []
    for a in analyses:
        repo = db.query(Repository).filter(Repository.repo_id == a.repo_id).first()
        results.append({
            "analysis_id": a.analysis_id,
            "repo_name": repo.repo_name if repo else "Unknown",
            "repo_url": repo.repo_url if repo else "",
            "owner": repo.owner_login if repo else "",
            "overall_score": float(a.overall_score) if a.overall_score else None,
            "skill_level": a.skill_level,
            "status": a.status,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "duration": a.analysis_duration_seconds,
        })

    return {"analyses": results, "total": len(results)}
