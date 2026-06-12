"""Historico de oportunidades para aprendizado operacional do Auto Clipper V7."""

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional


def _jsonl_path(project_dir: str) -> str:
    log_dir = os.path.join(project_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    return os.path.join(log_dir, "opportunity_bank.jsonl")


def append_opportunity(project_dir: str, event_type: str, payload: Dict[str, Any]) -> None:
    record = {
        "event_type": event_type,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
        "real_performance": {
            "views": None,
            "likes": None,
            "comments": None,
            "retention": None,
            "shares": None,
        },
    }
    with open(_jsonl_path(project_dir), "a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def record_video(project_dir: str, score: Any, selected: bool) -> None:
    metadata = getattr(score, "metadata", None)
    append_opportunity(
        project_dir,
        "video_selected" if selected else "video_rejected",
        {
            "selected": selected,
            "viral_score": getattr(score, "viral_score", None),
            "reason": getattr(score, "reason", None),
            "views_per_hour": getattr(score, "views_per_hour", None),
            "likes_per_hour": getattr(score, "likes_per_hour", None),
            "comments_per_hour": getattr(score, "comments_per_hour", None),
            "engagement_per_hour": getattr(score, "engagement_per_hour", None),
            "views_subscriber_ratio": getattr(score, "views_subscriber_ratio", None),
            "retention_estimate": getattr(score, "retention_estimate", None),
            "title": getattr(metadata, "title", None),
            "url": getattr(metadata, "webpage_url", None),
            "channel": getattr(metadata, "uploader", None),
            "tags": getattr(metadata, "tags", []),
        },
    )


def record_clip(project_dir: str, clip: Dict[str, Any], output_path: Optional[str], approved: bool = True) -> None:
    append_opportunity(
        project_dir,
        "clip_approved" if approved else "clip_rejected",
        {
            "approved": approved,
            "output_path": output_path,
            "score": clip.get("score"),
            "start_time": clip.get("start_time"),
            "duration": clip.get("duracao"),
            "motivo": clip.get("motivo"),
            "classificacao": clip.get("classificacao"),
            "keywords": clip.get("keywords", []),
        },
    )
