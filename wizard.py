"""Wizard inteligente e descoberta multi-nicho do Auto Clipper V7."""

import json
import os
import random
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

from logger import logger


NICHES: Dict[str, Dict] = {
    "1": {
        "name": "Politica",
        "keywords": ["politica brasileira", "congresso", "governo", "eleicoes", "corrupcao", "debate politico"],
        "channels": ["Jovem Pan News", "CNN Brasil", "Band Jornalismo", "UOL", "MyNews"],
        "trend_topics": ["reforma", "crise no governo", "votacao no congresso", "investigacao"],
        "emerging_topics": ["bastidores de Brasilia", "decisoes judiciais", "pautas economicas no congresso"],
        "formats": ["debate", "entrevista", "podcast", "mesa redonda", "live"],
        "signals": ["conflito", "autoridade", "choque", "engajamento"],
    },
    "2": {
        "name": "Economia",
        "keywords": ["economia", "investimentos", "juros", "bolsa", "dolar", "financas pessoais"],
        "channels": ["InfoMoney", "Bloomberg Linea", "CNN Brasil Business", "Me Poupe", "Primo Rico"],
        "trend_topics": ["selic", "inflacao", "mercado financeiro", "renda fixa", "bolsa brasileira"],
        "emerging_topics": ["criptoativos", "inteligencia artificial no mercado", "nova tributacao"],
        "formats": ["analise", "entrevista", "podcast", "noticia", "explicado"],
        "signals": ["autoridade", "curiosidade", "suspense", "engajamento"],
    },
    "3": {
        "name": "Noticias",
        "keywords": ["noticias de hoje", "urgente", "plantao", "jornalismo", "brasil agora"],
        "channels": ["CNN Brasil", "GloboNews", "Record News", "Band Jornalismo", "SBT News"],
        "trend_topics": ["plantao", "ultimas noticias", "caso em andamento", "coletiva"],
        "emerging_topics": ["novas imagens", "atualizacao do caso", "pronunciamento oficial"],
        "formats": ["noticia", "ao vivo", "entrevista", "reportagem", "coletiva"],
        "signals": ["choque", "curiosidade", "autoridade", "suspense"],
    },
    "4": {
        "name": "Tecnologia",
        "keywords": ["tecnologia", "gadgets", "startups", "seguranca digital", "apps", "inovacao"],
        "channels": ["Tecnoblog", "Canaltech", "Olhar Digital", "Loop Infinito", "Manual do Mundo"],
        "trend_topics": ["novo produto", "vazamento", "comparativo", "falha de seguranca"],
        "emerging_topics": ["computacao espacial", "chips", "automacao", "privacidade digital"],
        "formats": ["review", "analise", "explicado", "noticia", "comparativo"],
        "signals": ["curiosidade", "autoridade", "suspense", "engajamento"],
    },
    "5": {
        "name": "IA",
        "keywords": ["inteligencia artificial", "chatgpt", "openai", "ia generativa", "agentes de ia"],
        "channels": ["Canaltech", "Olhar Digital", "Filipe Deschamps", "Código Fonte TV", "IA Expert Academy"],
        "trend_topics": ["novo modelo de ia", "agentes autonomos", "automacao com ia", "ferramentas de ia"],
        "emerging_topics": ["video generativo", "multimodalidade", "ia no trabalho", "regulacao da ia"],
        "formats": ["tutorial", "analise", "noticia", "explicado", "demo"],
        "signals": ["curiosidade", "autoridade", "choque", "engajamento"],
    },
    "6": {
        "name": "Curiosidades",
        "keywords": ["curiosidades", "fatos impressionantes", "voce sabia", "misterios", "historia real"],
        "channels": ["Fatos Desconhecidos", "Voce Sabia", "Nostalgia", "Mundo Desconhecido", "Manual do Mundo"],
        "trend_topics": ["descoberta", "historia inacreditavel", "misterio explicado", "segredo revelado"],
        "emerging_topics": ["casos reais", "ciencia curiosa", "fenomenos raros"],
        "formats": ["explicado", "documentario", "lista", "historia", "react"],
        "signals": ["curiosidade", "choque", "suspense", "emocao"],
    },
    "7": {
        "name": "Motivacao",
        "keywords": ["motivacao", "disciplina", "mentalidade", "desenvolvimento pessoal", "superacao"],
        "channels": ["PrimoCast", "Joel Jota", "Pablo Marcal", "Flavio Augusto", "Camila Farani"],
        "trend_topics": ["disciplina diaria", "mudanca de vida", "alta performance", "habitos"],
        "emerging_topics": ["saude mental", "produtividade com ia", "rotina de criadores"],
        "formats": ["podcast", "palestra", "entrevista", "cortes motivacionais", "historia"],
        "signals": ["emocao", "autoridade", "curiosidade", "engajamento"],
    },
    "8": {
        "name": "Esportes",
        "keywords": ["futebol", "esportes", "mercado da bola", "analise esportiva", "bastidores"],
        "channels": ["ESPN Brasil", "TNT Sports Brasil", "ge", "UOL Esporte", "Desimpedidos"],
        "trend_topics": ["classico", "contratacao", "lesao", "treinador", "campeonato"],
        "emerging_topics": ["bastidores do vestiario", "janela de transferencia", "promessa da base"],
        "formats": ["debate", "react", "analise", "pos jogo", "entrevista"],
        "signals": ["conflito", "emocao", "humor", "engajamento"],
    },
    "9": {
        "name": "Games",
        "keywords": ["games", "gameplay", "lancamento de jogo", "review de jogo", "e-sports"],
        "channels": ["Flow Games", "The Enemy", "BRKsEDU", "Gameplayrj", "Adrenaline"],
        "trend_topics": ["novo trailer", "review", "patch", "campeonato", "bug impressionante"],
        "emerging_topics": ["jogos indie", "ia em games", "cloud gaming", "remake esperado"],
        "formats": ["gameplay", "review", "react", "noticia", "podcast"],
        "signals": ["humor", "curiosidade", "choque", "engajamento"],
    },
    "10": {
        "name": "Cinema e Series",
        "keywords": ["cinema", "series", "filmes", "documentario", "cenas marcantes"],
        "channels": [],
        "trend_topics": ["cena impactante", "dialogo forte", "plot twist", "critica"],
        "emerging_topics": ["estreia", "final explicado", "bastidores", "teoria"],
        "formats": ["cena", "review", "analise", "documentario"],
        "signals": ["emocao", "suspense", "choque", "conflito"],
        "cinema": True,
    },
}


STRATEGIES: Dict[str, Dict] = {
    "1": {
        "name": "Maximo alcance",
        "weights": {"propagation": 0.46, "engagement": 0.14, "velocity": 0.18, "exploration": 0.14, "hook": 0.08},
        "clip_threshold": 48,
    },
    "2": {
        "name": "Maxima retencao",
        "weights": {"propagation": 0.30, "engagement": 0.16, "velocity": 0.16, "exploration": 0.10, "hook": 0.28},
        "clip_threshold": 58,
    },
    "3": {
        "name": "Maximo engajamento",
        "weights": {"propagation": 0.28, "engagement": 0.34, "velocity": 0.20, "exploration": 0.08, "hook": 0.10},
        "clip_threshold": 52,
    },
    "4": {
        "name": "Crescimento rapido do canal",
        "weights": {"propagation": 0.34, "engagement": 0.20, "velocity": 0.18, "exploration": 0.20, "hook": 0.08},
        "clip_threshold": 50,
    },
    "5": {
        "name": "Equilibrio geral",
        "weights": {"propagation": 0.36, "engagement": 0.22, "velocity": 0.17, "exploration": 0.15, "hook": 0.10},
        "clip_threshold": 50,
    },
}


@dataclass
class ContentPlan:
    niche_id: str
    niche_name: str
    objective_id: str
    objective_name: str
    strategy_weights: Dict[str, float]
    keywords: List[str]
    channels: List[str]
    trend_topics: List[str]
    emerging_topics: List[str]
    formats: List[str]
    signals: List[str]
    sources: List[str]
    search_templates: List[str]
    clip_threshold: int
    is_cinema: bool = False
    work_title: Optional[str] = None
    project_dir: Optional[str] = None
    source_path: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def build_query(self) -> str:
        template = random.choice(self.search_templates)
        values = {
            "format": random.choice(self.formats or ["video"]),
            "keyword": random.choice(self.keywords or [self.niche_name]),
            "topic": random.choice((self.trend_topics + self.emerging_topics) or self.keywords or [self.niche_name]),
            "channel": random.choice(self.channels or [""]),
        }
        return template.format(**values).strip()

    def as_dict(self) -> Dict:
        return asdict(self)


def _ask_option(title: str, options: Dict[str, Dict], default: str) -> str:
    print(f"\n{title}")
    for key, data in options.items():
        print(f"{key} - {data['name']}")

    while True:
        answer = input(f"Escolha [{default}]: ").strip() or default
        if answer in options:
            return answer
        print("Opcao invalida. Tente novamente.")


def _split_terms(raw: str) -> List[str]:
    return [item.strip() for item in re.split(r"[,;]", raw or "") if item.strip()]


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip()).strip("_")
    return slug or "Projeto_Cinema"


def _cinema_project(base_dir: str, work_title: str) -> str:
    project_dir = os.path.join(base_dir, _slugify(work_title))
    for folder in ("Fonte", "Clips", "Shorts", "Thumb", "Legendas", "Exportados"):
        os.makedirs(os.path.join(project_dir, folder), exist_ok=True)
    return project_dir


def _build_sources(niche: Dict) -> List[str]:
    sources = []
    for channel in niche.get("channels", []):
        sources.append(f"canal:{channel}")
    for topic in niche.get("trend_topics", []):
        sources.append(f"trend:{topic}")
    for topic in niche.get("emerging_topics", []):
        sources.append(f"emergente:{topic}")
    return sources


def _custom_niche() -> Dict:
    keywords = _split_terms(input("Palavras-chave, separadas por virgula: "))
    channels = _split_terms(input("Canais relevantes, separados por virgula [opcional]: "))
    trend_topics = _split_terms(input("Topicos em tendencia [opcional]: "))
    emerging_topics = _split_terms(input("Assuntos emergentes [opcional]: "))
    return {
        "name": "Personalizado",
        "keywords": keywords or ["podcast", "entrevista", "noticia"],
        "channels": channels,
        "trend_topics": trend_topics or keywords,
        "emerging_topics": emerging_topics,
        "formats": ["podcast", "entrevista", "debate", "explicado", "noticia"],
        "signals": ["curiosidade", "emocao", "conflito", "engajamento"],
    }


def save_plan(base_dir: str, plan: ContentPlan) -> None:
    log_dir = os.path.join(base_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, "content_plan_v7.json")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(plan.as_dict(), file, ensure_ascii=False, indent=2)
    logger.info(f"Plano V7 salvo em {path}")


def run_intelligent_wizard(base_dir: str) -> ContentPlan:
    print("\n=== AUTO CLIPPER V7 - MULTI-NICHE CONTENT DISCOVERY ENGINE ===")
    niche_id = _ask_option("Qual tipo de conteudo deseja produzir?", NICHES | {"11": {"name": "Personalizado"}}, "5")
    niche = _custom_niche() if niche_id == "11" else dict(NICHES[niche_id])

    objective_id = _ask_option("Qual e o objetivo?", STRATEGIES, "5")
    strategy = STRATEGIES[objective_id]

    is_cinema = bool(niche.get("cinema"))
    project_dir = None
    work_title = None
    source_path = None
    if is_cinema:
        print("\nModo Cinema e Series ativado.")
        work_title = input("Qual obra deseja trabalhar? ").strip() or "Projeto_Cinema"
        project_dir = _cinema_project(base_dir, work_title)
        source_path = input("Caminho do arquivo fonte licenciado [opcional]: ").strip() or None
        logger.info(f"Estrutura de cinema criada em {project_dir}")

    search_templates = [
        '"{format}" "{keyword}" "{topic}"',
        '"{topic}" "{format}"',
        '"{keyword}" "{format}" viral',
        '"{channel}" "{topic}"' if niche.get("channels") else '"{keyword}" "{topic}"',
    ]

    plan = ContentPlan(
        niche_id=niche_id,
        niche_name=niche["name"],
        objective_id=objective_id,
        objective_name=strategy["name"],
        strategy_weights=strategy["weights"],
        keywords=niche.get("keywords", []),
        channels=niche.get("channels", []),
        trend_topics=niche.get("trend_topics", []),
        emerging_topics=niche.get("emerging_topics", []),
        formats=niche.get("formats", []),
        signals=niche.get("signals", []),
        sources=_build_sources(niche),
        search_templates=search_templates,
        clip_threshold=strategy["clip_threshold"],
        is_cinema=is_cinema,
        work_title=work_title,
        project_dir=project_dir,
        source_path=source_path,
    )
    save_plan(base_dir, plan)

    logger.info(
        "Wizard concluido | "
        f"Nicho={plan.niche_name} | Objetivo={plan.objective_name} | "
        f"Fontes={len(plan.sources)} | Keywords={', '.join(plan.keywords[:6])}"
    )
    return plan
