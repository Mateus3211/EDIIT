import re
from dataclasses import dataclass
from typing import Dict, List

from logger import logger
from scorer import HumanAttentionEngine, extract_keyword_hits
from v15_attention import enrich_cut_v15


@dataclass
class SubtitleSegment:
    index: int
    start: float
    end: float
    text: str

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


def tempo_para_segundos(time_str: str) -> float:
    h, m, s = time_str.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def segundos_para_tempo(seconds: float) -> str:
    seconds = max(0.0, seconds)
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    whole = int(seconds % 60)
    millis = int(round((seconds - int(seconds)) * 1000))
    return f"{hours:02d}:{minutes:02d}:{whole:02d},{millis:03d}"


def parse_srt(srt_path: str) -> List[SubtitleSegment]:
    with open(srt_path, "r", encoding="utf-8-sig") as file:
        content = file.read().strip()

    blocks = re.findall(
        r"(\d+)\s+(\d{2}:\d{2}:\d{2},\d{3})\s+-->\s+(\d{2}:\d{2}:\d{2},\d{3})\s+(.*?)(?=\n\s*\n|\Z)",
        content,
        re.DOTALL,
    )

    segments = []
    for index, start, end, text in blocks:
        clean_text = re.sub(r"\s+", " ", text).strip()
        if clean_text:
            segments.append(
                SubtitleSegment(
                    index=int(index),
                    start=tempo_para_segundos(start),
                    end=tempo_para_segundos(end),
                    text=clean_text,
                )
            )
    return segments


def _window_segments(segments: List[SubtitleSegment], start: float, end: float) -> List[SubtitleSegment]:
    return [segment for segment in segments if segment.end > start and segment.start < end]


def _score_window(window: List[SubtitleSegment], inicio_bloco: bool) -> Dict:
    text = " ".join(segment.text for segment in window)
    engine = HumanAttentionEngine(text, inicio_bloco=inicio_bloco)
    result = engine.run_simulation()
    words = max(1, len(text.split()))
    duration = max(1.0, window[-1].end - window[0].start)
    words_per_second = words / duration

    density_bonus = 10 if 1.8 <= words_per_second <= 3.8 else 0
    result["score_final"] += density_bonus
    result["breakdown"]["densidade"] += density_bonus
    result["breakdown"]["viral_score"] = result["score_final"]
    return result


def _classificar_trecho(breakdown: Dict) -> Dict[str, int]:
    return {
        "choque": breakdown.get("choque", 0),
        "curiosidade": breakdown.get("curiosidade", 0),
        "emocao": breakdown.get("emocao", 0),
        "humor": breakdown.get("humor", 0),
        "conflito": breakdown.get("conflito", 0),
        "suspense": breakdown.get("suspense", 0),
        "autoridade": breakdown.get("autoridade", 0),
    }


def _dominant_signal(classificacao: Dict[str, int]) -> str:
    if not classificacao:
        return "densidade"
    return max(classificacao, key=classificacao.get)


def analisar_transcricao(srt_path: str, content_plan=None, threshold: int = 45) -> List[Dict]:
    logger.info("Analisando SRT com score semantico viral e janelas de retencao...")
    segments = parse_srt(srt_path)
    if not segments:
        logger.warning("Nenhuma legenda valida encontrada no SRT.")
        return []

    if content_plan is not None:
        threshold = getattr(content_plan, "clip_threshold", threshold)

    video_end = segments[-1].end
    min_duration = 40
    max_duration = 60
    step = 8
    candidates = []
    heatmap = {}

    for start in range(0, int(video_end), step):
        for duration in (40, 50, 60):
            if duration < min_duration or duration > max_duration:
                continue
            end = min(video_end, start + duration)
            if end - start < min_duration:
                continue

            window = _window_segments(segments, start, end)
            if len(window) < 4:
                continue

            result = _score_window(window, inicio_bloco=True)
            score = result["score_final"]
            heatmap[start] = max(score, heatmap.get(start, 0))

            if score >= threshold:
                text = " ".join(segment.text for segment in window)
                classificacao = _classificar_trecho(result["breakdown"])
                candidate = {
                    "start_time": float(start),
                    "duracao": float(end - start),
                    "end_time": float(end),
                    "score": score,
                    "stats": result["simulacao"],
                    "breakdown": result["breakdown"],
                    "classificacao": classificacao,
                    "sinal_dominante": _dominant_signal(classificacao),
                    "motivo": result["motivo_principal"],
                    "keywords": extract_keyword_hits(text),
                    "texto": text[:180],
                    "segments": [
                        {
                            "index": segment.index,
                            "start": segment.start,
                            "end": segment.end,
                            "text": segment.text,
                        }
                        for segment in window
                    ],
                }
                candidates.append(enrich_cut_v15(candidate))

    logger.info("\n=== VIRAL ATTENTION HEATMAP ===")
    for start in sorted(heatmap):
        score = heatmap[start]
        bar = "#" * int(score / 5)
        logger.info(f"{start:04d}s | {bar} ({score} pts)")

    selected = []
    candidates.sort(key=lambda item: item["score"], reverse=True)
    for candidate in candidates:
        overlaps = any(
            not (
                candidate["end_time"] <= current["start_time"]
                or candidate["start_time"] >= current["end_time"]
            )
            for current in selected
        )
        if not overlaps:
            selected.append(candidate)
        if len(selected) == 3:
            break

    if not selected:
        logger.warning(f"Nenhum trecho passou no filtro minimo de potencial viral ({threshold}).")
        return []

    for index, cut in enumerate(selected, start=1):
        logger.info(
            f"\nPICO APROVADO #{index}: start={cut['start_time']:.1f}s "
            f"duracao={cut['duracao']:.1f}s score={cut['score']}"
        )
        logger.info(f"Motivo: {cut['motivo']} | Keywords: {', '.join(cut['keywords']) or 'nenhuma'}")
        logger.info(f"Classificacao: dominante={cut['sinal_dominante']} | {cut['classificacao']}")
        v15 = cut.get("v15", {})
        logger.info(
            "V15: "
            f"emocao={v15.get('dominant_emotion', 'neutro')} "
            f"narrativa={v15.get('narrative_role', 'desenvolvimento')} "
            f"risco_saida={v15.get('retention_risk', 0)} "
            f"heat={v15.get('viral_heat_score', cut['score'])} "
            f"intensidade={v15.get('edit_intensity', 50)} "
            f"visual={v15.get('suggested_visual', 'none')}"
        )
        logger.info(
            "Retencao simulada: "
            f"3s={cut['stats']['retencao_3s']} "
            f"10s={cut['stats']['retencao_10s']} "
            f"share={cut['stats']['potencial_share']}"
        )
        logger.info(f"Preview: {cut['texto']}...")

    return selected
