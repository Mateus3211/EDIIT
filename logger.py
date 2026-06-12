import logging
import sys

# Configuração direta e à prova de falhas
formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(message)s', datefmt='%H:%M:%S')
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(formatter)

logger = logging.getLogger("AutoClipper")
logger.setLevel(logging.INFO)

# Evita duplicar mensagens na tela
if not logger.handlers:
    logger.addHandler(handler)