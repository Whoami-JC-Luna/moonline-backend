"""Logger `moonline.seguridad`: eventos de seguridad, nunca contraseñas ni tokens."""

import logging

FORMATO = "%(asctime)s %(levelname)-8s %(name)s | %(message)s"


def configurar_logging(nivel: int = logging.INFO) -> None:
    logging.basicConfig(level=nivel, format=FORMATO)
    logging.getLogger("moonline.seguridad").setLevel(logging.INFO)
