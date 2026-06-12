"""Modo Cinema e Series: organizacao local e ranking narrativo de cenas."""

import os
import re
import shutil
from typing import Dict, List, Optional

from analyzer import parse_srt
from logger import logger
from scorer import normalize_text, score_text


VIDEO_EXTENSIONS = (".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v")

SCENE_PATTERNS = {
    "cenas_impactantes": [r"\b(inacreditavel|chocante|impossivel|nao pode ser|meu deus|agora)\b"],
    "dialogos_fortes": [r"\b(voce nao entende|eu preciso|a verdade|nunca mais|me escuta|olha pra mim)\b"],
    "momentos_emocionais": [r"\b(amor|medo|perdi|familia|sonho|dor|saudade|desculpa|perdao)\b"],
    "cenas_de_acao": [r"\b(corre|foge|atira|explodiu|luta|perigo|rapido|agora)\b"],
    "plot_twists": [r"\b(na verdade|era voce|sempre foi|descobri|segredo|mentiu|traicao)\b"],
}


def prepare_source_file(project_dir: str, source_path: Optional[str]) -> Optional[str]:
    source_dir = os.path.join(project_dir, "Fonte")
    os.makedirs(source_dir, exist_ok=True)

    existing = _find_source_video(source_dir)
    if existing:
        return existing

    if not source_path:
        logger.warning(f"Nenhum arquivo fonte informado. Coloque um video licenciado em {source_dir}.")
        return None

    if not os.path.isfile(source_path):
        logger.warning(f"Arquivo fonte nao encontrado: {source_path}")
        return None

    destination = os.path.join(source_dir, os.path.basename(source_path))
    if os.path.abspath(source_path) != os.path.abspath(destination):
        shutil.copy2(source_path, destination)
    logger.info(f"Fonte organizada em {destination}")
    return destination


def _find_source_video(source_dir: str) -> Optional[str]:
    if not os.path.isdir(source_dir):
        return None
    for name in os.listdir(source_dir):
        if name.lower().endswith(VIDEO_EXTENSIONS):
            return os.path.join(source_dir, name)
    return None


def classify_scene(text: str) -> Dict[str, int]:
    clean = normalize_text(text)
    result = {}
    for label, patterns in SCENE_PATTERNS.items():
        total = 0
        for pattern in patterns:
            total += len(re.findall(pattern, clean, flags=re.IGNORECASE)) * 15
        result[label] = min(100, total)
    return result


def rank_cinema_scenes(srt_path: str, threshold: int = 50) -> List[Dict]:
    segments = parse_srt(srt_path)
    if not segments:
        return []

    candidates = []
    video_end = int(segments[-1].end)
    for start in range(0, video_end, 6):
        end = min(video_end, start + 45)
        window = [segment for segment in segments if segment.end > start and segment.start < end]
        if len(window) < 3:
            continue

        text = " ".join(segment.text for segment in window)
        scene_types = classify_scene(text)
        attention = score_text(text, inicio_bloco=True).viral_score
        scene_bonus = max(scene_types.values()) if scene_types else 0
        final_score = int(attention * 0.65 + scene_bonus * 0.35)

        if final_score >= threshold:
            candidates.append(
                {
                    "start_time": float(start),
                    "end_time": float(end),
                    "duracao": float(end - start),
                    "score": final_score,
                    "scene_types": scene_types,
                    "texto": text[:180],
                    "segments": [
                        {"index": s.index, "start": s.start, "end": s.end, "text": s.text}
                        for s in window
                    ],
                }
            )

    candidates.sort(key=lambda item: item["score"], reverse=True)
    logger.info("\n=== RANKING CINEMA E SERIES ===")
    for index, candidate in enumerate(candidates[:10], start=1):
        dominant = max(candidate["scene_types"], key=candidate["scene_types"].get)
        logger.info(
            f"#{index} {candidate['start_time']:.1f}s-{candidate['end_time']:.1f}s | "
            f"Score={candidate['score']} | Tipo={dominant} | Preview={candidate['texto']}..."
        )
    return candidates
