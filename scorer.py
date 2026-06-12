import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, Iterable, List


NEGATIVE_SIGNALS = [
    "inscreva-se",
    "deixe o like",
    "bom dia",
    "boa tarde",
    "boa noite",
    "bem-vindos",
    "merchandising",
    "patrocinio",
    "clique no link",
    "compartilhe esse video",
    "um abraco",
    "ate a proxima",
    "no episodio de hoje",
]

VIRAL_KEYWORDS = [
    "absurdo",
    "acao",
    "bastidores",
    "censura",
    "choque",
    "curiosidade",
    "corrupcao",
    "deputado",
    "dinheiro",
    "emocao",
    "escandalo",
    "exclusivo",
    "governo",
    "humor",
    "imposto",
    "inacreditavel",
    "investigacao",
    "medo",
    "misterio",
    "justica",
    "mentira",
    "politica",
    "presidente",
    "privilegios",
    "revelacao",
    "roubo",
    "senador",
    "sistema",
    "suspense",
    "tecnologia",
    "urgente",
    "vergonha",
    "viral",
]

PATTERNS = {
    "choque": [
        r"\b(absurdo|inacreditavel|chocante|explodiu|escandalo|sem precedentes)\b",
        r"\b(ninguem esperava|isso muda tudo|revelou|vazou|exposto)\b",
    ],
    "emocao": [
        r"\b(absurdo|inacreditavel|vergonha|inaceitavel|ridiculo|revoltante)\b",
        r"\b(chocante|indignado|raiva|medo|preocupante|grave|emocionante|superacao)\b",
    ],
    "curiosidade": [
        r"\b(ninguem fala sobre isso|olha o que aconteceu|isso muda tudo)\b",
        r"\b(voce precisa entender|preste atencao|o detalhe e|a verdade e)\b",
        r"\b(voce nao vai acreditar|sabe o que aconteceu|olha isso|veja bem)\b",
        r"\?",
    ],
    "conflito": [
        r"\b(contra|atacou|acusou|briga|debate|disputa|conflito|tretou)\b",
        r"\b(mentira|hipocrisia|palhacada|roubo|crime|corrupcao|censura)\b",
    ],
    "autoridade": [
        r"\b(documento|dados|prova|investigacao|ministerio|supremo|congresso)\b",
        r"\b(presidente|senador|deputado|governo|justica|lei|relatorio)\b",
    ],
    "engajamento": [
        r"\b(o que voce acha|voce concorda|comenta|responde|espalha isso)\b",
        r"\b(cuidado|aviso|urgente|compartilha|todo mundo precisa saber)\b",
    ],
    "humor": [
        r"\b(risos|engracado|hilario|zoeira|meme|piada|nao tankei)\b",
        r"\b(olha isso|que fase|do nada|surreal)\b",
    ],
    "suspense": [
        r"\b(espera|calma|segredo|misterio|nao acabou|o que vem agora)\b",
        r"\b(plot twist|reviravolta|descobriu|ninguem sabia|a verdade)\b",
    ],
}


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return ascii_text.lower()


def _pattern_score(text: str, patterns: Iterable[str], weight: int) -> int:
    score = 0
    for pattern in patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        score += min(len(matches), 3) * weight
    return score


def extract_keyword_hits(text: str) -> List[str]:
    clean = normalize_text(text)
    hits = [word for word in VIRAL_KEYWORDS if re.search(rf"\b{re.escape(word)}\b", clean)]
    return sorted(set(hits))


@dataclass
class ScoreBreakdown:
    choque: int
    emocao: int
    curiosidade: int
    humor: int
    conflito: int
    suspense: int
    autoridade: int
    engajamento: int
    qualidade: int
    densidade: int

    @property
    def viral_score(self) -> int:
        return max(
            0,
            self.choque
            + self.emocao
            + self.curiosidade
            + self.humor
            + self.conflito
            + self.suspense
            + self.autoridade
            + self.engajamento
            + self.qualidade
            + self.densidade,
        )

    def as_dict(self) -> Dict[str, int]:
        return {
            "choque": self.choque,
            "emocao": self.emocao,
            "curiosidade": self.curiosidade,
            "humor": self.humor,
            "conflito": self.conflito,
            "suspense": self.suspense,
            "autoridade": self.autoridade,
            "engajamento": self.engajamento,
            "qualidade": self.qualidade,
            "densidade": self.densidade,
            "viral_score": self.viral_score,
        }


def score_text(text: str, inicio_bloco: bool = False) -> ScoreBreakdown:
    clean = normalize_text(text)
    words = re.findall(r"\b\w+\b", clean)
    unique_ratio = len(set(words)) / max(1, len(words))

    shock = _pattern_score(clean, PATTERNS["choque"], 12)
    emotion = _pattern_score(clean, PATTERNS["emocao"], 12)
    curiosity = _pattern_score(clean, PATTERNS["curiosidade"], 14)
    humor = _pattern_score(clean, PATTERNS["humor"], 9)
    conflict = _pattern_score(clean, PATTERNS["conflito"], 11)
    suspense = _pattern_score(clean, PATTERNS["suspense"], 11)
    authority = _pattern_score(clean, PATTERNS["autoridade"], 9)
    engagement = _pattern_score(clean, PATTERNS["engajamento"], 10)

    keyword_bonus = min(len(extract_keyword_hits(clean)), 8) * 4
    density = min(18, int(len(words) / 12) + int(unique_ratio * 10)) + keyword_bonus

    quality = 8
    if inicio_bloco and re.match(r"^(ele|ela|isso|aquilo|eles|elas)\b", clean.strip()):
        quality -= 25
    if len(words) < 20:
        quality -= 20
    for signal in NEGATIVE_SIGNALS:
        if signal in clean:
            quality -= 35

    return ScoreBreakdown(
        choque=shock,
        emocao=emotion,
        curiosidade=curiosity,
        humor=humor,
        conflito=conflict,
        suspense=suspense,
        autoridade=authority,
        engajamento=engagement,
        qualidade=quality,
        densidade=density,
    )


class HumanAttentionEngine:
    def __init__(self, texto, inicio_bloco=False):
        self.texto_original = texto
        self.texto = normalize_text(texto)
        self.inicio_bloco = inicio_bloco

    def run_simulation(self):
        breakdown = score_text(self.texto_original, self.inicio_bloco)
        score = breakdown.viral_score

        scroll_stop = min(
            99,
            25
            + breakdown.curiosidade
            + breakdown.autoridade
            + breakdown.engajamento
            + int(breakdown.choque / 2),
        )
        ret_3s = min(96, scroll_stop - 5 + breakdown.emocao + int(breakdown.suspense / 2))
        ret_10s = min(90, ret_3s - 12 + breakdown.conflito + breakdown.suspense + int(breakdown.densidade / 2))
        ret_20s = min(82, ret_10s - 10 + int(breakdown.autoridade / 2) + int(breakdown.humor / 3))
        ret_30s = min(72, ret_20s - 10 + int(breakdown.engajamento / 3))

        if breakdown.qualidade < 0:
            scroll_stop = max(0, int(scroll_stop / 2))
            ret_3s = max(0, int(ret_3s / 2))

        motivo = "Densidade informacional"
        if breakdown.curiosidade >= max(breakdown.emocao, breakdown.conflito, breakdown.suspense):
            motivo = "Curiosidade e lacuna cognitiva"
        if breakdown.conflito > breakdown.curiosidade:
            motivo = "Conflito e tensao narrativa"
        if breakdown.emocao > breakdown.conflito and breakdown.emocao > breakdown.curiosidade:
            motivo = "Impacto emocional"
        if breakdown.choque >= max(breakdown.emocao, breakdown.curiosidade, breakdown.conflito):
            motivo = "Choque e ruptura de expectativa"
        if breakdown.suspense > breakdown.curiosidade and breakdown.suspense > breakdown.emocao:
            motivo = "Suspense e promessa de revelacao"
        if breakdown.humor >= 18:
            motivo = "Humor com potencial de replay"
        if breakdown.engajamento >= 20:
            motivo = "Potencial de comentarios"

        return {
            "score_final": score,
            "breakdown": breakdown.as_dict(),
            "keywords": extract_keyword_hits(self.texto_original),
            "simulacao": {
                "para_o_scroll": f"{int(scroll_stop)}%",
                "retencao_3s": f"{int(ret_3s)}%",
                "retencao_10s": f"{int(ret_10s)}%",
                "retencao_20s": f"{int(ret_20s)}%",
                "retencao_30s": f"{int(ret_30s)}%",
                "potencial_share": "Alto" if breakdown.engajamento >= 20 else ("Medio" if breakdown.engajamento > 0 else "Baixo"),
            },
            "motivo_principal": motivo,
        }
