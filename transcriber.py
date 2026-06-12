import subprocess
import sys
import os
import glob
from logger import logger

def transcrever_audio(video_path, transcript_path):
    logger.info("Iniciando transcrição com processamento local (CPU)...")
    comando = f'{sys.executable} -m whisper "{video_path}" --model base --language Portuguese --output_format srt --output_dir "{transcript_path}" --device cpu --verbose False'
    
    try:
        subprocess.run(comando, shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        srt_file = glob.glob(f"{transcript_path}/{base_name}.srt")
        return srt_file[0] if srt_file else None
    except subprocess.CalledProcessError:
        logger.error("Falha na transcrição.")
        return None