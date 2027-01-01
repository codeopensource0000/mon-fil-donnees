"""Vérifie les liens des nouveaux numéros, puis assemble articles.json, lu par l'appli."""
import json
import pathlib
import re
import time

from liens import tester

ICI = pathlib.Path(__file__).parent
CLES = {"id", "titre", "resume", "source", "theme", "url", "autres", "acces"}


def valider(n, nom):
    assert set(n) <= {"liste", "date", "numero", "articles"}, nom + " : champ imprévu"
    assert n["liste"] in ("revue", "carnet") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", n["date"]), nom
    assert nom == f"{n['liste']}-{n['date']}.json", nom + " : nom et contenu différents"
    for a in n["articles"]:
        assert set(a) <= CLES, nom + " : champ imprévu"
        assert all(isinstance(a[k], str) for k in ("id", "titre", "resume", "source", "theme", "url")), nom
        assert a["url"].startswith("https://"), nom + " : lien non https"


def controler(a):
    """Note l'accès. Un lien payant ou cassé cède la place à une source de recoupement ouverte."""
    etat = tester(a["url"])["etat"]
    time.sleep(1)
    if etat in ("payant", "casse"):
        for autre in a.get("autres", []):
            if autre["url"].startswith("https://") and tester(autre["url"])["etat"] == "ouvert":
                a["url"], a["source"], etat = autre["url"], autre["source"], "ouvert"
                break
    a["acces"] = etat


def main():
    tous = []
    for f in sorted((ICI / "numeros").glob("*.json"), key=lambda f: f.stem):
        n = json.loads(f.read_text(encoding="utf-8"))
        valider(n, f.name)
        nouveaux = [a for a in n["articles"] if "acces" not in a]
        for a in nouveaux:
            controler(a)
        if nouveaux:
            f.write_text(json.dumps(n, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        tous.append(n)
    tous.sort(key=lambda n: (n["date"], n["liste"]), reverse=True)
    articles = [
        {"id": a["id"], "liste": n["liste"], "date": n["date"], **{k: a[k] for k in ("titre", "resume", "source", "theme", "url", "acces")}}
        for n in tous for a in n["articles"] if a["acces"] != "casse"
    ]
    assert articles, "liste vide"
    (ICI / "articles.json").write_text(json.dumps({"articles": articles}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(articles), "articles")


if __name__ == "__main__":
    main()
