#!/usr/bin/env python3
"""Calcule le rapport de contraste entre deux couleurs (formule WCAG reprise par le RGAA).

Seuils RGAA :
- 3.2 (texte) : 4,5:1, ou 3:1 pour le texte de grande taille
  (24 px / 18,5 pt, ou 18,5 px / 14 pt en gras) ;
- 3.3 (composants d'interface et éléments graphiques porteurs d'information) : 3:1.

Couleurs acceptées : #rgb, #rrggbb, #rrggbbaa, rgb(), rgba(), hsl(), oklch() (couleurs de
Tailwind 4) et quelques noms CSS courants. Un premier plan semi-transparent est composé
avec le fond donné ; le fond, lui, doit être opaque (sinon, compose-le d'abord avec ce
qui est derrière lui).

Usage :
  python contraste.py <couleur-premier-plan> <couleur-fond> [<premier-plan> <fond> ...]
Exemple :
  python contraste.py red white "#767676" "#fff"
"""
import re
import sys

NAMED = {
    "black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000",
    "blue": "#0000ff", "gray": "#808080", "grey": "#808080", "silver": "#c0c0c0",
    "orange": "#ffa500", "yellow": "#ffff00", "purple": "#800080", "navy": "#000080",
    "maroon": "#800000", "teal": "#008080", "olive": "#808000", "lime": "#00ff00",
    "darkred": "#8b0000", "darkgreen": "#006400", "darkblue": "#00008b",
    "darkgray": "#a9a9a9", "darkgrey": "#a9a9a9", "lightgray": "#d3d3d3", "lightgrey": "#d3d3d3",
    "dimgray": "#696969", "dimgrey": "#696969", "crimson": "#dc143c", "tomato": "#ff6347",
}


def parse(color):
    c = color.strip().lower()
    c = NAMED.get(c, c)
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", c)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(x * 2 for x in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"#([0-9a-f]{6})([0-9a-f]{2})", c)
    if m:
        if m.group(2) != "ff":
            raise ValueError(f"{color} est semi-transparente : compose-la avec son fond d'abord")
        return parse("#" + m.group(1))
    m = re.fullmatch(r"(rgba?|hsla?|oklch)\(\s*([^)]*)\)", c)
    if not m:
        raise ValueError(f"Couleur non reconnue : {color}")
    fn, args = m.group(1), re.split(r"[\s,/]+", m.group(2).strip())
    if len(args) == 4:
        a = args.pop()
        alpha = float(a[:-1]) / 100 if a.endswith("%") else float(a)
        if alpha < 1:
            raise ValueError(f"{color} est semi-transparente : compose-la avec son fond d'abord")
    if len(args) != 3:
        raise ValueError(f"Couleur non reconnue : {color}")
    if fn.startswith("rgb"):
        return tuple(round(float(v[:-1]) * 2.55) if v.endswith("%") else int(float(v)) for v in args)
    if fn.startswith("hsl"):
        h, s, l = float(args[0].rstrip("deg")), float(args[1].rstrip("%")) / 100, float(args[2].rstrip("%")) / 100
        k = lambda n: (n + h / 30) % 12
        a = s * min(l, 1 - l)
        f = lambda n: l - a * max(-1, min(k(n) - 3, 9 - k(n), 1))
        return tuple(round(f(n) * 255) for n in (0, 8, 4))
    return oklch_to_rgb(*args)


def oklch_to_rgb(l, c, h):
    """OKLCH (CSS Color 4, utilisé par Tailwind 4) vers sRGB 0-255, hors gamut ramené dans [0, 1]."""
    import math
    L = float(l[:-1]) / 100 if l.endswith("%") else float(l)
    C = float(c[:-1]) / 100 * 0.4 if c.endswith("%") else float(c)
    H = math.radians(float(h.rstrip("deg")))
    a, b = C * math.cos(H), C * math.sin(H)
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)

    def gamma(v):
        v = min(max(v, 0.0), 1.0)
        return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return tuple(round(gamma(v) * 255) for v in lin)


def luminance(rgb):
    def chan(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def split_alpha(color):
    """Sépare l'opacité d'une couleur : renvoie (couleur opaque, alpha)."""
    c = color.strip().lower()
    m = re.fullmatch(r"#([0-9a-f]{6})([0-9a-f]{2})", c)
    if m:
        return "#" + m.group(1), int(m.group(2), 16) / 255
    m = re.fullmatch(r"(rgba?|hsla?|oklch)\(\s*([^)]*)\)", c)
    if m:
        args = re.split(r"[\s,/]+", m.group(2).strip())
        if len(args) == 4:
            a = args.pop()
            alpha = float(a[:-1]) / 100 if a.endswith("%") else float(a)
            return f"{m.group(1).rstrip('a')}({' '.join(args)})", alpha
    return color, 1.0


def ratio(fg, bg):
    fg, alpha = split_alpha(fg)
    bg_rgb = parse(bg)
    fg_rgb = parse(fg)
    if alpha < 1:
        fg_rgb = tuple(round(alpha * f + (1 - alpha) * b) for f, b in zip(fg_rgb, bg_rgb))
    l1, l2 = sorted((luminance(fg_rgb), luminance(bg_rgb)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def verdict(r, seuil):
    return "Conforme" if r >= seuil else "Non conforme"


def main():
    args = sys.argv[1:]
    if not args or len(args) % 2:
        print(__doc__)
        sys.exit(1)
    sys.stdout.reconfigure(encoding="utf-8")
    print("| Premier plan | Fond | Rapport | Texte normal (4,5:1) | Grand texte (3:1) | Composant / graphique (3:1) |")
    print("|---|---|---|---|---|---|")
    for fg, bg in zip(args[::2], args[1::2]):
        try:
            r = ratio(fg, bg)
        except ValueError as e:
            print(f"| {fg} | {bg} | {e} | | | |")
            continue
        shown = f"{r:.2f}:1".replace(".", ",")
        print(f"| `{fg}` | `{bg}` | {shown} | {verdict(r, 4.5)} | {verdict(r, 3)} | {verdict(r, 3)} |")


if __name__ == "__main__":
    main()
