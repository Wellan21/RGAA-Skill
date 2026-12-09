#!/usr/bin/env python3
"""Génère les fichiers de référence Markdown à partir des données officielles du RGAA.

Sources : data/criteres.json, data/methodologies.json, data/glossaire.json
(dépôt https://github.com/DISIC/accessibilite.numerique.gouv.fr, dossier RGAA/).

Sorties :
  references/criteres/NN-<thematique>.md  (critères, tests, méthodologie, cas particuliers)
  references/glossaire.md
  references/index.md                      (liste compacte des 106 critères)

Usage : python scripts/build_references.py
"""
import html
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
REFS = ROOT / "references"


def slugify(text: str) -> str:
    text = re.sub(r"[’'`]", "-", text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower())
    return text.strip("-")


def fix_links(text: str, prefix: str) -> str:
    """Réécrit les liens d'ancre du glossaire (#slug) vers glossaire.md#slug."""
    return re.sub(r"\]\(#([^)]+)\)", lambda m: f"]({prefix}glossaire.md#{m.group(1)})", text)


def html_to_md(body: str) -> str:
    body = re.sub(r"<li>\s*", "\n- ", body)
    body = re.sub(r"</?(ul|ol)>", "\n", body)
    body = re.sub(r"<code>(.*?)</code>", r"`\1`", body)
    body = re.sub(r"<a href=\"#([^\"]+)\">(.*?)</a>", r"[\2](#\1)", body)
    body = re.sub(r"<br\s*/?>", "\n", body)
    body = re.sub(r"</?p>", "\n", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = html.unescape(body)
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip()


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def render_block(p):
    """Les cas particuliers et notes mélangent texte et listes {"ul": [...]} ou {"ol": [...]}."""
    if isinstance(p, str):
        return p
    if isinstance(p, dict) and len(p) == 1 and next(iter(p)) in ("ul", "ol"):
        items = [str(i).lstrip("- ").strip() for i in next(iter(p.values()))]
        if next(iter(p)) == "ol":
            return "\n".join(f"{n}. {i}" for n, i in enumerate(items, 1))
        return "\n".join(f"- {i}" for i in items)
    return json.dumps(p, ensure_ascii=False)


def main():
    criteres = json.loads((DATA / "criteres.json").read_text(encoding="utf-8"))
    methodo = json.loads((DATA / "methodologies.json").read_text(encoding="utf-8"))
    glossary = json.loads((DATA / "glossaire.json").read_text(encoding="utf-8"))["glossary"]

    (REFS / "criteres").mkdir(parents=True, exist_ok=True)
    index_lines = [
        "# Index des 106 critères RGAA 4.1",
        "",
        "Une ligne par critère. Le détail (tests, méthodologie, cas particuliers) est dans "
        "`criteres/NN-<thematique>.md`.",
        "",
    ]

    for topic in criteres["topics"]:
        n = topic["number"]
        name = topic["topic"]
        fname = f"{n:02d}-{slugify(name)}.md"
        lines = [f"# Thématique {n} — {name}", ""]
        index_lines += [f"## {n}. {name} (`criteres/{fname}`)", ""]

        for c in topic["criteria"]:
            cr = c["criterium"]
            cid = f"{n}.{cr['number']}"
            title = fix_links(cr["title"], "../")
            lines += [f"## Critère {cid}", "", f"**{title}**", ""]
            index_lines.append(f"- **{cid}** {re.sub(r'\]\(#[^)]+\)', ']', cr['title']).replace('[', '').replace(']', '')}")

            for ref in cr.get("references", []):
                for k, v in ref.items():
                    lines.append(f"- *{k.upper()}* : {', '.join(v)}")
            lines.append("")

            for tnum, parts in cr["tests"].items():
                tid = f"{cid}.{tnum}"
                parts = as_list(parts)
                lines.append(f"### Test {tid}")
                lines.append("")
                lines.append(fix_links(parts[0], "../"))
                for p in parts[1:]:
                    lines.append(f"- {fix_links(p, '../')}")
                lines.append("")
                if tid in methodo:
                    lines.append("<details><summary>Méthodologie</summary>")
                    lines.append("")
                    lines.append(fix_links(methodo[tid], "../"))
                    lines.append("")
                    lines.append("</details>")
                    lines.append("")

            if cr.get("particularCases"):
                lines.append("**Cas particuliers**")
                lines.append("")
                for p in as_list(cr["particularCases"]):
                    lines.append(fix_links(render_block(p), "../"))
                    lines.append("")
            if cr.get("technicalNote"):
                lines.append("**Notes techniques**")
                lines.append("")
                for p in as_list(cr["technicalNote"]):
                    lines.append(fix_links(render_block(p), "../"))
                    lines.append("")

        (REFS / "criteres" / fname).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        index_lines.append("")

    (REFS / "index.md").write_text("\n".join(index_lines).rstrip() + "\n", encoding="utf-8")

    gl = ["# Glossaire RGAA 4.1", ""]
    for entry in glossary:
        slug = slugify(entry["title"])
        gl += [f'<a id="{slug}"></a>', f"## {entry['title']}", "", html_to_md(entry["body"]), ""]
    (REFS / "glossaire.md").write_text("\n".join(gl).rstrip() + "\n", encoding="utf-8")

    # Vérifie que les ancres utilisées existent dans le glossaire.
    anchors = {slugify(e["title"]) for e in glossary}
    used = set()
    for f in (REFS / "criteres").glob("*.md"):
        used |= set(re.findall(r"glossaire\.md#([a-z0-9-]+)", f.read_text(encoding="utf-8")))
    missing = sorted(used - anchors)
    print(f"Thématiques : {len(criteres['topics'])}, ancres glossaire utilisées : {len(used)}, manquantes : {len(missing)}")
    for m in missing:
        print("  manquante :", m)


if __name__ == "__main__":
    main()
