"""Report schemas."""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Any


class ReportResponse(BaseModel):
    """Report data returned to the client."""
    report_id: int
    analysis_id: int
    report_title: str
    report_content: Optional[dict] = None
    ai_insights: Optional[str] = None
    generated_at: datetime
    is_public: bool = False
    share_token: Optional[str] = None
    download_count: int = 0

    class Config:
        from_attributes = True
