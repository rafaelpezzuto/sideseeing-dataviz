import os
import random
import pandas as pd
from viewer.utils import slugify


class DataManager:
    """
    Gerencia o carregamento, processamento e indexação dos dados (CSVs e caminhos de imagens).
    """

    def __init__(self, config):
        """
        Inicializa o DataManager com as configurações da aplicação.

        Args:
            config: Objeto de configuração contendo caminhos de diretórios e CSVs.
        """
        self.config = config
        self.df_bbox = None
        self.df_mask_all = None
        self.class_to_images = {}
        self.images_list = []
        self.classes = []
        self.classes_mask = []
        self.filter_classes = []
        self.colors = {}
        self.class_slugs = []
        self.mask_class_slugs = []
        self.thumb_dir = ""
        self.cache_vis_dir = ""

    def load_df(self, csv_path, is_mask_csv=False):
        """
        Carrega um DataFrame a partir de um arquivo CSV e normaliza as colunas necessárias.

        Args:
            csv_path: Caminho para o arquivo CSV.
            is_mask_csv: Booleano indicando se o CSV contém dados de máscaras de segmentação.

        Returns:
            df: DataFrame carregado e processado, ou None se houver erro.
        """
        if not csv_path or not os.path.exists(csv_path):
            return None

        try:
            df = pd.read_csv(csv_path)
        except Exception as e:
            print(f"Erro ao ler CSV {csv_path}: {e}")
            return None
        
        if is_mask_csv:
            if 'prompt' in df.columns and 'class_name' not in df.columns:
                df['class_name'] = df['prompt']

            if 'class_name' in df.columns:
                df['class_name'] = df['class_name'].astype(str).str.strip()
            
            if 'relative_path' in df.columns:
                df['image_path'] = df['relative_path'].apply(
                    lambda x: os.path.normpath(os.path.join(self.config.img_dir, str(x)))
                )
            elif 'image_name' in df.columns:
                 df['image_path'] = df['image_name'].apply(
                    lambda x: os.path.normpath(os.path.join(self.config.img_dir, str(x)))
                 )
            else:
                return None

            if 'num_detections' in df.columns:
                df['num_detections'] = pd.to_numeric(df['num_detections'], errors='coerce').fillna(0)
                df['has_mask'] = df['num_detections'] > 0
            else:
                df['has_mask'] = df.get('scores', '').astype(str).str.len() > 0
        else:
            def clean_path(p):
                folder = os.path.basename(os.path.dirname(str(p)))
                fname = os.path.basename(str(p))
                return os.path.normpath(os.path.join(self.config.img_dir, folder, fname))

            if 'image' in df.columns:
                df['image_path'] = df['image'].apply(clean_path)

            if 'class_name' in df.columns:
                df['class_name'] = df['class_name'].astype(str).str.strip()

            if 'has_bbox' not in df.columns:
                if 'class_name' in df.columns:
                    df['has_bbox'] = df['class_name'] != 'no_detection'
                else:
                    df['has_bbox'] = True 

        return df

    def configure(self):
        """
        Configura o DataManager carregando todos os CSVs, indexando as classes e gerando cores.
        Também prepara os diretórios de cache.
        """
        print(f"Iniciando OTIMIZADO com IMG_DIR: {self.config.img_dir}")

        # Carrega CSV de bounding boxes
        self.df_bbox = self.load_df(self.config.csv_bbox, is_mask_csv=False)

        # Carrega CSVs de máscaras
        mask_dfs = []
        for idx, csv_path in enumerate(self.config.csv_mask):
            dfm = self.load_df(csv_path, is_mask_csv=True)
            if dfm is not None:
                if idx < len(self.config.mask_dir):
                    preferred_base = self.config.mask_dir[idx]
                else:
                    preferred_base = os.path.dirname(csv_path)
                dfm['__mask_base'] = preferred_base
                mask_dfs.append(dfm)

        if mask_dfs:
            try:
                self.df_mask_all = pd.concat(mask_dfs, ignore_index=True)
                if 'has_mask' in self.df_mask_all.columns:
                    self.df_mask_all['has_mask'] = self.df_mask_all['has_mask'].fillna(False)
            except Exception:
                self.df_mask_all = None

        # Coleta todas as classes e imagens únicas
        all_classes = set()
        all_images = set()

        if self.df_bbox is not None:
            if 'class_name' in self.df_bbox.columns:
                all_classes.update(self.df_bbox['class_name'].unique().tolist())
            else:
                # Se não tem class_name, presume-se formato wide (colunas são as classes)
                exclude = {'image', 'image_path', 'has_bbox', 'relative_path', 'image_name'}
                cols = [c for c in self.df_bbox.columns if c not in exclude]
                all_classes.update(cols)
            if 'image_path' in self.df_bbox.columns:
                all_images.update(self.df_bbox['image_path'].unique().tolist())

        self.classes_mask = []
        if self.df_mask_all is not None:
            valid_masks = self.df_mask_all[self.df_mask_all.get('has_mask', True)]
            if 'class_name' in valid_masks.columns:
                self.classes_mask = valid_masks['class_name'].unique().tolist()
                all_classes.update(self.classes_mask)
            if 'image_path' in self.df_mask_all.columns:
                all_images.update(self.df_mask_all['image_path'].unique().tolist())

        if 'no_detection' in all_classes:
            all_classes.remove('no_detection')

        # Finaliza listas de classes e imagens
        self.classes = sorted([str(c) for c in list(all_classes)])
        self.images_list = sorted([p for p in all_images if os.path.exists(p)])
        self.class_to_images = {c: set() for c in self.classes}

        # Indexa quais imagens pertencem a cada classe
        print("Indexando classes...")
        if self.df_bbox is not None:
            if 'class_name' in self.df_bbox.columns:
                for cls, group in self.df_bbox.groupby('class_name'):
                    cls_str = str(cls).strip()
                    if cls_str in self.class_to_images:
                        self.class_to_images[cls_str].update(group['image_path'])
            else:
                exclude = {'image', 'image_path', 'has_bbox', 'relative_path', 'image_name'}
                cols = [c for c in self.df_bbox.columns if c not in exclude]
                for cls in cols:
                    if cls in self.class_to_images:
                        # Considera imagens onde o valor da coluna da classe é > 0 ou True
                        try:
                            valid_images = self.df_bbox[self.df_bbox[cls].fillna(0).astype(float) > 0]['image_path']
                            self.class_to_images[cls].update(valid_images)
                        except (ValueError, TypeError):
                            # Se não for numérico, tenta como booleano ou string não vazia
                            valid_images = self.df_bbox[self.df_bbox[cls].fillna(False).astype(bool)]['image_path']
                            self.class_to_images[cls].update(valid_images)

        if self.df_mask_all is not None and 'class_name' in self.df_mask_all.columns:
            if 'has_mask' not in self.df_mask_all.columns:
                self.df_mask_all['has_mask'] = True
            valid_rows = self.df_mask_all[self.df_mask_all['has_mask'] == True]
            for cls, group in valid_rows.groupby('class_name'):
                cls_str = str(cls).strip()
                if cls_str in self.class_to_images:
                    self.class_to_images[cls_str].update(group['image_path'])
        
        print("Indexação concluída.")

        # Configurações visuais adicionais
        self.filter_classes = self.classes
        random.seed(42)
        
        self.colors = {}
        for c in self.classes:
            if c.lower() == 'sidewalk':
                self.colors[c] = (255, 165, 0)  # Laranja
            else:
                self.colors[c] = tuple(random.choices(range(50, 256), k=3))

        self.class_slugs = [(c, slugify(c)) for c in self.filter_classes]
        self.mask_class_slugs = [(c, slugify(c)) for c in self.classes_mask]

        # Configura diretórios de cache
        self.thumb_dir = os.path.join(self.config.img_dir, "thumbs")
        self.cache_vis_dir = os.path.join(self.config.img_dir, "cache_vis")
        
        os.makedirs(self.thumb_dir, exist_ok=True)
        os.makedirs(self.cache_vis_dir, exist_ok=True)
