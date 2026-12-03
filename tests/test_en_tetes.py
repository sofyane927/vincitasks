"""Test de non-régression du DAST : en-têtes de sécurité HTTP.

Le scan OWASP ZAP a signalé l'absence de X-Content-Type-Options (règle 10021, FAIL)
et de Content-Security-Policy (règle 10038). Ce test vérifie que les en-têtes de
sécurité sont présents sur toutes les réponses, y compris les erreurs.
"""

import pytest

EN_TETES_ATTENDUS = {
    "X-Content-Type-Options": "nosniff",
    # form-action n'hérite pas de default-src (alerte ZAP 10055) : il doit être défini.
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; form-action 'none'",
    "Cache-Control": "no-store",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=()",
    "Cross-Origin-Resource-Policy": "same-origin",
}


@pytest.mark.parametrize(
    "methode, url, corps",
    [
        ("get", "/health", None),
        ("get", "/tasks", None),
        ("get", "/tasks/search?q=test", None),
        ("post", "/tasks", {"title": "Tâche"}),
        ("post", "/tasks", {}),  # erreur 400
        ("get", "/tasks/999", None),  # erreur 404 applicative
        ("get", "/route-inexistante", None),  # erreur 404 de Flask
        ("post", "/tasks/import", "- Tâche importée\n"),
    ],
)
def test_en_tetes_de_securite_sur_chaque_reponse(client, methode, url, corps):
    appel = getattr(client, methode)
    if isinstance(corps, dict):
        resp = appel(url, json=corps)
    elif corps is not None:
        resp = appel(url, data=corps)
    else:
        resp = appel(url)
    for nom, valeur in EN_TETES_ATTENDUS.items():
        assert resp.headers.get(nom) == valeur, f"{nom} absent ou incorrect sur {url}"
