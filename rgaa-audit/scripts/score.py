#!/usr/bin/env python3
"""Calcule les taux de conformité RGAA à partir d'une grille de résultats.

Entrée (JSON) :
{
  "site": "Nom du site ou de l'application",
  "pages": [{"id": "P01", "nom": "Accueil", "url": "/"}, ...],
  "resultats": {
    "1.1": {"P01": "C", "P02": "NC"},
    "1.2": {"P01": "NA", "P02": "NA"},
    "3.2": {"P01": "AV", "P02": "AV"},
    ...
  },
  "notes": {"1.1": "Logo sans alternative (layout)", ...}   (facultatif)
}
Statuts : C (conforme), NC (non conforme), NA (non applicable),
          AV (à vérifier : non concluable depuis le code).
Un critère absent ou une page absente d'un critère vaut AV.
Raccourci : une chaîne au lieu d'un objet applique le même statut à toutes les pages
("4.1": "NA"), et "*": {"P03": "AV"} dans un critère sert de valeur par défaut
pour les pages non listées ("10.4": {"*": "AV"}).

Calculs (méthode officielle du RGAA) :
- Statut global d'un critère : NC s'il est NC sur au moins une page ; C s'il est C
  sur au moins une page et NC nulle part ; NA s'il est NA partout.
- Taux global = critères C / (critères C + critères NC) × 100.
- Taux moyen = moyenne des taux par page (C / (C + NC) sur chaque page).
Les critères AV sont exclus du calcul : le taux est alors « provisoire » et le
nombre de critères restant à vérifier est indiqué.

Usage :
  python score.py resultats.json [--md sortie.md] [--csv grille.csv] [--grille-md grille.md]

--grille-md écrit la grille complète des 106 critères en Markdown (statuts en toutes
lettres, une colonne par page, note facultative), prête à coller dans le rapport.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALID = {"C", "NC", "NA", "AV"}
# Libellés complets pour tout ce qui est lu par un humain (tableaux, CSV) ;
# les codes courts ne servent qu'à la saisie dans resultats.json.
LABELS = {"C": "Conforme", "NC": "Non conforme", "NA": "Non applicable", "AV": "À vérifier"}


def load_criteria():
    data = json.loads((ROOT / "data" / "criteres.json").read_text(encoding="utf-8"))
    out = []
    for t in data["topics"]:
        for c in t["criteria"]:
            out.append((f"{t['number']}.{c['criterium']['number']}", t["number"], t["topic"]))
    return out


def global_status(statuses):
    s = set(statuses)
    if "NC" in s:
        return "NC"
    if "AV" in s:
        return "AV"
    if "C" in s:
        return "C"
    return "NA"


def rate(c, nc):
    return None if c + nc == 0 else 100.0 * c / (c + nc)


def fmt(r):
    return "—" if r is None else f"{r:.1f} %".replace(".", ",")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("resultats")
    ap.add_argument("--md")
    ap.add_argument("--csv")
    ap.add_argument("--grille-md")
    args = ap.parse_args()

    data = json.loads(Path(args.resultats).read_text(encoding="utf-8"))
    pages = data.get("pages") or [{"id": "P01", "nom": "Page unique"}]
    page_ids = [p["id"] for p in pages]
    res = {}
    for cid, per_page in data.get("resultats", {}).items():
        if isinstance(per_page, str):
            per_page = {pid: per_page for pid in page_ids}
        elif "*" in per_page:
            default = per_page["*"]
            per_page = {**{pid: default for pid in page_ids}, **{k: v for k, v in per_page.items() if k != "*"}}
        res[cid] = per_page
    criteria = load_criteria()

    errors = []
    for cid, per_page in res.items():
        if cid not in {c[0] for c in criteria}:
            errors.append(f"Critère inconnu : {cid}")
        for pid, st in per_page.items():
            if st not in VALID:
                errors.append(f"Statut invalide {st!r} pour {cid} / {pid} (attendu : C, NC, NA, AV)")
            if pid not in page_ids:
                errors.append(f"Page inconnue {pid!r} pour {cid}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)

    rows = []
    totals = {"C": 0, "NC": 0, "NA": 0, "AV": 0}
    by_topic = {}
    per_page_counts = {pid: {"C": 0, "NC": 0, "NA": 0, "AV": 0} for pid in page_ids}
    for cid, tnum, tname in criteria:
        statuses = [res.get(cid, {}).get(pid, "AV") for pid in page_ids]
        g = global_status(statuses)
        totals[g] += 1
        tb = by_topic.setdefault(tnum, {"nom": tname, "C": 0, "NC": 0, "NA": 0, "AV": 0})
        tb[g] += 1
        for pid, st in zip(page_ids, statuses):
            per_page_counts[pid][st] += 1
        rows.append((cid, tname, statuses, g))

    taux_global = rate(totals["C"], totals["NC"])
    page_rates = {pid: rate(v["C"], v["NC"]) for pid, v in per_page_counts.items()}
    valid_rates = [r for r in page_rates.values() if r is not None]
    taux_moyen = sum(valid_rates) / len(valid_rates) if valid_rates else None
    provisoire = totals["AV"] > 0

    if taux_global is None:
        niveau = "Indéterminé"
    elif taux_global == 100 and not provisoire:
        niveau = "Totalement conforme"
    elif taux_global >= 50:
        niveau = "Partiellement conforme"
    else:
        niveau = "Non conforme"

    md = [f"## Résultats — {data.get('site', '')}".rstrip(" —"), ""]
    md.append(f"- **Taux de conformité global : {fmt(taux_global)}**" + (" (provisoire)" if provisoire else ""))
    md.append(f"- Taux de conformité moyen : {fmt(taux_moyen)}")
    md.append(f"- Niveau de conformité{' estimé' if provisoire else ''} : **{niveau}**")
    md.append(f"- Critères conformes : {totals['C']} — non conformes : {totals['NC']} — "
              f"non applicables : {totals['NA']} — à vérifier : {totals['AV']} (sur 106)")
    if provisoire:
        md.append("")
        md.append(f"> {totals['AV']} critère(s) n'ont pas pu être conclus depuis le code et sont exclus du calcul. "
                  "Le taux définitif peut baisser une fois ces critères vérifiés sur les pages rendues.")
    md += ["", "### Par thématique", "",
           "| Thématique | Conformes | Non conformes | Non applicables | À vérifier | Taux |", "|---|---|---|---|---|---|"]
    for tnum in sorted(by_topic):
        tb = by_topic[tnum]
        md.append(f"| {tnum}. {tb['nom']} | {tb['C']} | {tb['NC']} | {tb['NA']} | {tb['AV']} | {fmt(rate(tb['C'], tb['NC']))} |")
    if len(page_ids) > 1:
        md += ["", "### Par page", "",
               "| Page | Conformes | Non conformes | Non applicables | À vérifier | Taux |", "|---|---|---|---|---|---|"]
        for p in pages:
            v = per_page_counts[p["id"]]
            md.append(f"| {p['id']} {p.get('nom', '')} | {v['C']} | {v['NC']} | {v['NA']} | {v['AV']} | {fmt(page_rates[p['id']])} |")
    out_md = "\n".join(md) + "\n"

    if args.md:
        Path(args.md).write_text(out_md, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(out_md)

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Critère", "Thématique", *[f"{p['id']} {p.get('nom', '')}".strip() for p in pages], "Statut global"])
            for cid, tname, statuses, g in rows:
                w.writerow([cid, tname, *[LABELS[x] for x in statuses], LABELS[g]])

    if args.grille_md:
        notes = data.get("notes", {})
        head = "| Critère | Global | " + " | ".join(page_ids) + " | Note |"
        sep = "|---" * (len(page_ids) + 3) + "|"
        lines = [head, sep] + [
            f"| {cid} | {LABELS[g]} | " + " | ".join(LABELS[x] for x in statuses)
            + f" | {notes.get(cid, '').replace('|', '/')} |"
            for cid, tname, statuses, g in rows]
        Path(args.grille_md).write_text("\n".join(lines) + "\n", encoding="utf-8")

    summary = {"taux_global": taux_global, "taux_moyen": taux_moyen, "niveau": niveau,
               "provisoire": provisoire, **{k.lower(): v for k, v in totals.items()}}
    if args.md:
        print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
