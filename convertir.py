"""Transforme un numéro (document JSON de la revue ou du carnet) en fichier publiable.

Usage : python3 convertir.py revue|carnet numero.json
Seuls les champs listés ici sortent : le dépôt est public.
"""
import json
import pathlib
import re
import sys

ORDRE = {"une": 0, "decouverte": 0, "monde": 1, "demande": 1, "comprendre": 2, "actu": 2, "video": 3}


def convertir(liste, doc):
    if liste not in ("revue", "carnet"):
        raise SystemExit("liste inconnue : " + liste)
    date = doc["date"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise SystemExit("date invalide : " + date)
    articles = [
        {
            "id": f"{liste}-{it['id']}",
            "titre": it["title"],
            "resume": it.get("summary", ""),
            "source": it.get("source", ""),
            "theme": it.get("tag", ""),
            "langue": it.get("lang", ""),
            "url": it["url"],
            "autres": [{"source": s["name"], "url": s["url"]} for s in it.get("sources", []) if s.get("url")],
        }
        for it in sorted(doc.get("items", []), key=lambda it: ORDRE.get(it.get("section"), 9))
    ]
    return {"liste": liste, "date": date, "numero": doc.get("number"), "articles": articles}


if __name__ == "__main__":
    sortie = convertir(sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")))
    chemin = pathlib.Path(__file__).parent / "numeros" / f"{sortie['liste']}-{sortie['date']}.json"
    chemin.write_text(json.dumps(sortie, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(chemin, len(sortie["articles"]), "articles")
