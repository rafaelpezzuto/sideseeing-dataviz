import os
import io
import hashlib
from flask import render_template, send_file, request, abort
from PIL import Image
from viewer.utils import safe_path, slugify


def register_routes(app):
    """
    Registra todas as rotas da aplicação Flask.

    Args:
        app: Instância da aplicação Flask.
    """
    data_manager = app.data_manager
    visualizer = app.visualizer
    config = app.config_obj

    @app.route("/")
    def index():
        """
        Rota principal que renderiza a galeria e o visualizador de imagens.
        """
        selected_class = request.args.get("class_name", "all")
        selected_image = request.args.get("image", None)
        selected_index = request.args.get("index", None)

        if selected_class == "all":
            filtered_images = data_manager.images_list
        else:
            candidates = data_manager.class_to_images.get(selected_class, set())
            filtered_images = sorted(list(candidates.intersection(set(data_manager.images_list))))

        if not filtered_images: 
            return "Nenhuma imagem encontrada."
        
        selected_image_abs = filtered_images[0]
        
        if selected_index is not None:
            try:
                idx = int(selected_index) - 1
                if 0 <= idx < len(filtered_images):
                    selected_image_abs = filtered_images[idx]
            except: 
                pass
        elif selected_image:
            # Tenta encontrar a imagem pelo path relativo ou absoluto
            req_abs = os.path.normpath(os.path.join(config.img_dir, selected_image))
            if req_abs in filtered_images:
                selected_image_abs = req_abs
            else:
                # Busca por match de final de string (relativo)
                for p in filtered_images:
                    if p.endswith(selected_image):
                        selected_image_abs = p
                        break

        current_idx = filtered_images.index(selected_image_abs)
        total = len(filtered_images)
        
        # Paginação para a galeria (7 antes, 7 depois)
        prev_imgs_abs = filtered_images[max(0, current_idx - 7): current_idx]
        next_imgs_abs = filtered_images[current_idx + 1: current_idx + 8]

        def to_rel(p):
            return os.path.relpath(p, config.img_dir)

        image_rel = to_rel(selected_image_abs)
        
        # Obtém dimensões da imagem
        img_w, img_h = 800, 600
        try:
            with Image.open(selected_image_abs) as img:
                img_w, img_h = img.size
        except: 
            pass

        # Coleta Bounding Boxes do CSV geral
        bboxes = []
        if data_manager.df_bbox is not None:
            df_img = data_manager.df_bbox[data_manager.df_bbox['image_path'] == selected_image_abs]
            for _, row in df_img.iterrows():
                if row.get('has_bbox', True):
                    cls = str(row.get('class_name'))
                    xmin = row.get('x1') or row.get('xmin')
                    ymin = row.get('y1') or row.get('ymin')
                    xmax = row.get('x2') or row.get('xmax')
                    ymax = row.get('y2') or row.get('ymax')

                    # Só adiciona se tivermos coordenadas válidas para desenhar
                    if all(v is not None for v in [xmin, ymin, xmax, ymax]):
                        bboxes.append({
                            'xmin': xmin,
                            'ymin': ymin,
                            'xmax': xmax,
                            'ymax': ymax,
                            'class': cls,
                            'class_slug': slugify(cls),
                            'conf': row.get('confidence') or row.get('conf') or 0.0,
                            'color': data_manager.colors.get(cls, (255, 0, 0))
                        })

        # Coleta BBoxes derivados das Máscaras e detecta se há máscara
        has_mask = False
        if data_manager.df_mask_all is not None:
            df_m = data_manager.df_mask_all[data_manager.df_mask_all['image_path'] == selected_image_abs]
            valid_m = df_m[df_m.get('has_mask', False)]
            
            if not valid_m.empty:
                has_mask = True
                for _, row in valid_m.iterrows():
                    cls = str(row.get('class_name'))
                    preferred_base = row.get('__mask_base')
                    mpath = visualizer.get_mask_file_path_cached(selected_image_abs, preferred_base)
                    
                    if mpath:
                        scores_str = str(row.get('scores', ''))
                        scores = tuple(scores_str.split(',')) if scores_str else ()
                        m_bboxes = visualizer.calculate_bboxes_from_mask_cached(mpath, scores, cls)
                        
                        for mb in m_bboxes:
                            bx = mb['bbox']
                            bboxes.append({
                                'xmin': bx[0], 'ymin': bx[1], 'xmax': bx[2], 'ymax': bx[3],
                                'class': cls,
                                'class_slug': slugify(cls),
                                'conf': mb['score'],
                                'color': data_manager.colors.get(cls, (0, 255, 0))
                            })

        return render_template(
            "index.html",
            images=[to_rel(x) for x in filtered_images],
            classes=data_manager.classes,
            filter_classes=data_manager.filter_classes,
            class_slugs=data_manager.class_slugs,
            mask_class_slugs=data_manager.mask_class_slugs,
            selected_class=selected_class,
            current_img=image_rel,
            prev_imgs=[to_rel(x) for x in prev_imgs_abs],
            next_imgs=[to_rel(x) for x in next_imgs_abs],
            colors=data_manager.colors,
            bboxes=bboxes,
            img_w=img_w,
            img_h=img_h,
            has_mask=has_mask
        )

    @app.route("/img/<path:filename>")
    def serve_image(filename):
        """
        Serve as imagens originais do diretório configurado.
        """
        path = safe_path(config.img_dir, filename)
        if not path or not os.path.exists(path):
            abort(404)
        return send_file(path)

    @app.route("/thumbs/<path:filename>")
    def serve_thumb(filename):
        """
        Gera e serve thumbnails para a galeria.
        """
        orig_path = safe_path(config.img_dir, filename)
        if not orig_path or not os.path.exists(orig_path):
            abort(404)
        
        # Cache de thumbnail usando hash do caminho
        h = hashlib.md5(orig_path.encode()).hexdigest()
        thumb_path = os.path.join(data_manager.thumb_dir, f"{h}.jpg")
        
        if not os.path.exists(thumb_path):
            try:
                img = Image.open(orig_path)
                img.thumbnail((200, 200))
                img.save(thumb_path, "JPEG")
            except:
                return send_file(orig_path)
                
        return send_file(thumb_path)

    @app.route("/mask_vis/<path:filename>")
    def serve_mask_vis(filename):
        """
        Gera dinamicamente e serve o overlay de máscaras.
        """
        image_path = safe_path(config.img_dir, filename)
        if not image_path:
            abort(404)
            
        # Filtros aplicados via query string
        classes_str = request.args.get('classes', '')
        classes_qs = sorted([c for c in classes_str.split(',') if c])
        
        # Identificador único para o cache da visualização
        h_base = hashlib.md5(image_path.encode()).hexdigest()
        h_filter = hashlib.md5("".join(classes_qs).encode()).hexdigest()[:8]
        cache_path = os.path.join(data_manager.cache_vis_dir, f"{h_base}_{h_filter}.png")
        
        if os.path.exists(cache_path):
            return send_file(cache_path)
            
        img_io = visualizer.generate_mask_vis(image_path, filter_classes_slugs=classes_qs)
        
        if not img_io:
            # Retorna um pixel PNG transparente se não houver máscaras
            empty_png = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
            return send_file(io.BytesIO(empty_png), mimetype='image/png')
            
        # Salva no cache antes de retornar
        try:
            with open(cache_path, "wb") as f:
                f.write(img_io.getvalue())
        except: 
            pass
        
        img_io.seek(0)
        return send_file(img_io, mimetype='image/png')
