import re
import os


def slugify(name: str) -> str:
    """
    Converte uma string em um slug amigável para URLs e IDs de HTML.

    Args:
        name: String original.

    Returns:
        String formatada (ex: "Classe A" -> "classe-a").
    """
    return re.sub(r"[^a-zA-Z0-9]+", "-", str(name).strip()).strip('-').lower()


def safe_path(base_dir, rel_path):
    """
    Garante que um caminho relativo esteja dentro de um diretório base (prevenção de path traversal).

    Args:
        base_dir: Diretório base permitido.
        rel_path: Caminho relativo solicitado.

    Returns:
        Caminho absoluto se seguro, caso contrário None.
    """
    try:
        full = os.path.abspath(os.path.join(base_dir, rel_path))
        base_dir_abs = os.path.abspath(base_dir)
        
        if not full.startswith(os.path.commonpath([full, base_dir_abs])):
             return None
             
        return full
    except:
        return None
