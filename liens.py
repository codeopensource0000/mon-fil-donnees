"""Teste un lien d'article : ouvert, payant, cassé, ou indéterminé (site qui bloque les robots)."""
import html
import re
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; LinkCheck/1.0)"
# Données structurées que les sites publient eux-mêmes pour signaler un article payant.
PAYANT = re.compile(r'"isAccessibleForFree"\s*:\s*"?false"?', re.I)
LIBRE = re.compile(r'"isAccessibleForFree"\s*:\s*"?true"?', re.I)
TIER = re.compile(r'(?:article:content_tier|content_tier)"[^>]*content="(locked|metered|free)"', re.I)


def mots(page):
    page = re.sub(r"(?is)<(script|style|nav|footer|header|aside|noscript)\b.*?</\1>", " ", page)
    paras = re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", page)
    texte = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", p)) for p in paras)
    return len(texte.split())


def tester(url):
    hote = urllib.parse.urlsplit(url).netloc
    cible = url
    if hote.endswith("youtube.com") or hote == "youtu.be":
        cible = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(url, safe="")
    r = {"url": url, "hote": hote}
    try:
        req = urllib.request.Request(cible, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Accept-Language": "fr,en;q=0.8"})
        with urllib.request.urlopen(req, timeout=25) as rep:
            page = rep.read(3_000_000).decode("utf-8", "replace")
            r["code"], r["type"] = rep.status, rep.headers.get_content_type()
    except urllib.error.HTTPError as e:
        r["code"] = e.code
        r["etat"] = "casse" if e.code in (404, 410) or (cible != url and e.code == 400) else "indetermine"
        return r
    except Exception as e:  # réseau, TLS, délai
        r["etat"], r["erreur"] = "indetermine", type(e).__name__ + ": " + str(e)[:100]
        return r
    if cible != url or r["type"] != "text/html":
        r["etat"] = "ouvert"
        return r
    r["mots"] = mots(page)
    tier = TIER.search(page)
    r["tier"] = tier.group(1).lower() if tier else None
    if PAYANT.search(page) or r["tier"] == "locked":
        r["etat"] = "payant"
    elif r["tier"] == "metered":
        r["etat"] = "quota"
    elif r["mots"] >= 150 or LIBRE.search(page):
        r["etat"] = "ouvert"
    else:
        r["etat"] = "a_verifier"
    return r
