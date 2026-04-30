import os
import glob
import io
import numpy as np
from PIL import Image
from functools import lru_cache
from scipy.ndimage import label, find_objects
from viewer.utils import slugify


class Visualizer:
    """
    Responsável pelo processamento de imagens, máscaras e geração de visualizações.
    """

    def __init__(self, config, data_manager):
        """
        Inicializa o Visualizer.

        Args:
            config: Objeto de configuração.
            data_manager: Instância do DataManager para acessar dados e cores.
        """
        self.config = config
        self.data_manager = data_manager

    @lru_cache(maxsize=2048)
    def get_mask_file_path_cached(self, image_path, preferred_base=None, strict_preferred=False):
        """
        Versão com cache da busca pelo caminho do arquivo de máscara.
        """
        return self.get_mask_file_path(image_path, preferred_base, strict_preferred)

    def get_mask_file_path(self, image_path, preferred_base=None, strict_preferred=False):
        """
        Localiza o arquivo de máscara correspondente a uma imagem.

        Args:
            image_path: Caminho da imagem original.
            preferred_base: Diretório base preferencial para buscar a máscara.
            strict_preferred: Se True, busca apenas no diretório preferencial.

        Returns:
            Caminho completo do arquivo de máscara ou None se não encontrado.
        """
        base_mask_dirs = []
        for md in self.config.mask_dir:
            base_mask_dirs.append(md)
        
        if preferred_base and preferred_base not in base_mask_dirs:
            base_mask_dirs.insert(0, preferred_base)
        elif preferred_base and strict_preferred:
            base_mask_dirs = [preferred_base]

        img_rel = os.path.relpath(image_path, self.config.img_dir)
        mask_rel = os.path.splitext(img_rel)[0] + "_mask.png"

        for base in base_mask_dirs:
            full_path = os.path.normpath(os.path.join(base, mask_rel))
            if os.path.exists(full_path):
                return full_path
        
        # Fallback para busca recursiva se não achou no padrão esperado
        fname = os.path.basename(mask_rel)
        for base in base_mask_dirs:
            matches = glob.glob(os.path.join(base, "**", fname), recursive=True)
            if matches:
                return matches[0]
        
        return None

    def get_connected_components(self, mask_bool):
        """
        Identifica componentes conectados em uma máscara booleana e retorna seus bounding boxes.

        Args:
            mask_bool: Array numpy booleano da máscara.

        Returns:
            Lista de tuplas (xmin, ymin, xmax, ymax).
        """
        labeled_array, num_features = label(mask_bool)
        objects = find_objects(labeled_array)
        bboxes = []
        for i, obj in enumerate(objects):
            if obj is not None:
                ymin, ymax = obj[0].start, obj[0].stop
                xmin, xmax = obj[1].start, obj[1].stop
                bboxes.append((xmin, ymin, xmax, ymax))
        return bboxes

    @lru_cache(maxsize=1024)
    def calculate_bboxes_from_mask_cached(self, mask_path, scores_tuple, class_name):
        """
        Versão com cache do cálculo de bboxes a partir de uma máscara.
        """
        return self.calculate_bboxes_from_mask(mask_path, scores_tuple, class_name)

    def calculate_bboxes_from_mask(self, mask_path, scores_tuple, class_name):
        """
        Calcula bounding boxes para cada componente da máscara.

        Args:
            mask_path: Caminho do arquivo de máscara.
            scores_tuple: Tupla de scores para associar às detecções.
            class_name: Nome da classe.

        Returns:
            Lista de dicionários contendo bbox, score e class_name.
        """
        try:
            mask_img = Image.open(mask_path).convert("L")
            mask_np = np.array(mask_img)
            
            scores = list(scores_tuple)
            unique_vals = sorted([v for v in np.unique(mask_np) if v > 0], reverse=True)
            
            bboxes = []
            for i, val in enumerate(unique_vals):
                score = scores[i] if i < len(scores) else 0.0
                mask_bool = (mask_np == val)
                components = self.get_connected_components(mask_bool)
                for comp in components:
                    bboxes.append({
                        'bbox': comp,
                        'score': score,
                        'class_name': class_name
                    })
            return bboxes
        except Exception as e: 
            print(f"Erro bbox mask: {e}")
            return []

    def generate_mask_vis(self, image_path, filter_classes_slugs=None):
        """
        Gera uma imagem de overlay com as máscaras coloridas.

        Args:
            image_path: Caminho da imagem original.
            filter_classes_slugs: Lista de slugs de classes para filtrar a visualização.

        Returns:
            BytesIO contendo a imagem PNG do overlay, ou None.
        """
        if not os.path.exists(image_path):
            return None
            
        overlay = None
        
        # Desenha Máscaras se houver
        if self.data_manager.df_mask_all is not None:
            masks = self.data_manager.df_mask_all[self.data_manager.df_mask_all['image_path'] == image_path]
            for _, row in masks.iterrows():
                if row.get('has_mask', False):
                    cls = str(row.get('class_name', 'unknown'))
                    cls_slug = slugify(cls)
                    
                    if filter_classes_slugs is not None and cls_slug not in filter_classes_slugs:
                        continue
                        
                    preferred_base = row.get('__mask_base')
                    mpath = self.get_mask_file_path_cached(image_path, preferred_base)
                    
                    if mpath:
                        try:
                            m_img = Image.open(mpath).convert("L")
                            m_np = np.array(m_img)
                            if overlay is None:
                                overlay = np.zeros((m_np.shape[0], m_np.shape[1], 4), dtype=np.uint8)
                            
                            color = self.data_manager.colors.get(cls, (0, 255, 0))
                            mask_pixels = m_np > 0
                            # Aplica a cor da classe com opacidade total (255)
                            # A transparência final é controlada pelo frontend (CSS/JS)
                            overlay[mask_pixels] = color + (255,)
                        except Exception as e:
                            print(f"Erro ao processar máscara {mpath}: {e}")

        if overlay is not None:
            ol_img = Image.fromarray(overlay, "RGBA")
            img_io = io.BytesIO()
            ol_img.save(img_io, 'PNG')
            img_io.seek(0)
            return img_io
            
        return None
