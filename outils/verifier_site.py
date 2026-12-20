"""Vérifie le site construit (dist/) : liens, sitemap, langues, canonical, hreflang, redirections.

Depuis la racine du site, après `npm run build` :

    python3 outils/verifier_site.py

Renvoie un code d'erreur si un contrôle échoue. Les liens externes sont listés, pas visités.
"""

import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

DIST = Path(__file__).resolve().parents[1] / "dist"
SITE = "https://extrapass.app"
ERREURS: list[str] = []


def erreur(message: str):
    ERREURS.append(message)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = None
        self.canonical = None
        self.hreflang: dict[str, str] = {}
        self.liens: list[str] = []
        self.ids: set[str] = set()
        self.meta: dict[str, str] = {}
        self.refresh = None
        self.robots = None
        self.dans_langues = 0
        self.bascule: dict[str, str] = {}  # lien EN / FR de l'en-tête : langue -> adresse

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "nav" and "langues" in (a.get("class") or ""):
            self.dans_langues = 1
        if tag == "link":
            if a.get("rel") == "canonical":
                self.canonical = a["href"]
            elif a.get("rel") == "alternate" and "hreflang" in a:
                if a["hreflang"] in self.hreflang:
                    erreur(f"hreflang {a['hreflang']} en double")
                self.hreflang[a["hreflang"]] = a["href"]
            if a.get("href"):
                self.liens.append(a["href"])
        if tag == "meta":
            if a.get("http-equiv") == "refresh":
                self.refresh = a["content"].split("url=", 1)[1]
                self.liens.append(self.refresh)
            if a.get("name") == "robots":
                self.robots = a.get("content")
            if a.get("property"):
                self.meta[a["property"]] = a.get("content", "")
        if tag in ("a", "img", "script") and (a.get("href") or a.get("src")):
            self.liens.append(a.get("href") or a.get("src"))
            if tag == "a" and self.dans_langues and a.get("hreflang"):
                self.bascule[a["hreflang"]] = a["href"]

    def handle_endtag(self, tag):
        if tag == "nav" and self.dans_langues:
            self.dans_langues = 0


def adresse(fichier: Path) -> str:
    rel = fichier.relative_to(DIST).as_posix()
    if rel.endswith("index.html"):
        rel = rel[: -len("index.html")]
    return f"{SITE}/{rel}"


def fichier_de(url: str) -> Path | None:
    chemin = urlparse(url).path
    cible = DIST / chemin.lstrip("/")
    if chemin.endswith("/"):
        cible = cible / "index.html"
    return cible if cible.is_file() else None


def main():
    pages: dict[str, Page] = {}
    for f in sorted(DIST.rglob("*.html")):
        p = Page()
        p.feed(f.read_text())
        pages[adresse(f)] = p

    # 1. Liens internes (et ancres) : la cible doit exister dans dist/.
    externes = defaultdict(int)
    nb_liens = 0
    for url, p in pages.items():
        for lien in p.liens:
            absolu, ancre = urldefrag(urljoin(url, lien))
            if urlparse(absolu).netloc != urlparse(SITE).netloc:
                externes[absolu] += 1
                continue
            nb_liens += 1
            cible = fichier_de(absolu)
            if cible is None:
                erreur(f"lien cassé : {url} -> {lien}")
            elif ancre:
                cible_page = pages.get(adresse(cible)) if cible.suffix == ".html" else None
                if cible_page and ancre not in cible_page.ids:
                    erreur(f"ancre absente : {url} -> {lien}")

    # 2. Pages de contenu (ni 404 ni redirection) et sitemap.
    contenu = {u: p for u, p in pages.items() if p.refresh is None and not u.endswith("404.html")}
    sitemap = set(re.findall(r"<loc>([^<]+)</loc>", (DIST / "sitemap-0.xml").read_text()))
    for u in sorted(set(contenu) - sitemap):
        erreur(f"absente du sitemap : {u}")
    for u in sorted(sitemap - set(contenu)):
        erreur(f"dans le sitemap mais pas une page de contenu : {u}")

    # 3. lang, canonical, hreflang réciproques, lien EN / FR, image de partage.
    images = {}
    for u, p in contenu.items():
        attendu = "fr" if urlparse(u).path.startswith("/fr/") else "en"
        if p.lang != attendu:
            erreur(f"lang={p.lang} au lieu de {attendu} : {u}")
        if p.canonical != u:
            erreur(f"canonical {p.canonical} au lieu d'elle-même : {u}")
        if set(p.hreflang) != {"en", "fr", "x-default"}:
            erreur(f"hreflang incomplets {sorted(p.hreflang)} : {u}")
            continue
        if p.hreflang[attendu] != u:
            erreur(f"hreflang {attendu} ne pointe pas vers elle-même : {u}")
        if p.hreflang["x-default"] != p.hreflang["en"]:
            erreur(f"x-default différent de en : {u}")
        for code in ("en", "fr"):
            autre = contenu.get(p.hreflang[code])
            if autre is None:
                erreur(f"hreflang {code} vers une page inexistante : {u} -> {p.hreflang[code]}")
            elif autre.hreflang != p.hreflang:
                erreur(f"hreflang non réciproques : {u} <-> {p.hreflang[code]}")
            elif autre.lang != code:
                erreur(f"hreflang {code} vers une page en lang={autre.lang} : {p.hreflang[code]}")
        autre_lang = "fr" if attendu == "en" else "en"
        if urljoin(u, p.bascule.get(autre_lang, "")) != p.hreflang[autre_lang]:
            erreur(f"lien {autre_lang.upper()} de l'en-tête vers {p.bascule.get(autre_lang)} au lieu de {p.hreflang[autre_lang]} : {u}")
        image = p.meta.get("og:image")
        if not image or fichier_de(image) is None:
            erreur(f"image de partage absente : {u}")
        images.setdefault(attendu, set()).add(image)
        # Une image par langue : la version dans l'autre langue ne doit pas partager la même.
        autre = contenu.get(p.hreflang[autre_lang])
        if autre is not None and autre.meta.get("og:image") == image:
            erreur(f"même image de partage dans les deux langues : {u}")

    # 4. Redirections des anciennes adresses : vers une page de contenu, en noindex.
    redirections = {u: p for u, p in pages.items() if p.refresh is not None}
    for u, p in redirections.items():
        cible = urljoin(u, p.refresh)
        if cible not in contenu:
            erreur(f"redirection vers une page inexistante : {u} -> {cible}")
        if p.robots != "noindex":
            erreur(f"redirection sans noindex : {u}")

    print(f"{len(contenu)} pages de contenu, {len(redirections)} redirections, {nb_liens} liens internes vérifiés")
    for u, p in sorted(redirections.items()):
        print(f"  redirection {urlparse(u).path} -> {p.refresh}")
    print(f"liens externes (non visités) : {', '.join(sorted(externes))}")
    print(f"images de partage : {dict((k, sorted(v)) for k, v in images.items())}")
    if ERREURS:
        print(f"\n{len(ERREURS)} problème(s) :")
        for e in ERREURS:
            print("  -", e)
        sys.exit(1)
    print("\nTout est bon : aucun lien cassé, hreflang réciproques, sitemap complet.")


if __name__ == "__main__":
    main()
