"""VinciTasks : API de gestion de tâches (fil rouge du module CI/CD M1)."""
from flask import Flask

from app.config import Config
from app.db import init_db
from app.routes import bp

# En-têtes de sécurité ajoutés à chaque réponse (alertes du scan OWASP ZAP).
EN_TETES_SECURITE = {
    # Empêche le navigateur de deviner le type de contenu (ZAP 10021).
    "X-Content-Type-Options": "nosniff",
    # API JSON : aucune ressource à charger, aucun affichage dans un cadre (ZAP 10038),
    # aucun envoi de formulaire (form-action n'hérite pas de default-src, ZAP 10055).
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; form-action 'none'",
    # Les réponses peuvent contenir des données de tâches : jamais en cache (ZAP 10049).
    "Cache-Control": "no-store",
    # Aucune fonctionnalité sensible du navigateur n'est nécessaire (ZAP 10063).
    "Permissions-Policy": "camera=(), geolocation=(), microphone=()",
    # Les réponses ne peuvent être lues que par le même site (ZAP 90004).
    "Cross-Origin-Resource-Policy": "same-origin",
}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    init_db(app)
    app.register_blueprint(bp)

    @app.after_request
    def ajouter_en_tetes_securite(response):
        for nom, valeur in EN_TETES_SECURITE.items():
            response.headers[nom] = valeur
        return response

    return app
