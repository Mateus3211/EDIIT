import glob
import json
import math
import os
import re
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional

import yt_dlp

from logger import logger
from opportunity_bank import record_video


THRESHOLD_MINIMO = 80.0
SEARCH_LIMIT = 20
MIN_DURATION_SECONDS = 180
MAX_DURATION_SECONDS = 1800

HIGH_IMPACT_PATTERNS = [
    r"\b(ninguem esperava|veja o que aconteceu|olha o que aconteceu)\b",
    r"\b(reacao|polemica|exposto|explicado|entenda|verdade)\b",
    r"\b(inacreditavel|urgente|ao vivo|revelou|revela|escandalo)\b",
    r"\b(absurdo|chocou|confronto|debate|treta|acusou)\b",
]

SUPPORTED_JS_RUNTIMES = ("deno", "node", "bun", "quickjs", "qjs")


@dataclass
class VideoMetadata:
    video_id: str
    webpage_url: str
    title: str
    description: str
    categories: List[str]
    tags: List[str]
    uploader: str
    channel_id: str
    channel_follower_count: Optional[int]
    view_count: Optional[int]
    like_count: Optional[int]
    comment_count: Optional[int]
    upload_date: Optional[str]
    timestamp: Optional[int]
    duration: Optional[int]
    live_status: str
    availability: str


@dataclass
class OpportunityScore:
    metadata: VideoMetadata
    hours_since_publish: Optional[float]
    views_per_hour: float
    views_subscriber_ratio: Optional[float]
    like_rate: Optional[float]
    comment_rate: Optional[float]
    likes_per_hour: float
    comments_per_hour: float
    engagement_per_hour: float
    total_engagement: int
    retention_estimate: float
    propagation_score: float
    engagement_score: float
    engagement_velocity_score: float
    exploration_score: float
    hook_score: float
    viral_score: float
    approved: bool
    reason: str


def _safe_int(value) -> Optional[int]:
    try:
        if value is None:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _video_url(entry: Dict) -> Optional[str]:
    url = entry.get("webpage_url") or entry.get("url")
    if not url:
        return None
    if str(url).startswith("http"):
        return url
    return f"https://www.youtube.com/watch?v={url}"


def _detect_js_runtime() -> Dict:
    for runtime in SUPPORTED_JS_RUNTIMES:
        path = shutil.which(runtime)
        if not path:
            continue

        runtime_key = "quickjs" if runtime == "qjs" else runtime
        logger.info(f"yt-dlp usando runtime JavaScript: {runtime_key} ({path})")
        return {runtime_key: {"path": path}}

    logger.warning(
        "Nenhum runtime JavaScript encontrado para yt-dlp. "
        "Instale Deno ou Node.js e deixe no PATH para evitar avisos do YouTube."
    )
    return {"deno": {}}


def _base_ydl_opts() -> Dict:
    return {
        "quiet": True,
        "no_warnings": True,
        "js_runtimes": _detect_js_runtime(),
    }


def _metadata_from_info(info: Dict) -> VideoMetadata:
    return VideoMetadata(
        video_id=str(info.get("id") or ""),
        webpage_url=info.get("webpage_url") or info.get("original_url") or "",
        title=info.get("title") or "",
        description=info.get("description") or "",
        categories=info.get("categories") or [],
        tags=info.get("tags") or [],
        uploader=info.get("uploader") or info.get("channel") or "",
        channel_id=info.get("channel_id") or "",
        channel_follower_count=_safe_int(info.get("channel_follower_count")),
        view_count=_safe_int(info.get("view_count")),
        like_count=_safe_int(info.get("like_count")),
        comment_count=_safe_int(info.get("comment_count")),
        upload_date=info.get("upload_date"),
        timestamp=_safe_int(info.get("timestamp") or info.get("release_timestamp")),
        duration=_safe_int(info.get("duration")),
        live_status=info.get("live_status") or "",
        availability=info.get("availability") or "",
    )


def _hours_since_publish(metadata: VideoMetadata) -> Optional[float]:
    now = datetime.now(timezone.utc)
    published_at = None

    if metadata.timestamp:
        published_at = datetime.fromtimestamp(metadata.timestamp, tz=timezone.utc)
    elif metadata.upload_date:
        try:
            published_at = datetime.strptime(metadata.upload_date, "%Y%m%d").replace(tzinfo=timezone.utc)
        except ValueError:
            return None

    if not published_at:
        return None

    seconds = max(3600.0, (now - published_at).total_seconds())
    return seconds / 3600.0


def _scale(value: float, points: List[tuple]) -> float:
    if value <= points[0][0]:
        return points[0][1]
    for index in range(1, len(points)):
        low_x, low_y = points[index - 1]
        high_x, high_y = points[index]
        if value <= high_x:
            span = high_x - low_x
            if span == 0:
                return high_y
            ratio = (value - low_x) / span
            return low_y + ratio * (high_y - low_y)
    return points[-1][1]


def _hook_score(title: str, description: str) -> float:
    text = f"{title} {description[:500]}".lower()
    score = 0.0
    for pattern in HIGH_IMPACT_PATTERNS:
        if re.search(pattern, text):
            score += 18.0
    if "?" in title:
        score += 10.0
    if len(title.split()) >= 6:
        score += 8.0
    return min(100.0, score)


def _estimate_retention(metadata: VideoMetadata, hook_score: float, engagement_score: float) -> float:
    duration = metadata.duration or 0
    if duration <= 0:
        duration_component = 35.0
    elif 240 <= duration <= 900:
        duration_component = 82.0
    elif 120 <= duration < 240 or 900 < duration <= 1800:
        duration_component = 65.0
    else:
        duration_component = 42.0
    return min(100.0, duration_component * 0.45 + hook_score * 0.30 + engagement_score * 0.25)


def _strategy_weights(content_plan=None) -> Dict[str, float]:
    if content_plan is not None:
        weights = getattr(content_plan, "strategy_weights", None)
        if weights:
            return weights
    return {"propagation": 0.40, "engagement": 0.20, "velocity": 0.15, "exploration": 0.15, "hook": 0.10}


def _score_opportunity(metadata: VideoMetadata, content_plan=None) -> OpportunityScore:
    hours = _hours_since_publish(metadata)
    views = metadata.view_count or 0
    likes = metadata.like_count or 0
    comments = metadata.comment_count or 0
    subscribers = metadata.channel_follower_count
    total_engagement = likes + comments

    hours_for_rate = max(1.0, hours or 24.0)
    views_per_hour = views / hours_for_rate
    likes_per_hour = likes / hours_for_rate
    comments_per_hour = comments / hours_for_rate
    engagement_per_hour = (likes + comments * 4) / hours_for_rate

    like_rate = likes / views if views > 0 and metadata.like_count is not None else None
    comment_rate = comments / views if views > 0 and metadata.comment_count is not None else None
    views_subscriber_ratio = views / subscribers if subscribers and subscribers > 0 else None

    propagation_score = _scale(
        views_per_hour,
        [(0, 0), (500, 20), (2000, 45), (5000, 70), (10000, 90), (20000, 100)],
    )
    exploration_score = _scale(
        views_subscriber_ratio or 0.0,
        [(0, 0), (0.5, 10), (1, 30), (2, 50), (5, 75), (10, 95), (20, 100)],
    )

    like_component = _scale(like_rate or 0.0, [(0, 0), (0.01, 25), (0.03, 65), (0.06, 90), (0.10, 100)])
    comment_component = _scale(
        comment_rate or 0.0,
        [(0, 0), (0.0005, 20), (0.002, 55), (0.006, 85), (0.012, 100)],
    )
    engagement_score = like_component * 0.45 + comment_component * 0.55

    engagement_velocity_score = _scale(
        engagement_per_hour,
        [(0, 0), (20, 20), (100, 45), (300, 70), (800, 90), (1500, 100)],
    )
    hook = _hook_score(metadata.title, metadata.description)
    retention_estimate = _estimate_retention(metadata, hook, engagement_score)
    weights = _strategy_weights(content_plan)

    viral_score = (
        propagation_score * weights.get("propagation", 0.40)
        + engagement_score * weights.get("engagement", 0.20)
        + engagement_velocity_score * weights.get("velocity", 0.15)
        + exploration_score * weights.get("exploration", 0.15)
        + hook * weights.get("hook", 0.10)
    )

    penalties = []
    hard_reject = False
    if metadata.duration is None or metadata.duration < MIN_DURATION_SECONDS or metadata.duration > MAX_DURATION_SECONDS:
        penalties.append("duracao fora da janela ideal")
        viral_score -= 20
    if metadata.live_status and metadata.live_status not in ("not_live", "was_live"):
        penalties.append(f"live_status inadequado: {metadata.live_status}")
        viral_score -= 30
    if metadata.availability and metadata.availability not in ("public", "unlisted"):
        penalties.append(f"availability restrita: {metadata.availability}")
        viral_score -= 30
    if hours is None:
        penalties.append("data de publicacao indisponivel")
        viral_score -= 15
    elif hours > 24 * 21:
        penalties.append("video antigo demais para aceleracao recente")
        viral_score -= 18
        hard_reject = True
    if metadata.like_count is None:
        penalties.append("likes indisponiveis")
        viral_score -= 10
    if metadata.comment_count is None:
        penalties.append("comentarios indisponiveis/desativados")
        viral_score -= 15
        hard_reject = True
    elif comments <= 0:
        penalties.append("sem comentarios")
        viral_score -= 18
        hard_reject = True
    if views < 1000:
        penalties.append("baixo volume absoluto de views")
        viral_score -= 10
    if total_engagement <= 0:
        penalties.append("sem engajamento")
        viral_score -= 25
        hard_reject = True
    if views_per_hour < 25:
        penalties.append("aceleracao baixa")
        viral_score -= 20
        hard_reject = True
    if retention_estimate < 45:
        penalties.append("baixa retencao estimada")
        viral_score -= 18
        hard_reject = True

    viral_score = max(0.0, min(100.0, viral_score))
    approved = (
        viral_score >= THRESHOLD_MINIMO
        and not hard_reject
        and not any("inadequado" in penalty or "restrita" in penalty for penalty in penalties)
    )

    if approved:
        reason = "aprovado: aceleracao, engajamento e exploracao acima do padrao"
    else:
        main_reason = penalties[0] if penalties else "score abaixo do threshold"
        reason = f"reprovado: {main_reason}"

    return OpportunityScore(
        metadata=metadata,
        hours_since_publish=hours,
        views_per_hour=views_per_hour,
        views_subscriber_ratio=views_subscriber_ratio,
        like_rate=like_rate,
        comment_rate=comment_rate,
        likes_per_hour=likes_per_hour,
        comments_per_hour=comments_per_hour,
        engagement_per_hour=engagement_per_hour,
        total_engagement=total_engagement,
        retention_estimate=retention_estimate,
        propagation_score=propagation_score,
        engagement_score=engagement_score,
        engagement_velocity_score=engagement_velocity_score,
        exploration_score=exploration_score,
        hook_score=hook,
        viral_score=viral_score,
        approved=approved,
        reason=reason,
    )


def _format_percent(value: Optional[float]) -> str:
    return "N/D" if value is None else f"{value * 100:.2f}%"


def _format_float(value: Optional[float], decimals: int = 2) -> str:
    if value is None or math.isnan(value):
        return "N/D"
    return f"{value:.{decimals}f}"


def _log_score(score: OpportunityScore) -> None:
    meta = score.metadata
    logger.info(
        "CANDIDATO | "
        f"Titulo='{meta.title}' | Canal='{meta.uploader}' | "
        f"Inscritos={meta.channel_follower_count or 'N/D'} | Views={meta.view_count or 0} | "
        f"VPH={score.views_per_hour:.1f} | Like Rate={_format_percent(score.like_rate)} | "
        f"Comment Rate={_format_percent(score.comment_rate)} | "
        f"Views/Inscritos={_format_float(score.views_subscriber_ratio)} | "
        f"RetencaoEst={score.retention_estimate:.1f} | Score={score.viral_score:.1f} | {score.reason}"
    )


def _append_discovery_record(download_path: str, score: OpportunityScore, selected: bool) -> None:
    project_dir = os.path.dirname(os.path.abspath(download_path))
    log_dir = os.path.join(project_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    record_path = os.path.join(log_dir, "discovery_scores.jsonl")

    payload = asdict(score)
    payload["selected_for_download"] = selected
    payload["recorded_at"] = datetime.now(timezone.utc).isoformat()
    payload["future_learning"] = {
        "predicted_score": score.viral_score,
        "short_output_path": None,
        "actual_views": None,
        "actual_likes": None,
        "actual_comments": None,
        "actual_retention": None,
    }

    with open(record_path, "a", encoding="utf-8") as file:
        file.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _collect_candidates(query: str, search_limit: int = SEARCH_LIMIT) -> List[VideoMetadata]:
    search_opts = _base_ydl_opts() | {
        "extract_flat": True,
        "skip_download": True,
    }

    logger.info("Coletando candidatos e metadados completos via yt-dlp...")
    with yt_dlp.YoutubeDL(search_opts) as ydl:
        info = ydl.extract_info(f"ytsearch{search_limit}:{query}", download=False)
        entries = info.get("entries", [])

    candidates = []
    detail_opts = _base_ydl_opts() | {
        "skip_download": True,
        "ignoreerrors": True,
    }
    with yt_dlp.YoutubeDL(detail_opts) as ydl:
        for entry in entries:
            url = _video_url(entry)
            if not url:
                continue
            try:
                detailed = ydl.extract_info(url, download=False)
            except Exception as exc:
                logger.warning(f"Falha ao coletar metadados de {url}: {exc}")
                continue
            if detailed:
                candidates.append(_metadata_from_info(detailed))

    return candidates


def _download_video(score: OpportunityScore, download_path: str, loop_id: int) -> Optional[str]:
    os.makedirs(download_path, exist_ok=True)
    output_template = os.path.join(download_path, f"video_{loop_id}.%(ext)s")
    ydl_opts_download = _base_ydl_opts() | {
        "format": "best[ext=mp4]/best",
        "outtmpl": output_template,
    }

    with yt_dlp.YoutubeDL(ydl_opts_download) as ydl:
        ydl.download([score.metadata.webpage_url])

    files = glob.glob(os.path.join(download_path, f"video_{loop_id}.*"))
    return files[0] if files else None


def buscar_e_selecionar_video(query: str, download_path: str, loop_id: int, content_plan=None) -> Optional[str]:
    try:
        metadata_list = _collect_candidates(query)
    except Exception as exc:
        logger.error(f"Erro na coleta de candidatos: {exc}")
        return None

    if not metadata_list:
        logger.info("Nenhum vídeo atingiu o padrão definido. Aguardando próximo ciclo.")
        return None

    scored = [_score_opportunity(metadata, content_plan=content_plan) for metadata in metadata_list]
    scored.sort(key=lambda item: item.viral_score, reverse=True)

    logger.info("\n=== RANKING DE OPORTUNIDADES V7 ===")
    for score in scored:
        _log_score(score)
        _append_discovery_record(download_path, score, selected=False)
        record_video(os.path.dirname(os.path.abspath(download_path)), score, selected=False)

    approved = [score for score in scored if score.approved]
    if not approved:
        logger.info("Nenhum vídeo atingiu o padrão definido. Aguardando próximo ciclo.")
        return None

    selected = approved[0]
    _append_discovery_record(download_path, selected, selected=True)
    record_video(os.path.dirname(os.path.abspath(download_path)), selected, selected=True)
    logger.info(
        "OPORTUNIDADE APROVADA | "
        f"Titulo='{selected.metadata.title}' | Score={selected.viral_score:.1f} | "
        f"VPH={selected.views_per_hour:.1f} | Motivo={selected.reason}"
    )
    return _download_video(selected, download_path, loop_id)
