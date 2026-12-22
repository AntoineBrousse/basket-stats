"""Lit les performances, sitemaps et informations d'exploration Bing."""

import argparse
import json
import os
import secrets
import time
import csv
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / ".bing-webmaster"
CONFIG = DOSSIER / "client.json"
CLE_API = DOSSIER / "api_key.txt"
JETON = DOSSIER / "token.json"
URI_REDIRECTION = "http://127.0.0.1:8765/callback"
AUTORISATION = "https://www.bing.com/webmasters/oauth/authorize"
JETON_URL = "https://www.bing.com/webmasters/oauth/token"
RENOUVELLEMENT_URL = "https://www.bing.com/webmasters/token"
API = "https://www.bing.com/webmaster/api.svc/json/"
SITE_PAR_DEFAUT = "https://extrapass.app/"


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--site-url",
        default=SITE_PAR_DEFAUT,
        help="Propriété Bing vérifiée (par défaut : https://extrapass.app/).",
    )
    parser.add_argument(
        "--url",
        action="append",
        default=[],
        help="URL publique à examiner. Répéter l'option pour plusieurs URL.",
    )
    parser.add_argument(
        "--all-sitemap",
        action="store_true",
        help="Examine toutes les URL du sitemap-0.xml publiées.",
    )
    parser.add_argument(
        "--submit-bing",
        action="store_true",
        help="Soumet explicitement les URL données ou du sitemap à l'API Bing.",
    )
    parser.add_argument(
        "--export-json",
        help="Enregistre le rapport JSON dans ce chemin.",
    )
    parser.add_argument(
        "--export-csv",
        help="Enregistre les URL et informations de crawl en CSV.",
    )
    return parser.parse_args()


def urls_du_sitemap():
    url = "https://extrapass.app/sitemap-0.xml"
    requete = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ExtraPass-SEO-Automation/1.0",
            "Accept": "application/xml,text/xml,*/*",
        },
    )
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        import re
        xml = reponse.read().decode("utf-8")
    return re.findall(r"<loc>([^<]+)</loc>", xml)


def exporter(rapport, chemin_json=None, chemin_csv=None):
    if chemin_json:
        cible = Path(chemin_json)
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_text(json.dumps(rapport, ensure_ascii=False, indent=2))
    if chemin_csv:
        cible = Path(chemin_csv)
        cible.parent.mkdir(parents=True, exist_ok=True)
        lignes = [
            {
                "url": item["url"],
                **(item["crawlInfo"] or {"note": item["note"]}),  # inspection différée : pas d'infos de crawl
            }
            for item in rapport["urls"]
        ]
        colonnes = sorted({key for ligne in lignes for key in ligne})
        with cible.open("w", newline="", encoding="utf-8") as fichier:
            writer = csv.DictWriter(fichier, fieldnames=colonnes)
            writer.writeheader()
            writer.writerows(lignes)


def requete_form(url, valeurs):
    corps = urllib.parse.urlencode(valeurs).encode()
    requete = urllib.request.Request(
        url,
        data=corps,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            return json.load(reponse)
    except urllib.error.HTTPError as erreur:
        detail = erreur.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Échec de l'authentification Bing (HTTP {erreur.code}) : {detail}"
        ) from erreur


def obtenir_code(client_id):
    etat = secrets.token_urlsafe(24)
    params = urllib.parse.urlencode(
        {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": URI_REDIRECTION,
            "scope": "webmaster.read",
            "state": etat,
        }
    )
    url = f"{AUTORISATION}?{params}"
    resultat = {}

    class Callback(BaseHTTPRequestHandler):
        def do_GET(self):
            if urllib.parse.urlparse(self.path).path != "/callback":
                self.send_error(404)
                return
            params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if params.get("state", [None])[0] != etat:
                resultat["erreur"] = "La réponse OAuth n'a pas le bon état."
            elif "error" in params:
                resultat["erreur"] = params["error"][0]
            else:
                resultat["code"] = params.get("code", [None])[0]

            message = (
                "Autorisation Bing reçue. Tu peux fermer cet onglet."
                if "code" in resultat
                else "Autorisation Bing échouée. Reviens au terminal."
            )
            contenu = message.encode()
            self.send_response(200 if "code" in resultat else 400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(contenu)))
            self.end_headers()
            self.wfile.write(contenu)

        def log_message(self, format, *args):
            return

    serveur = HTTPServer(("127.0.0.1", 8765), Callback)
    serveur.timeout = 300
    print("Autorise l'accès Bing dans le navigateur (attente maximale : 5 minutes).")
    webbrowser.open(url)
    try:
        serveur.handle_request()
    finally:
        serveur.server_close()

    if "erreur" in resultat:
        raise RuntimeError(f"Autorisation Bing refusée : {resultat['erreur']}")
    if not resultat.get("code"):
        raise TimeoutError("Aucune réponse OAuth reçue après 5 minutes.")
    return resultat["code"]


def authentifier(config):
    DOSSIER.mkdir(mode=0o700, exist_ok=True)
    os.chmod(DOSSIER, 0o700)

    if CLE_API.is_file():
        os.chmod(CLE_API, 0o600)
        cle = CLE_API.read_text().strip()
        if not cle:
            raise ValueError(f"La clé API est vide : {CLE_API}")
        return {"type": "api_key", "value": cle}

    if JETON.exists():
        jeton = json.loads(JETON.read_text())
        if jeton.get("expires_at", 0) > time.time() + 60:
            return {"type": "oauth", "value": jeton["access_token"]}
        refresh_token = jeton.get("refresh_token")
        if refresh_token:
            renouvellement = requete_form(
                RENOUVELLEMENT_URL,
                {
                    "client_id": config["client_id"],
                    "client_secret": config["client_secret"],
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            jeton.update(renouvellement)
            jeton["expires_at"] = time.time() + int(jeton["expires_in"])
            JETON.write_text(json.dumps(jeton))
            os.chmod(JETON, 0o600)
            return {"type": "oauth", "value": jeton["access_token"]}

    code = obtenir_code(config["client_id"])
    jeton = requete_form(
        JETON_URL,
        {
            "client_id": config["client_id"],
            "client_secret": config["client_secret"],
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": URI_REDIRECTION,
        },
    )
    jeton["expires_at"] = time.time() + int(jeton["expires_in"])
    JETON.write_text(json.dumps(jeton))
    os.chmod(JETON, 0o600)
    return {"type": "oauth", "value": jeton["access_token"]}


def appeler_api(identifiants, methode, site_url, url=None):
    params = {"siteUrl": site_url}
    if url:
        params["url"] = url
    entetes = {"Accept": "application/json"}
    if identifiants["type"] == "api_key":
        params["apikey"] = identifiants["value"]
    else:
        entetes["Authorization"] = f"Bearer {identifiants['value']}"
    cible = f"{API}{methode}?{urllib.parse.urlencode(params)}"
    requete = urllib.request.Request(
        cible,
        headers=entetes,
    )
    try:
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            resultat = json.load(reponse)
    except urllib.error.HTTPError as erreur:
        detail = erreur.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Échec de l'API Bing {methode} (HTTP {erreur.code}) : {detail}"
        ) from None
    return resultat.get("d", resultat)


def soumettre_bing(identifiants, site_url, urls):
    if not urls:
        return {"soumissions": [], "message": "Aucune URL à soumettre."}

    for url in urls:
        cible = urllib.parse.urlparse(url)
        if cible.scheme not in ("http", "https") or cible.netloc != "extrapass.app":
            raise ValueError(f"URL hors domaine ou invalide : {url}")

    corps = json.dumps({"siteUrl": site_url, "urlList": urls}).encode("utf-8")
    entetes = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    suffixe = ""
    if identifiants["type"] == "api_key":
        suffixe = f"?apikey={urllib.parse.quote(identifiants['value'], safe='')}"
    else:
        entetes["Authorization"] = f"Bearer {identifiants['value']}"

    requete = urllib.request.Request(
        f"{API}SubmitUrlBatch{suffixe}",
        data=corps,
        headers=entetes,
        method="POST",
    )
    try:
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            resultat = json.load(reponse)
    except urllib.error.HTTPError as erreur:
        detail = erreur.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Échec de la soumission Bing (HTTP {erreur.code}) : {detail}"
        ) from erreur
    return resultat.get("d", resultat)


def main():
    args = arguments()
    if not CLE_API.is_file() and not CONFIG.is_file():
        raise FileNotFoundError(
            f"Clé API Bing absente : {CLE_API}\n"
            "Crée une clé dans Bing Webmaster Tools > Paramètres > API Access, "
            f"puis enregistre-la dans {CLE_API}. "
            "Une configuration OAuth existante peut aussi être placée dans "
            f"{CONFIG}."
        )
    if CLE_API.is_file():
        identifiants = authentifier({})
    else:
        os.chmod(CONFIG, 0o600)
        config = json.loads(CONFIG.read_text())
        identifiants = authentifier(config)

    urls = urls_du_sitemap() if args.all_sitemap else args.url
    soumission = None
    if args.submit_bing:
        soumission = soumettre_bing(identifiants, args.site_url, urls)

    rapport = {
        "siteUrl": args.site_url,
        "performances": appeler_api(
            identifiants, "GetRankAndTrafficStats", args.site_url
        ),
        "requêtes": appeler_api(identifiants, "GetQueryStats", args.site_url),
        "pagesAvecTrafic": appeler_api(identifiants, "GetPageStats", args.site_url),
        "explorationEtIndex": appeler_api(
            identifiants, "GetCrawlStats", args.site_url
        ),
        "sitemaps": appeler_api(identifiants, "GetFeeds", args.site_url),
        "urls": [],
        "soumissionBing": soumission,
    }
    limite_atteinte = False
    for url in urls:
        if limite_atteinte:
            rapport["urls"].append(
                {
                    "url": url,
                    "crawlInfo": None,
                    "note": "Inspection différée : limite ThrottleHost Bing atteinte.",
                }
            )
            continue
        try:
            info = appeler_api(identifiants, "GetUrlInfo", args.site_url, url)
            rapport["urls"].append(
                {
                    "url": url,
                    "crawlInfo": info,
                    "note": (
                        "GetUrlInfo décrit la découverte et l'exploration, "
                        "pas un verdict d'indexation URL par URL."
                    ),
                }
            )
            time.sleep(1)
        except RuntimeError as erreur:
            if "ThrottleHost" in str(erreur) or "429" in str(erreur):
                limite_atteinte = True
                rapport["urls"].append(
                    {
                        "url": url,
                        "crawlInfo": None,
                        "note": "Inspection différée : limite ThrottleHost Bing atteinte.",
                    }
                )
            else:
                rapport["urls"].append(
                    {
                        "url": url,
                        "crawlInfo": None,
                        "note": str(erreur),
                    }
                )
    sortie = json.dumps(rapport, ensure_ascii=False, indent=2)
    print(sortie)
    exporter(rapport, args.export_json, args.export_csv)


if __name__ == "__main__":
    main()
