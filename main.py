import os
import time

from analyzer import analisar_transcricao
from cinema_engine import prepare_source_file, rank_cinema_scenes
from clipper import gerar_corte
from config import CLIPS, DOWNLOADS, EXPORTS, LOGS, MAX_CLIPS_PER_VIDEO, SCAN_INTERVAL_SECONDS, TRANSCRIPTS
from downloader import buscar_e_selecionar_video
from logger import logger
from opportunity_bank import record_clip
from transcriber import transcrever_audio
from wizard import run_intelligent_wizard


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_PATH = os.path.join(BASE_DIR, DOWNLOADS)
TRANSCRIPT_PATH = os.path.join(BASE_DIR, TRANSCRIPTS)
CLIPS_PATH = os.path.join(BASE_DIR, CLIPS)
LOGS_PATH = os.path.join(BASE_DIR, LOGS)
EXPORTS_PATH = os.path.join(BASE_DIR, EXPORTS)


def ensure_directories() -> None:
    for path in (DOWNLOAD_PATH, TRANSCRIPT_PATH, CLIPS_PATH, LOGS_PATH, EXPORTS_PATH):
        os.makedirs(path, exist_ok=True)


def _processar_video(video_path: str, transcript_path: str, clips_path: str, loop_id: int, content_plan) -> bool:
    srt_path = transcrever_audio(video_path, transcript_path)
    if not srt_path:
        logger.warning("Transcricao indisponivel. Pulando video.")
        return False

    if getattr(content_plan, "is_cinema", False):
        rank_cinema_scenes(srt_path, threshold=content_plan.clip_threshold)

    cortes_detectados = analisar_transcricao(srt_path, content_plan=content_plan)
    if not cortes_detectados:
        logger.info("Conteudo sem picos fortes de retencao. Descartando video.")
        return False

    for index, corte in enumerate(cortes_detectados[:MAX_CLIPS_PER_VIDEO], start=1):
        output_path = os.path.join(clips_path, f"corte_viral_{loop_id}_pico{index}.mp4")
        gerar_corte(
            video_path=video_path,
            start_time=corte["start_time"],
            duracao=corte["duracao"],
            output_path=output_path,
            corte=corte,
            project_dir=BASE_DIR,
        )
        record_clip(BASE_DIR, corte, output_path, approved=True)
    return True


def _rotina_cinema(content_plan) -> None:
    project_dir = content_plan.project_dir or BASE_DIR
    source_path = prepare_source_file(project_dir, content_plan.source_path)
    if not source_path:
        return

    transcript_path = os.path.join(project_dir, "Legendas")
    clips_path = os.path.join(project_dir, "Shorts")
    os.makedirs(transcript_path, exist_ok=True)
    os.makedirs(clips_path, exist_ok=True)
    logger.info("Iniciando pipeline Cinema e Series com arquivo local licenciado.")
    _processar_video(source_path, transcript_path, clips_path, int(time.time()), content_plan)


def rotina_principal() -> None:
    ensure_directories()
    logger.info("=== INICIANDO AUTO CLIPPER V7 - MULTI-NICHE CONTENT DISCOVERY ENGINE ===")

    content_plan = run_intelligent_wizard(BASE_DIR)
    if content_plan.is_cinema:
        _rotina_cinema(content_plan)
        return

    while True:
        loop_id = int(time.time())
        started_at = time.time()
        query = content_plan.build_query()
        logger.info(
            "Nova varredura multi-nicho | "
            f"Nicho={content_plan.niche_name} | Objetivo={content_plan.objective_name} | Query={query}"
        )

        try:
            video_path = buscar_e_selecionar_video(query, DOWNLOAD_PATH, loop_id, content_plan=content_plan)
            if not video_path:
                time.sleep(SCAN_INTERVAL_SECONDS)
                continue

            processed = _processar_video(video_path, TRANSCRIPT_PATH, CLIPS_PATH, loop_id, content_plan)
            if not processed:
                try:
                    os.remove(video_path)
                except OSError:
                    pass
                time.sleep(SCAN_INTERVAL_SECONDS)
                continue

            elapsed = time.time() - started_at
            logger.info(f"Ciclo finalizado em {elapsed:.1f}s. Aguardando proxima varredura...\n")
        except Exception as exc:
            logger.error(f"Erro critico no loop: {exc}")

        time.sleep(SCAN_INTERVAL_SECONDS)


if __name__ == "__main__":
    rotina_principal()
11