from flask import Flask
from viewer.config import Config, parse_args
from viewer.data_manager import DataManager
from viewer.image_processing import Visualizer
from viewer.routes import register_routes


def create_app(args_obj=None):
    """
    Inicializa os componentes e cria a instância da aplicação Flask.

    Args:
        args_obj: Objeto opcional com argumentos (se None, faz o parse do CLI).

    Returns:
        app: Instância configurada do Flask.
    """
    if args_obj is None:
        args_obj = parse_args()

    config = Config(args_obj)

    data_manager = DataManager(config)
    data_manager.configure()

    visualizer = Visualizer(config, data_manager)

    app = Flask(__name__)
    
    # Armazena as instâncias no app para acesso nas rotas
    app.config_obj = config
    app.data_manager = data_manager
    app.visualizer = visualizer

    # Registra as rotas
    register_routes(app)
    
    return app
