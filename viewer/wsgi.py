import os

"""
Ponto de entrada para servidores WSGI (como Gunicorn).
"""

from viewer.app import create_app

# Inicializa a aplicação usando as configurações padrão (CLI ou ENV)
application = create_app()


if __name__ == "__main__":
    application.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
