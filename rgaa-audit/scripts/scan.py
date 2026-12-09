#!/usr/bin/env python3
"""Pré-analyse statique RGAA d'un frontend (HTML, Angular, Vue, React, Svelte, Astro, gabarits serveur).

Ce script ne rend PAS de verdict : il produit des « pistes » rattachées à des critères
RGAA, avec fichier et ligne, que l'auditeur confirme ou écarte en lisant le code.
Il ne comprend que les éléments HTML natifs (et quelques composants image courants) ;
les composants maison et ceux des bibliothèques UI restent à examiner à la main.

Usage :
  python scan.py <dossier-ou-fichier> [--json sortie.json] [--md sortie.md]

Sans option, affiche le résumé Markdown sur la sortie standard.
"""
import argparse
import bisect
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

TEMPLATE_EXT = {".html", ".htm", ".vue", ".svelte", ".jsx", ".tsx", ".mdx", ".astro",
                ".twig", ".hbs", ".njk", ".php", ".erb", ".cshtml", ".razor", ".liquid"}
SCRIPT_EXT = {".js", ".ts", ".mjs"}
STYLE_EXT = {".css", ".scss", ".sass", ".less"}
SKIP_DIRS = {"node_modules", "dist", "build", ".git", "coverage", ".angular", ".next",
             ".nuxt", ".output", ".svelte-kit", "vendor", "out", ".cache", "storybook-static"}

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "source", "track", "wbr"}
IMAGE_COMPONENTS = {"image", "nuxtimg", "nuxt-img", "nuxtpicture", "v-img", "ion-img", "q-img"}
FIELD_SKIP_TYPES = {"hidden", "submit", "button", "reset", "image"}
VALID_ROLES = set("""alert alertdialog application article banner blockquote button caption cell
checkbox code columnheader combobox complementary contentinfo definition deletion dialog directory
document emphasis feed figure form generic grid gridcell group heading img insertion link list
listbox listitem log main marquee math menu menubar menuitem menuitemcheckbox menuitemradio meter
navigation none note option paragraph presentation progressbar radio radiogroup region row
rowgroup rowheader scrollbar search searchbox separator slider spinbutton status strong subscript
superscript switch tab table tablist tabpanel term textbox time timer toolbar tooltip tree
treegrid treeitem doc-abstract doc-acknowledgments doc-afterword doc-appendix doc-backlink
doc-biblioentry doc-bibliography doc-biblioref doc-chapter doc-colophon doc-conclusion doc-cover
doc-credit doc-credits doc-dedication doc-endnote doc-endnotes doc-epigraph doc-epilogue
doc-errata doc-example doc-footnote doc-foreword doc-glossary doc-glossref doc-index
doc-introduction doc-noteref doc-notice doc-pagebreak doc-pagelist doc-part doc-preface
doc-prologue doc-pullquote doc-qna doc-subtitle doc-tip doc-toc graphics-document
graphics-object graphics-symbol""".split())
GENERIC_LINK_TEXT = re.compile(
    r"^\s*(ici|cliquez ici|cliquer ici|en savoir plus|savoir plus|lire la suite|la suite|plus|"
    r"voir plus|voir|lien|d[ée]tails?|plus d'infos?|plus d’infos?|click here|here|read more|"
    r"more|learn more|link)\s*[.…!>»→]*\s*$", re.I)
AUTOCOMPLETE_HINT = re.compile(
    r"(e-?mail|courriel|mail|t[ée]l[ée]phone|phone|tel\b|mobile|portable|pr[ée]nom|firstname|"
    r"first-?name|given|nom\b|lastname|last-?name|family|surname|full-?name|name\b|username|"
    r"identifiant|login|password|mot-?de-?passe|mdp|adresse|address|street|rue|code-?postal|"
    r"postal|zip|ville|city|pays|country|naissance|birth|bday|civilit|soci[ée]t[ée]|organi[sz]ation|"
    r"company|cc-|card|carte)", re.I)
CLICK_ATTRS = {"(click)", "@click", "v-on:click", "onclick", "on:click"}
KEY_ATTRS_RE = re.compile(r"^(\(key(down|up|press)[^)]*\)|@key(down|up|press).*|v-on:key.*|"
                          r"onkey(down|up|press)|on:key(down|up|press))$", re.I)
INTERACTIVE_ROLES = {"button", "link", "checkbox", "radio", "tab", "menuitem", "switch",
                     "option", "treeitem", "menuitemcheckbox", "menuitemradio", "slider",
                     "spinbutton", "combobox", "textbox", "searchbox"}


class Tag:
    __slots__ = ("name", "raw_name", "attrs", "start", "end", "self_closing", "spread", "line")

    def __init__(self, name, attrs, start, end, self_closing, spread, line):
        self.raw_name = name
        self.name = name.lower()
        self.attrs = attrs          # nom normalisé -> (valeur ou None, dynamique: bool)
        self.start = start
        self.end = end
        self.self_closing = self_closing
        self.spread = spread
        self.line = line

    def has(self, *names):
        return any(n in self.attrs for n in names)

    def val(self, name):
        v = self.attrs.get(name)
        return None if v is None else v[0]

    def static_val(self, name):
        v = self.attrs.get(name)
        if v is None or v[1]:
            return None
        return v[0]

    def is_dynamic(self, name):
        v = self.attrs.get(name)
        return bool(v and v[1])


def normalize_attr(name):
    """Ramène les syntaxes de liaison des frameworks à un nom d'attribut HTML."""
    raw = name
    n = name
    dynamic = False
    if n.startswith("[(") and n.endswith(")]"):
        return n[2:-2].lower(), True, raw
    if n.startswith("[") and n.endswith("]"):
        n = n[1:-1]
        dynamic = True
    if n.startswith("attr."):
        n = n[5:]
    if n.startswith("v-bind:"):
        n = n[7:]
        dynamic = True
    elif n.startswith(":") and not n.startswith("::"):
        n = n[1:]
        dynamic = True
    elif n.startswith("bind:"):
        n = n[5:]
        dynamic = True
    low = n.lower()
    mapping = {"htmlfor": "for", "classname": "class", "tabindex": "tabindex",
               "autocomplete": "autocomplete", "srcset": "srcset"}
    if low in mapping:
        low = mapping[low]
    return low, dynamic, raw


_line_cache = {"text": None, "starts": []}


def line_of(text, pos):
    if _line_cache["text"] is not text:
        _line_cache["text"] = text
        _line_cache["starts"] = [0] + [m.end() for m in re.finditer(r"\n", text)]
    return bisect.bisect_right(_line_cache["starts"], pos)


def parse_tags(text):
    """Analyseur tolérant : repère les balises ouvrantes et leurs attributs,
    y compris les valeurs JSX entre accolades et les attributs Angular/Vue."""
    tags = []
    i = 0
    n = len(text)
    while True:
        i = text.find("<", i)
        if i < 0 or i + 1 >= n:
            break
        if not text[i + 1].isalpha():
            i += 1
            continue
        m = re.match(r"[A-Za-z][\w:.\-]*", text[i + 1:])
        name = m.group(0)
        j = i + 1 + len(name)
        attrs = {}
        spread = False
        ok = False
        self_closing = False
        while j < n:
            c = text[j]
            if c.isspace():
                j += 1
                continue
            if c == ">":
                ok = True
                j += 1
                break
            if c == "/" and j + 1 < n and text[j + 1] == ">":
                ok = True
                self_closing = True
                j += 2
                break
            if c == "{":
                depth, k = 0, j
                while k < n:
                    if text[k] == "{":
                        depth += 1
                    elif text[k] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    k += 1
                if text[j:k].lstrip("{ ").startswith("..."):
                    spread = True
                j = k + 1
                continue
            am = re.match(r"[^\s=>/\"'{}]+|/", text[j:])
            if not am:
                break
            aname = am.group(0)
            j += len(aname)
            if aname == "/":
                continue
            while j < n and text[j] in " \t":
                j += 1
            value = None
            vdyn = False
            if j < n and text[j] == "=":
                j += 1
                while j < n and text[j].isspace():
                    j += 1
                if j < n and text[j] in "\"'":
                    q = text[j]
                    k = text.find(q, j + 1)
                    if k < 0:
                        break
                    value = text[j + 1:k]
                    j = k + 1
                elif j < n and text[j] == "{":
                    depth, k = 0, j
                    while k < n:
                        if text[k] == "{":
                            depth += 1
                        elif text[k] == "}":
                            depth -= 1
                            if depth == 0:
                                break
                        k += 1
                    value = text[j + 1:k].strip()
                    vdyn = True
                    sv = re.fullmatch(r"\s*([\"'`])([^\"'`$]*)\1\s*", value)
                    if sv:
                        value, vdyn = sv.group(2), False
                    j = k + 1
                else:
                    vm = re.match(r"[^\s>]+", text[j:])
                    value = vm.group(0) if vm else ""
                    j += len(value)
            norm, dyn, raw = normalize_attr(aname)
            if value is not None and ("{{" in value or "${" in value):
                dyn = True
            if aname in ("v-bind", "v-bind.prop"):
                spread = True
            attrs[norm] = (value, dyn or vdyn)
            attrs.setdefault("__raw__" + raw.lower(), (value, dyn or vdyn))
        if ok:
            tags.append(Tag(name, attrs, i, j, self_closing, spread, line_of(text, i)))
            i = j
        else:
            i += 1
    return tags


def inner_content(text, tag, all_tags_by_pos=None):
    """Contenu entre la balise ouvrante et sa fermante (gère l'imbrication du même nom)."""
    if tag.self_closing or tag.name in VOID:
        return ""
    name = re.escape(tag.raw_name)
    depth = 1
    pos = tag.end
    pat = re.compile(r"<(/?)" + name + r"(?=[\s>/])", re.I)
    while True:
        m = pat.search(text, pos)
        if not m:
            return None
        if m.group(1):
            depth -= 1
            if depth == 0:
                return text[tag.end:m.start()]
        else:
            depth += 1
        pos = m.end()


def visible_text(fragment):
    """Texte approximatif d'un fragment : enlève les balises, garde les interpolations."""
    if fragment is None:
        return None
    s = re.sub(r"<!--.*?-->", "", fragment, flags=re.S)
    # mat-icon est aria-hidden par défaut : son nom de ligature n'est pas un intitulé.
    s = re.sub(r"<mat-icon(?![^>]*aria-hidden=[\"']false)[^>]*>.*?</mat-icon>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]*>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def has_named_child_image(fragment):
    """Vrai si le fragment contient une image ou une icône qui fournit un nom accessible."""
    if not fragment:
        return False
    for t in parse_tags(fragment):
        if t.name in {"img"} | IMAGE_COMPONENTS:
            alt = t.attrs.get("alt")
            if alt and (alt[1] or (alt[0] or "").strip()):
                return True
        if t.name in ("svg", "span", "i", "mat-icon") and has_accessible_name_attr(t):
            return True
    return bool(re.search(r"<svg[^>]*>.*?<title[\s>]", fragment, re.S | re.I))


def has_accessible_name_attr(tag):
    for a in ("aria-label", "aria-labelledby", "title"):
        if a in tag.attrs:
            v = tag.attrs[a]
            if v[1] or (v[0] or "").strip():
                return True
    return False


def blank_regions(text, patterns):
    """Remplace par des espaces (en gardant les retours à la ligne) les blocs à ignorer."""
    def repl(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    for p in patterns:
        text = re.sub(p, repl, text, flags=re.S | re.I)
    return text


def prepare(path, text):
    ext = path.suffix.lower()
    if ext in (".vue", ".svelte", ".astro"):
        text = blank_regions(text, [r"<script\b.*?</script>", r"<style\b.*?</style>"])
        if ext == ".astro":
            text = blank_regions(text, [r"\A---.*?---"])
    elif ext in (".html", ".htm"):
        text = blank_regions(text, [r"<script\b(?![^>]*type=[\"']text/(x-)?template)[^>]*>.*?</script>",
                                    r"<style\b.*?</style>"])
    text = blank_regions(text, [r"<!--.*?-->"])
    return text


def is_template_script(text):
    return bool(re.search(r"template\s*:\s*`|html`|React|from ['\"]react['\"]|jsx|<\w+[^>]*\bclassName=", text))


def scan_template(path, text, findings, ids_by_file):
    path = Path(path)
    tags = parse_tags(text)
    rel = str(path)

    def add(tag, rule, crit, msg, level="probable"):
        snippet = text[tag.start:tag.end]
        snippet = re.sub(r"\s+", " ", snippet)[:200]
        findings.append({"file": rel, "line": tag.line, "rule": rule, "criteria": crit,
                         "message": msg, "snippet": snippet, "confidence": level})

    labels_for = {}
    field_ids = {}
    static_ids = defaultdict(list)
    is_root_doc = bool(re.search(r"<html[\s>]", text, re.I))

    for t in tags:
        if t.has("id") and not t.is_dynamic("id"):
            static_ids[t.val("id")].append(t)
        if t.name == "label" and t.has("for"):
            labels_for[t.val("for")] = t

    # Un id statique est répété s'il est sur l'élément bouclé ou sur l'un de ses descendants.
    loop_ranges = []
    for t in tags:
        if t.has("*ngfor", "v-for"):
            inner = inner_content(text, t)
            loop_ranges.append((t.start, t.end + len(inner or "")))
    in_loop_ids = [t for t in tags if t.static_val("id")
                   and any(s <= t.start < e for s, e in loop_ranges)]
    def span(t):
        return t.start, t.end + len(inner_content(text, t) or "")

    def inside(t, ranges):
        return any(s < t.start < e for s, e in ranges)

    # Zones masquées (aria-hidden) et contrôles déjà nommés : un SVG qui s'y trouve n'a pas à être qualifié.
    hidden_ranges = [span(t) for t in tags if t.static_val("aria-hidden") == "true"]
    named_ranges = [span(t) for t in tags if t.name in ("button", "a") and has_accessible_name_attr(t)]

    for idv, ts in static_ids.items():
        if idv and len(ts) > 1:
            add(ts[1], "id-duplique", ["8.2"], f"ID « {idv} » présent {len(ts)} fois dans ce fichier "
                "(vérifier qu'ils ne sont pas dans des branches conditionnelles exclusives).", "possible")
    for t in in_loop_ids:
        add(t, "id-dans-boucle", ["8.2"], "ID statique sur un élément répété par une boucle : "
            "il sera dupliqué au rendu.")

    for t in tags:
        name = t.name
        role = (t.static_val("role") or "").strip().lower()
        hidden = t.static_val("aria-hidden") == "true"
        unknown = t.spread

        # --- Images (1.1, 1.2)
        if name == "img" or name in IMAGE_COMPONENTS:
            if not t.has("alt") and not has_accessible_name_attr(t) and not hidden \
                    and role not in ("presentation", "none") and not unknown:
                add(t, "img-sans-alt", ["1.1", "1.2"],
                    "Image sans attribut alt (porteuse d'information → 1.1 ; décorative → alt=\"\" pour 1.2).")
            elif t.static_val("alt") == "" and t.has("title", "aria-label", "aria-labelledby"):
                add(t, "img-deco-nommee", ["1.2"], "Image décorative (alt=\"\") avec title/aria-label : "
                    "elle n'est pas ignorée par les technologies d'assistance.")
            else:
                alt = t.static_val("alt")
                if alt and re.search(r"\.(png|jpe?g|gif|svg|webp)$|^(image|photo|img|icone|icon|logo)$", alt.strip(), re.I):
                    add(t, "alt-non-pertinent", ["1.3"], f"Alternative probablement non pertinente : « {alt} ».", "possible")
        if name == "svg" and not hidden and not unknown and not inside(t, hidden_ranges + named_ranges):
            if role != "img" and not has_accessible_name_attr(t):
                inner = inner_content(text, t) or ""
                if not re.search(r"<title[\s>]", inner, re.I):
                    add(t, "svg-non-qualifie", ["1.1", "1.2"],
                        "SVG sans aria-hidden=\"true\" (si décoratif) ni role=\"img\" + alternative (si porteur d'information).",
                        "possible")
            elif role == "img" and not has_accessible_name_attr(t):
                inner = inner_content(text, t) or ""
                if not re.search(r"<title[\s>]", inner, re.I):
                    add(t, "svg-img-sans-nom", ["1.1"], "SVG role=\"img\" sans alternative (aria-label, aria-labelledby ou <title>).")
        if name == "input" and (t.static_val("type") or "").lower() == "image" and not t.has("alt") \
                and not has_accessible_name_attr(t):
            add(t, "input-image-sans-alt", ["1.1"], "Bouton image sans alternative textuelle.")
        if name == "area" and t.has("href") and not t.has("alt") and not has_accessible_name_attr(t):
            add(t, "area-sans-alt", ["1.1"], "Zone d'image réactive sans alternative.")
        if name == "i" and not hidden:
            inner = visible_text(inner_content(text, t))
            cls = t.val("class") or ""
            if inner == "" and re.search(r"(icon|fa-|fa |bi-|material|glyph|pi-|mdi)", cls, re.I):
                add(t, "icone-police", ["1.2", "1.1"], "Icône de police sans aria-hidden=\"true\" "
                    "(ou sans alternative si elle porte une information).", "possible")
        # --- Cadres (2.1)
        if name in ("iframe", "frame") and not t.has("title") and not unknown:
            add(t, "cadre-sans-titre", ["2.1"], "Cadre sans attribut title.")

        # --- Multimédia (4.x)
        if name in ("video", "audio"):
            inner = inner_content(text, t) or ""
            if t.has("autoplay") and not t.has("muted"):
                add(t, "autoplay-son", ["4.10", "13.8"], "Média en lecture automatique sans muted : son déclenché automatiquement.")
            elif t.has("autoplay"):
                add(t, "autoplay", ["13.8"], "Vidéo en lecture automatique (même muette) : vérifier qu'elle peut être mise en pause.", "possible")
            if name == "video" and not re.search(r"<track[^>]*kind=[\"']?(captions|subtitles)", inner, re.I):
                add(t, "video-sans-soustitres", ["4.3", "4.1"], "Vidéo sans piste <track kind=\"captions\"> "
                    "(NC si la vidéo contient de la parole, sauf sous-titres incrustés).", "possible")
            if not t.has("controls"):
                add(t, "media-sans-controls", ["4.11"], "Média sans contrôles natifs : vérifier qu'un lecteur accessible au clavier est fourni.", "possible")
        if name in ("marquee", "blink"):
            add(t, "marquee", ["13.8", "8.2"], f"Élément <{name}> : contenu en mouvement non contrôlable et obsolète.")

        # --- Tableaux (5.x)
        if name == "table":
            inner = inner_content(text, t) or ""
            if role in ("presentation", "none"):
                if re.search(r"<(th|caption|thead|tfoot)[\s>]|\bscope=|\bheaders=", inner, re.I):
                    add(t, "table-presentation-donnees", ["5.8"], "Tableau de mise en forme utilisant des éléments de tableau de données.")
            else:
                if not re.search(r"<th[\s>]|role=[\"'](columnheader|rowheader)", inner, re.I):
                    add(t, "table-sans-th", ["5.6"], "Tableau sans en-têtes <th> (tableau de données → NC 5.6 ; "
                        "tableau de mise en forme → ajouter role=\"presentation\").", "possible")
                if not re.search(r"<caption[\s>]", inner, re.I) and not has_accessible_name_attr(t):
                    add(t, "table-sans-titre", ["5.4"], "Tableau sans titre associé (<caption>, aria-label…). "
                        "Le RGAA n'exige pas de titre : NC 5.4 seulement si un titre visible existe à côté "
                        "sans être associé au tableau ; sinon NA.", "possible")

        # --- Liens (6.x) et boutons (11.9)
        if name == "a":
            inner = inner_content(text, t)
            vtext = visible_text(inner)
            named = has_accessible_name_attr(t) or has_named_child_image(inner)
            if vtext == "" and not named and not unknown:
                add(t, "lien-vide", ["6.2"], "Lien sans intitulé (aucun texte, image sans alt ou nom accessible).")
            elif vtext and GENERIC_LINK_TEXT.match(vtext) and not t.has("aria-label", "aria-labelledby", "title"):
                add(t, "lien-generique", ["6.1"], f"Intitulé de lien générique « {vtext} » : explicite seulement si "
                    "son contexte (phrase, paragraphe, titre) le rend compréhensible.", "possible")
            has_href = t.has("href", "routerlink", "to", "[routerlink]")
            href = t.static_val("href")
            clicky = any(("__raw__" + c) in t.attrs for c in CLICK_ATTRS) or t.has("onclick", "@click.prevent", "(click)")
            if (not has_href or href in ("#", "javascript:void(0)", "javascript:;")) and clicky:
                add(t, "lien-bouton", ["7.1"], "Lien sans destination utilisé comme bouton : utiliser <button type=\"button\">.")
            elif not has_href and not unknown and not t.has("name", "id", "aria-current"):
                add(t, "lien-sans-href", ["7.1", "7.3"], "<a> sans href : non focusable au clavier.", "possible")
        if name == "button" or role == "button":
            inner = inner_content(text, t)
            vtext = visible_text(inner)
            slotted = re.search(r"<slot[\s>/]|\{@render|\{\s*children\s*\}|\{\s*props\.children\s*\}|<ng-content",
                                inner or "") or t.has("v-text", "v-html", "[textcontent]", "[innerhtml]", "textcontent")
            if vtext == "" and not has_accessible_name_attr(t) and not has_named_child_image(inner) and not unknown \
                    and not t.has("value") and not slotted:
                # 11.9 ne vise que les boutons d'un formulaire ; ailleurs, le défaut relève du 7.1.
                before = text[:t.start].lower()
                in_form = before.rfind("<form") > before.rfind("</form>")
                crit = ["11.9", "7.1"] if in_form else ["7.1"]
                add(t, "bouton-vide", crit, "Bouton sans intitulé (icône seule sans nom accessible).")

        # --- Éléments non natifs cliquables (7.1, 7.3)
        raw_keys = [k[7:] for k in t.attrs if k.startswith("__raw__")]
        has_click = any(k in CLICK_ATTRS or k.startswith("(click") or k.startswith("@click") or k == "onclick"
                        for k in raw_keys)
        click_handlers = " ".join(t.attrs.get("__raw__" + k, (None,))[0] or "" for k in raw_keys
                                  if k in CLICK_ATTRS or k.startswith("(click") or k.startswith("@click") or k == "onclick")
        # Un clic qui ne fait qu'arrêter la propagation (contenu d'une modale) n'est pas une action.
        only_stop = bool(click_handlers.strip()) and not re.sub(
            r"\$?event\.(stopPropagation|preventDefault)\(\)|[;\s]|\$event|e\s*=>|\(e\)\s*=>", "", click_handlers)
        if name in ("div", "span", "li", "td", "tr", "p", "img", "section", "article", "label", "i", "svg") \
                and has_click and not hidden and not only_stop:
            has_key = any(KEY_ATTRS_RE.match(k) for k in raw_keys)
            focusable = t.has("tabindex")
            if role not in INTERACTIVE_ROLES or not focusable or not has_key:
                missing = [x for x, ok in (("role", role in INTERACTIVE_ROLES), ("tabindex", focusable),
                                           ("gestion clavier", has_key)) if not ok]
                add(t, "clic-non-natif", ["7.1", "7.3"], f"<{name}> cliquable sans {', '.join(missing)} : "
                    "inaccessible au clavier et/ou non restitué. Préférer <button> ou <a href>.")

        # --- Changement de contexte (7.4)
        if name == "select":
            raw_change = [k for k in raw_keys if re.match(r"^(\(change\)|\(ngmodelchange\)|@change|v-on:change|onchange|on:change)$", k)]
            if raw_change:
                handler = t.attrs.get("__raw__" + raw_change[0], (None,))[0] or ""
                if re.search(r"navigate|router|location|href|submit|push\(|go\(", handler, re.I):
                    add(t, "select-navigation", ["7.4"], "Liste déroulante qui navigue ou soumet au changement de valeur, "
                        "sans bouton de validation.")

        # --- Éléments obligatoires (8.x)
        if name == "html":
            if not t.has("lang") and not t.has("xml:lang"):
                add(t, "html-sans-lang", ["8.3"], "Élément <html> sans attribut lang.")
            elif not t.is_dynamic("lang"):
                lang = (t.val("lang") or "").strip()
                if lang and not re.fullmatch(r"[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})*", lang) and "%" not in lang:
                    add(t, "lang-invalide", ["8.4"], f"Code de langue invalide : « {lang} ».")
        if t.has("role") and not t.is_dynamic("role"):
            for r in role.split():
                if r and r not in VALID_ROLES:
                    add(t, "role-invalide", ["8.2"], f"Rôle ARIA inexistant : « {r} ».")
        if name == "meta":
            content = (t.val("content") or "").lower().replace(" ", "")
            if (t.val("name") or "").lower() == "viewport" and (
                    "user-scalable=no" in content or "user-scalable=0" in content
                    or re.search(r"maximum-scale=(1(\.0+)?|0?\.\d+)(,|$)", content)):
                add(t, "viewport-zoom-bloque", ["10.4"], "Le viewport empêche le zoom (user-scalable=no ou maximum-scale=1).")
            if (t.val("http-equiv") or "").lower() == "refresh":
                add(t, "meta-refresh", ["13.1"], "Rafraîchissement ou redirection automatique (meta refresh).")
        if name in ("font", "center", "u", "big", "tt", "strike") or (
                t.has("align", "bgcolor", "valign") and name not in ("col", "colgroup")):
            add(t, "presentation-html", ["10.1"], f"Mise en forme par le HTML (<{name}> ou attribut de présentation) "
                "au lieu des CSS.", "possible")
        if name == "br":
            # Plusieurs <br> consécutifs = espacement par balise
            following = text[t.end:t.end + 30]
            if re.match(r"\s*<br\s*/?>", following, re.I):
                add(t, "br-espacement", ["8.9"], "Succession de <br> utilisée pour créer de l'espace.", "possible")

        # --- Contenus cachés (10.8)
        if hidden and name in ("a", "button", "input", "select", "textarea") and t.static_val("tabindex") != "-1":
            add(t, "aria-hidden-focusable", ["10.8", "7.1"], "Élément focusable masqué aux technologies d'assistance (aria-hidden=\"true\").")
        elif (hidden or t.is_dynamic("aria-hidden")) and not t.has("inert") and name not in ("svg", "i", "img"):
            inner = inner_content(text, t) or ""
            if re.search(r"<(a|button|input|select|textarea)[\s>]|tabindex=\"0\"", inner, re.I):
                dyn = " (valeur liée : vérifier l'état masqué)" if not hidden else ""
                add(t, "aria-hidden-focusable", ["10.8", "7.1"], f"Conteneur aria-hidden{dyn} qui contient des éléments "
                    "focusables : ils restent atteignables au clavier sans être restitués. Ajouter inert ou retirer du DOM.",
                    "probable" if hidden else "possible")

        # --- Composants (7.1, 8.2)
        if name == "dialog" and t.has("open") and not unknown:
            add(t, "dialog-non-modal", ["7.1", "12.8"], "<dialog open> s'affiche en non modal : le reste de la page reste "
                "accessible et le focus n'est pas contenu. Pour une modale, ouvrir par showModal().", "possible")
        if name == "button":
            inner = inner_content(text, t) or ""
            if re.search(r"<(div|p|h[1-6]|ul|ol|table|form)[\s>]", inner, re.I):
                add(t, "contenu-bouton-invalide", ["8.2"], "Élément de bloc (div, p, titre, liste…) dans un <button> : "
                    "seul du contenu phrasé y est permis. Utiliser des <span>.", "possible")
        if name in ("div", "span") and t.has("aria-label") and not role and not unknown:
            add(t, "aria-label-sans-role", ["8.2"], f"aria-label sur un <{name}> sans rôle : l'attribut n'est pas autorisé "
                "sur un élément générique et n'est pas restitué de façon fiable.", "possible")

        # --- Formulaires (11.x)
        is_field = name in ("select", "textarea") or (
            name == "input" and (t.static_val("type") or "text").lower() not in FIELD_SKIP_TYPES
            and not t.is_dynamic("type"))
        # L'attribut hidden retire le champ du rendu. Une classe display:none (hidden, d-none) aussi, mais un
        # <label> stylé qui l'active à la souris reste alors inatteignable au clavier (input file, cases maison).
        if is_field and t.has("hidden"):
            is_field = False
        elif is_field and re.search(r"(^|\s)(hidden|d-none)(\s|$)", t.static_val("class") or ""):
            is_field = False
            add(t, "champ-display-none", ["7.3", "11.1"], "Champ masqué par une classe display:none : s'il est activé par un "
                "<label> ou un bouton stylé, ce contrôle n'est pas atteignable au clavier. Masquer visuellement (sr-only) "
                "plutôt que retirer du rendu.", "possible")
        if is_field and not unknown:
            idv = t.static_val("id")
            labelled = has_accessible_name_attr(t) or (idv and idv in labels_for) or t.is_dynamic("id")
            # Angular Material : mat-form-field + mat-label associe l'étiquette au champ matInput/matSelect.
            if not labelled and t.has("matinput", "matnativecontrol") and "<mat-label" in text:
                labelled = True
            if not labelled:
                # Étiquette implicite (<label> englobant) : non reconnue par le RGAA 11.1.1, mais restituée.
                before = text[max(0, t.start - 400):t.start]
                implicit = re.search(r"<label(?![^>]*\bfor=)[^>]*>(?:(?!</label>).)*$", before, re.S | re.I)
                if implicit:
                    add(t, "etiquette-implicite", ["11.1"], "Champ dans un <label> sans for/id : liaison implicite non "
                        "listée par le test 11.1.1 ; ajouter id + for.", "possible")
                else:
                    ph = " (seul un placeholder est présent, ce n'est pas une étiquette)" if t.has("placeholder") else ""
                    add(t, "champ-sans-etiquette", ["11.1"], f"Champ de formulaire sans étiquette associée{ph}.")
            if name == "input" or name == "select":
                hint = " ".join(filter(None, [t.static_val("name"), t.static_val("id"), t.static_val("type"),
                                              t.val("formcontrolname"), t.val("v-model"), t.val("ngmodel")]))
                typ = (t.static_val("type") or "").lower()
                if not t.has("autocomplete") and (AUTOCOMPLETE_HINT.search(hint) or typ in ("email", "tel", "password")):
                    add(t, "autocomplete-manquant", ["11.13"], f"Champ relatif à l'utilisateur ({hint.strip()}) sans "
                        "attribut autocomplete.", "possible")
        if name == "label" and t.has("for") and not t.is_dynamic("for"):
            target = t.val("for")
            has_dynamic_ids = any(x.is_dynamic("id") for x in tags)
            if target and target not in static_ids and not has_dynamic_ids:
                add(t, "label-for-orphelin", ["11.1"], f"<label for=\"{target}\"> ne correspond à aucun id de ce fichier "
                    "(l'id peut être généré par un composant : vérifier).", "possible")

        # --- JSX : for au lieu de htmlFor (React ne rend pas l'association)
        if name == "label" and path.suffix.lower() in (".jsx", ".tsx") and "__raw__for" in t.attrs:
            add(t, "jsx-for", ["11.1", "8.2"], "Attribut for en JSX : React attend htmlFor, l'étiquette "
                "risque de ne pas être associée au champ.")

        # --- Annulation des actions au pointeur (13.11)
        down = [k for k in raw_keys if re.fullmatch(r"(onmousedown|ontouchstart|onpointerdown|\(mousedown\)|"
                                                    r"\(touchstart\)|\(pointerdown\)|@mousedown|@touchstart|"
                                                    r"@pointerdown|on:mousedown|on:touchstart|on:pointerdown)", k)]
        if down and not has_click:
            add(t, "action-au-pointer-down", ["13.11"], f"Action déclenchée sur {down[0]} : elle ne peut pas être "
                "annulée en relâchant hors de la cible. Utiliser click.")

        # --- Navigation (12.8)
        tab = t.static_val("tabindex")
        if tab and re.fullmatch(r"\s*[1-9]\d*\s*", tab):
            add(t, "tabindex-positif", ["12.8"], f"tabindex=\"{tab.strip()}\" positif : modifie l'ordre de tabulation.")

    # Titres : sauts de niveau dans un même fichier
    levels = [(int(t.name[1]), t) for t in tags if re.fullmatch(r"h[1-6]", t.name)]
    for (a, _), (b, tb) in zip(levels, levels[1:]):
        if b > a + 1:
            add(tb, "saut-titre", ["9.1"], f"Saut de niveau de titre h{a} → h{b} dans ce fichier.", "possible")

    generated_head = path.suffix.lower() in (".jsx", ".tsx") or "%sveltekit.head%" in text
    if is_root_doc and not generated_head:
        if not re.search(r"<!doctype\s+html", text[:500], re.I):
            findings.append({"file": rel, "line": 1, "rule": "doctype-manquant", "criteria": ["8.1"],
                             "message": "Document HTML racine sans <!DOCTYPE html>.", "snippet": "", "confidence": "probable"})
        if not re.search(r"<title[\s>]", text, re.I):
            findings.append({"file": rel, "line": 1, "rule": "title-manquant", "criteria": ["8.5"],
                             "message": "Document HTML racine sans <title> (vérifier s'il est injecté par le framework).",
                             "snippet": "", "confidence": "possible"})
        if not re.search(r"<main[\s>]|role=[\"']main", text, re.I):
            pass  # évalué au niveau du layout par l'auditeur


def scan_styles(path, text, findings):
    rel = str(path)
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        sel, body = m.group(1).strip(), m.group(2)
        line = line_of(text, m.start(1) + (len(m.group(1)) - len(m.group(1).lstrip())))
        replaced = ":focus" in sel and re.search(r"box-shadow\s*:\s*(?!none)|border(-color)?\s*:|outline-offset", body)
        unfocusable = all(re.search(r":not\(\[href\]\)|:active\b|::-moz-focus-inner", s) for s in sel.split(","))
        if re.search(r"outline\s*:\s*(none|0)\b", body) and not re.search(r"focus-visible", sel) and not replaced \
                and not unfocusable:
            findings.append({"file": rel, "line": line, "rule": "outline-supprime", "criteria": ["10.7"],
                             "message": f"outline supprimé sur « {sel[:80]} » : vérifier qu'un autre indicateur de focus "
                                        "visible le remplace (box-shadow, bordure, :focus-visible).",
                             "snippet": re.sub(r"\s+", " ", m.group(0))[:200], "confidence": "possible"})
        if ":hover" in sel and not re.search(r":focus", sel) and re.search(r"(display\s*:\s*(block|flex|grid)|visibility\s*:\s*visible|opacity\s*:\s*1)", body):
            findings.append({"file": rel, "line": line, "rule": "hover-seul", "criteria": ["10.14"],
                             "message": f"Contenu révélé au survol uniquement (« {sel[:80]} ») sans équivalent :focus/:focus-within.",
                             "snippet": re.sub(r"\s+", " ", m.group(0))[:200], "confidence": "possible"})
        # Les indicateurs de chargement (spinner, squelette) ne sont pas visés par le 13.8.
        loader = re.search(r"spin|load|skeleton|shimmer|progress", sel + body, re.I)
        if re.search(r"animation[^;]*infinite|animation-iteration-count\s*:\s*infinite", body) and not loader:
            findings.append({"file": rel, "line": line, "rule": "animation-infinie", "criteria": ["13.8"],
                             "message": f"Animation infinie sur « {sel[:80]} » : prévoir un moyen de l'arrêter "
                                        "(et respecter prefers-reduced-motion).",
                             "snippet": re.sub(r"\s+", " ", m.group(0))[:200], "confidence": "possible"})
        cm = re.search(r"(?<![-\w])width\s*:\s*(\d{4,})px", body)
        if cm and int(cm.group(1)) > 1000:
            findings.append({"file": rel, "line": line, "rule": "largeur-fixe", "criteria": ["10.11"],
                             "message": f"Largeur fixe de {cm.group(1)}px sur « {sel[:80]} » : risque de défilement horizontal à 320px.",
                             "snippet": re.sub(r"\s+", " ", m.group(0))[:200], "confidence": "possible"})


def scan_scripts(path, text, findings):
    rel = str(path)
    checks = [
        (r"window\.open\s*\(", "window-open", ["13.2"], "window.open : vérifier qu'il n'est pas déclenché sans action de l'utilisateur.", "possible"),
        (r"screen\.orientation\.lock", "orientation-verrouillee", ["13.9"], "Verrouillage de l'orientation de l'écran.", "probable"),
        (r"addEventListener\(\s*['\"](devicemotion|deviceorientation)", "mouvement-appareil", ["13.12"],
         "Fonctionnalité déclenchée par le mouvement de l'appareil : prévoir une alternative.", "possible"),
        (r"(setTimeout|setInterval)\([^)]*?(location\.|router\.|navigate|logout|signOut|deconnect)", "limite-temps", ["13.1"],
         "Redirection ou déconnexion temporisée : l'utilisateur doit pouvoir arrêter, prolonger ou désactiver la limite.", "possible"),
        (r"addEventListener\(\s*['\"]key(down|press|up)['\"]", "raccourci-clavier", ["12.10", "12.9"],
         "Écouteur clavier global : vérifier les raccourcis à une touche (12.10) et l'absence de piège (12.9).", "possible"),
        (r"new\s+Audio\([^)]*\)\s*\.play\(|\.play\(\)", "son-script", ["4.10"],
         "Lecture de média par script : vérifier qu'elle n'est pas automatique ou qu'elle est contrôlable.", "possible"),
    ]
    for pat, rule, crit, msg, conf in checks:
        for m in re.finditer(pat, text):
            findings.append({"file": rel, "line": line_of(text, m.start()), "rule": rule, "criteria": crit,
                             "message": msg, "snippet": re.sub(r"\s+", " ", text[m.start():m.start() + 120]),
                             "confidence": conf})

    # Routes Angular sans title : sans TitleStrategy personnalisée, la page garde le <title> de index.html (8.6).
    if re.search(r"\bRoutes\b", text) and "path:" in text:
        starts = [m.start() for m in re.finditer(r"\bpath\s*:", text)]
        for a, b in zip(starts, starts[1:] + [len(text)]):
            seg = text[a:b]
            if re.search(r"\b(component|loadComponent)\s*:", seg) and not re.search(r"\btitle\s*:", seg):
                path_val = re.match(r"path\s*:\s*['\"`]([^'\"`]*)", seg)
                findings.append({"file": rel, "line": line_of(text, a), "rule": "route-sans-titre", "criteria": ["8.6"],
                                 "message": f"Route « {path_val.group(1) if path_val else '?'} » sans title : vérifier "
                                            "qu'un TitleStrategy ou Title.setTitle() donne un titre propre à la page.",
                                 "snippet": re.sub(r"\s+", " ", seg[:120]), "confidence": "possible"})


def iter_files(root):
    root = Path(root)
    if root.is_file():
        yield root
        return
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        if p.is_file() and (p.suffix.lower() in TEMPLATE_EXT | SCRIPT_EXT | STYLE_EXT):
            if re.search(r"\.(spec|test|stories)\.", p.name) or p.name.endswith(".d.ts") or p.name.endswith(".min.js"):
                continue
            yield p


def detect_framework(root):
    root = Path(root)
    pkg = root / "package.json"
    found = []
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            for key, label in (("@angular/core", "Angular"), ("nuxt", "Nuxt"), ("vue", "Vue"),
                               ("next", "Next.js"), ("react", "React"), ("@sveltejs/kit", "SvelteKit"),
                               ("svelte", "Svelte"), ("astro", "Astro"), ("lit", "Lit"),
                               ("@angular/material", "Angular Material"), ("primeng", "PrimeNG"),
                               ("vuetify", "Vuetify"), ("@mui/material", "MUI"), ("element-plus", "Element Plus"),
                               ("@gouvfr/dsfr", "DSFR"), ("@codegouvfr/react-dsfr", "DSFR (React)"),
                               ("bootstrap", "Bootstrap")):
                if key in deps:
                    found.append(f"{label} {deps[key]}")
        except (json.JSONDecodeError, OSError):
            pass
    return found


def to_markdown(result):
    out = ["# Pré-analyse statique RGAA", ""]
    if result["frameworks"]:
        out += [f"Framework(s) détecté(s) : {', '.join(result['frameworks'])}", ""]
    out += [f"Fichiers analysés : {result['files_scanned']} — pistes : {len(result['findings'])}", "",
            "Ces pistes sont des **candidats** à confirmer en lisant le code ; « possible » signale "
            "un risque de faux positif plus élevé.", ""]
    by_crit = defaultdict(list)
    for f in result["findings"]:
        by_crit[f["criteria"][0]].append(f)

    def key(c):
        a, b = c.split(".")
        return int(a), int(b)

    for crit in sorted(by_crit, key=key):
        out.append(f"## Critère {crit}")
        out.append("")
        for f in by_crit[crit]:
            also = f" (aussi : {', '.join(f['criteria'][1:])})" if len(f["criteria"]) > 1 else ""
            out.append(f"- `{f['file']}:{f['line']}` [{f['rule']}, {f['confidence']}]{also} — {f['message']}")
            if f["snippet"]:
                out.append(f"  `{f['snippet'].replace('`', 'ʼ')}`")
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--json")
    ap.add_argument("--md")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    root = Path(args.path)
    findings = []
    ids = {}
    count = 0
    has_main = has_skip = False
    template_count = 0
    for p in iter_files(root):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = p.relative_to(root) if root.is_dir() else p
        ext = p.suffix.lower()
        count += 1
        if ext in STYLE_EXT:
            scan_styles(rel, text, findings)
        elif ext in TEMPLATE_EXT:
            template_count += 1
            has_main = has_main or bool(re.search(r"<main[\s>]|role=[\"']main[\"']", text, re.I))
            has_skip = has_skip or bool(re.search(r"href=[\"']#(main|content|contenu)[\w-]*[\"']|skiplink|skip-link|fr-skiplinks|SkipLinks", text, re.I))
            scan_template(rel, prepare(p, text), findings, ids)
            if ext in (".vue", ".svelte", ".astro", ".html", ".htm"):
                styles = "\n".join(re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.S | re.I))
                if styles:
                    # Recalage approximatif des lignes : on analyse le fichier entier en masquant le reste
                    masked = re.sub(r"(?s)\A.*?<style\b[^>]*>|</style>.*?(?=<style\b|\Z)",
                                    lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
                    scan_styles(rel, masked, findings)
                scripts = re.sub(r"(?s)\A.*?<script\b[^>]*>|</script>.*?(?=<script\b|\Z)",
                                 lambda m: re.sub(r"[^\n]", " ", m.group(0)), text) if "<script" in text else ""
                if scripts:
                    scan_scripts(rel, scripts, findings)
            if ext in (".jsx", ".tsx"):
                scan_scripts(rel, text, findings)
        elif ext in SCRIPT_EXT:
            scan_scripts(rel, text, findings)
            if is_template_script(text):
                template_count += 1
                has_main = has_main or bool(re.search(r"<main[\s>]|role=[\"']main[\"']", text, re.I))
                has_skip = has_skip or bool(re.search(r"href=[\"']#(main|content|contenu)[\w-]*[\"']|skiplink|skip-link|fr-skiplinks|SkipLinks", text, re.I))
                scan_template(rel, blank_regions(text, [r"/\*.*?\*/", r"(?m)//[^\n]*$"]), findings, ids)

    # Constats à l'échelle du projet : les défauts les plus fréquents des SPA testées.
    if template_count >= 3:
        if not has_main:
            findings.append({"file": "(projet)", "line": 0, "rule": "main-absent", "criteria": ["9.2", "12.6"],
                             "confidence": "possible", "snippet": "",
                             "message": "Aucun <main> ni role=\"main\" dans les templates : la zone de contenu principal "
                             "n'est pas identifiée (sauf si un composant de bibliothèque le génère)."})
        if not has_skip:
            findings.append({"file": "(projet)", "line": 0, "rule": "evitement-absent", "criteria": ["12.7"],
                             "confidence": "possible", "snippet": "",
                             "message": "Aucun lien d'évitement repéré (href=\"#main…\", #content, skiplink)."})

    seen = set()
    unique = []
    for f in findings:
        k = (f["file"].replace("\\", "/") if isinstance(f["file"], str) else str(f["file"]), f["line"], f["rule"])
        if k in seen:
            continue
        seen.add(k)
        f["file"] = k[0]
        unique.append(f)

    result = {"root": str(root), "frameworks": detect_framework(root if root.is_dir() else root.parent),
              "files_scanned": count, "findings": unique}
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    md = to_markdown(result)
    if args.md:
        Path(args.md).write_text(md, encoding="utf-8")
    if not args.json and not args.md:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)
    else:
        print(f"{count} fichiers analysés, {len(unique)} pistes.")


if __name__ == "__main__":
    main()
