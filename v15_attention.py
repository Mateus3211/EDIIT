"""Camada V15: emocao, narrativa, retencao e intensidade de edicao."""

import re
from typing import Dict, Iterable, List

from scorer import normalize_text


EMOTION_PATTERNS = {
    "raiva": [r"\b(raiva|odio|absurdo|ridiculo|vergonha|revoltante|inaceitavel)\b"],
    "medo": [r"\b(medo|risco|perigo|ameaca|cuidado|falir|perder|grave)\b"],
    "surpresa": [r"\b(chocante|inacreditavel|nunca|segredo|revelou|vazou|do nada)\b"],
    "tristeza": [r"\b(triste|dor|perdi|fracasso|sozinho|desculpa|saudade)\b"],
    "felicidade": [r"\b(feliz|vitoria|ganhei|sucesso|consegui|liberdade|realizei)\b"],
    "excitacao": [r"\b(agora|rapido|explodiu|viral|milhoes|resultado|urgente)\b"],
}

NARRATIVE_PATTERNS = {
    "problema": [r"\b(problema|erro|falha|perigo|risco|perdi|medo)\b"],
    "conflito": [r"\b(mas|porem|so que|contra|atacou|acusou|briga|disputa)\b"],
    "revelacao": [r"\b(segredo|verdade|descobri|revelou|vazou|plot twist|na verdade)\b"],
    "climax": [r"\b(resultado|explodiu|finalmente|agora|foi ai|nesse momento)\b"],
    "recompensa": [r"\b(consegui|ganhei|aprendi|resultado|solucao|vitoria)\b"],
    "cta": [r"\b(comenta|compartilha|segue|manda|voce concorda|o que voce acha)\b"],
}

CAPTION_TRIGGERS = [
    "absurdo",
    "chocante",
    "dinheiro",
    "erro",
    "grave",
    "inacreditavel",
    "medo",
    "milhao",
    "milhoes",
    "nunca",
    "perigo",
    "resultado",
    "segredo",
    "urgente",
    "verdade",
    "viral",
]


def _pattern_hits(text: str, patterns: Iterable[str]) -> int:
    return sum(len(re.findall(pattern, text, flags=re.IGNORECASE)) for pattern in patterns)


def emotion_scores(text: str) -> Dict[str, int]:
    clean = normalize_text(text)
    scores = {}
    for emotion, patterns in EMOTION_PATTERNS.items():
        scores[emotion] = min(100, _pattern_hits(clean, patterns) * 28)
    if "?" in text:
        scores["surpresa"] = min(100, scores.get("surpresa", 0) + 18)
    return scores


def dominant_emotion(scores: Dict[str, int]) -> str:
    if not scores or max(scores.values()) <= 0:
        return "neutro"
    return max(scores, key=scores.get)


def narrative_role(text: str, relative_start: float, clip_duration: float) -> str:
    clean = normalize_text(text)
    if relative_start < 3.0:
        return "gancho"
    for role, patterns in NARRATIVE_PATTERNS.items():
        if _pattern_hits(clean, patterns) > 0:
            return role
    if relative_start > clip_duration * 0.82:
        return "cta"
    return "desenvolvimento"


def retention_risk(text: str, words_per_second: float, breakdown: Dict[str, int], role: str) -> int:
    clean = normalize_text(text)
    words = re.findall(r"\b\w+\b", clean)
    risk = 48
    if len(words) < 10:
        risk += 14
    if words_per_second < 1.7:
        risk += 16
    if words_per_second > 4.4:
        risk += 8
    if breakdown.get("curiosidade", 0) <= 0 and breakdown.get("conflito", 0) <= 0:
        risk += 10
    if breakdown.get("emocao", 0) <= 0 and breakdown.get("choque", 0) <= 0:
        risk += 8
    if role in {"gancho", "conflito", "revelacao", "climax"}:
        risk -= 16
    if any(trigger in clean for trigger in CAPTION_TRIGGERS):
        risk -= 10
    return max(0, min(100, risk))


def viral_heat_score(base_score: int, breakdown: Dict[str, int], emotions: Dict[str, int], role: str) -> int:
    score = int(base_score)
    score += int(max(emotions.values() or [0]) * 0.18)
    score += int(breakdown.get("curiosidade", 0) * 0.20)
    score += int(breakdown.get("conflito", 0) * 0.18)
    score += int(breakdown.get("humor", 0) * 0.16)
    if role in {"gancho", "revelacao", "climax", "recompensa"}:
        score += 10
    return max(0, min(100, score))


def edit_intensity(viral_score: int, risk: int) -> int:
    return max(20, min(100, int(viral_score * 0.62 + risk * 0.38)))


def caption_keywords(text: str, existing: Iterable[str]) -> List[str]:
    clean = normalize_text(text)
    keywords = set(existing or [])
    for trigger in CAPTION_TRIGGERS:
        if trigger in clean:
            keywords.add(trigger)
    return sorted(keywords)


def suggested_visual(emotion: str, role: str, risk: int, text: str) -> str:
    clean = normalize_text(text)
    if "dinheiro" in clean or "milhao" in clean or "milhoes" in clean:
        return "broll/dinheiro"
    if emotion == "surpresa" and risk < 75:
        return "memes/surpresa"
    if emotion == "raiva":
        return "memes/raiva"
    if role in {"revelacao", "climax"}:
        return "broll/contexto"
    if risk >= 76:
        return "pattern_interrupt"
    return "none"


def enrich_cut_v15(cut: Dict) -> Dict:
    text = cut.get("texto") or " ".join(segment.get("text", "") for segment in cut.get("segments", []))
    duration = max(1.0, float(cut.get("duracao", 1.0)))
    words_per_second = len(re.findall(r"\b\w+\b", normalize_text(text))) / duration
    breakdown = cut.get("breakdown", {})
    emotions = emotion_scores(text)
    emotion = dominant_emotion(emotions)
    role = narrative_role(text, 0.0, duration)
    risk = retention_risk(text, words_per_second, breakdown, role)
    heat = viral_heat_score(int(cut.get("score", 0)), breakdown, emotions, role)
    intensity = edit_intensity(heat, risk)

    cut["v15"] = {
        "emotion_scores": emotions,
        "dominant_emotion": emotion,
        "narrative_role": role,
        "retention_risk": risk,
        "viral_heat_score": heat,
        "edit_intensity": intensity,
        "words_per_second": round(words_per_second, 2),
        "caption_keywords": caption_keywords(text, cut.get("keywords", [])),
        "suggested_visual": suggested_visual(emotion, role, risk, text),
        "anti_boredom_max_seconds": 1.5,
    }
    cut["score"] = max(int(cut.get("score", 0)), heat)
    cut["keywords"] = cut["v15"]["caption_keywords"]
    return cut
