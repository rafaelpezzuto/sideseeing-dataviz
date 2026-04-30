import argparse
import os


class Config:
    """
    Classe para armazenar as configurações da aplicação.
    """

    def __init__(self, args=None):
        """
        Inicializa a configuração, opcionalmente a partir de argumentos parseados.

        Args:
            args: Argumentos da linha de comando parseados.
        """
        self.img_dir = ""
        self.csv_bbox = ""
        self.csv_mask = []
        self.mask_dir = []
        self.port = 5000
        
        if args:
            self.from_args(args)
            
    def from_args(self, args):
        """
        Popula as configurações a partir dos argumentos fornecidos.

        Args:
            args: Objeto com os argumentos parseados.
        """
        self.img_dir = args.img_dir
        self.csv_bbox = args.csv_bbox
        self.csv_mask = args.csv_mask
        self.mask_dir = args.mask_dir


def parse_args():
    """
    Realiza o parse dos argumentos da linha de comando e configura os fallbacks.

    Returns:
        args_cli: Objeto com os argumentos processados.
    """
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--img_dir", help="Diretório raiz das imagens")
    parser.add_argument("--csv_bbox", help="CSV Bbox")
    parser.add_argument("--csv_mask", action="append", help="CSV Mask")
    parser.add_argument("--mask_dir", action="append", help="Dir Mask")
    args_cli = parser.parse_args()

    # Fallback para variáveis de ambiente ou valores padrão
    img_dir = args_cli.img_dir or os.environ.get("IMG_DIR", os.path.join(BASE_DIR, "data/frames"))
    csv_bbox = args_cli.csv_bbox or os.environ.get("CSV_BBOX")
    
    csv_mask = args_cli.csv_mask or []
    if not csv_mask and os.environ.get("CSV_MASK"):
        csv_mask = os.environ.get("CSV_MASK").split(",")
    if not csv_mask:
        csv_mask = [os.path.join(BASE_DIR, "data/preds/sam3-sidewalk/detections.csv")]

    mask_dir = args_cli.mask_dir or []
    if not mask_dir and os.environ.get("MASK_DIR"):
        mask_dir = os.environ.get("MASK_DIR").split(",")
    if not mask_dir:
        mask_dir = [os.path.join(BASE_DIR, "data/preds/sam3-sidewalk")]

    args_cli.img_dir = os.path.abspath(img_dir)
    args_cli.csv_bbox = os.path.abspath(csv_bbox) if csv_bbox and os.path.exists(csv_bbox) else None
    args_cli.csv_mask = [os.path.abspath(p) for p in csv_mask if os.path.exists(p)]
    args_cli.mask_dir = [os.path.abspath(p) for p in mask_dir if os.path.isdir(p)]
    
    return args_cli
