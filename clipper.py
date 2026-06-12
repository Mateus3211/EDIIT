import os
import subprocess
from typing import Dict, Optional

from logger import logger
from loop_engine import build_loop_plan, reorder_subtitles_for_loop
from renderer import render_professional_short


def _fallback_cut(video_path: str, start_time: float, duracao: float, output_path: str) -> bool:
    command = [
        "ffmpeg",
        "-y",
        "-ss",
        str(start_time),
        "-i",
        video_path,
        "-t",
        str(duracao),
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=contrast=1.15:saturation=0.9,unsharp=5:5:0.35",
        "-af",
        "asetpts=PTS-STARTPTS,loudnorm",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        output_path,
    ]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def gerar_corte(
    video_path: str,
    start_time: float,
    duracao: float,
    output_path: str,
    corte: Optional[Dict] = None,
    project_dir: Optional[str] = None,
) -> bool:
    logger.info(f"Renderizando short profissional: start={start_time:.1f}s duracao={duracao:.1f}s")

    try:
        if corte and corte.get("segments"):
            plan = build_loop_plan(corte)
            subtitles = reorder_subtitles_for_loop(corte, plan)
            render_professional_short(
                video_path=video_path,
                cut=corte,
                plan=plan,
                subtitles=subtitles,
                output_path=output_path,
                project_dir=project_dir or os.path.dirname(os.path.abspath(__file__)),
            )
            logger.info(
                "Corte finalizado com loop seamless: "
                f"hook={plan.hook_duration:.2f}s output={output_path}"
            )
            return True

        _fallback_cut(video_path, start_time, duracao, output_path)
        logger.info(f"Corte finalizado em modo fallback: {output_path}")
        return True
    except Exception as exc:
        logger.error(f"Falha ao gerar corte com FFmpeg: {exc}")
        return False
