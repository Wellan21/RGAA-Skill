# RGAA-Skill

> ⚠️ **Bêta — travail en cours (WIP).** Le skill fonctionne et a été testé sur de vrais projets, mais les règles, le format du rapport et les scripts peuvent encore changer. Un audit produit par ce skill ne remplace pas un audit RGAA réalisé par un auditeur humain sur le site rendu : il analyse le **code**, pas la page affichée.

Skill pour Claude Code qui audite le **code source** d'une application frontend (Angular, Vue, React, Next.js, Svelte/SvelteKit…) selon le [RGAA 4.1](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/) et produit un rapport de conformité.

## Ce que fait le skill

- Évalue les 106 critères du RGAA sur un échantillon de pages (routes) de l'application.
- Lance une pré-analyse statique (`scripts/scan.py`) qui repère les pistes probables : images sans alternative, champs sans étiquette, éléments cliquables non natifs, routes sans titre, modales non modales, absence de `<main>` ou de lien d'évitement…
- Calcule les contrastes à partir des couleurs du code (`scripts/contraste.py` : hex, `rgb()`, `hsl()`, `oklch()` de Tailwind 4, couleurs semi-transparentes).
- Classe chaque critère : Conforme, Non conforme, Non applicable, ou **À vérifier** quand le code ne suffit pas à conclure (zoom, reflow, contenu venant d'une API ou d'un CMS…).
- Calcule les taux de conformité selon la méthode officielle (`scripts/score.py`) et produit la grille complète. Le taux est marqué « provisoire » tant que des critères restent à vérifier.
- Rédige un rapport en Markdown : synthèse, non-conformités avec preuve `fichier:ligne`, corrections dans la syntaxe du framework, plan de correction priorisé, obligations hors grille (déclaration d'accessibilité, mention de conformité), grille complète.
- Peut aussi corriger directement le code si on le demande.

## Installation

Copier le dossier `rgaa-audit/` dans `~/.claude/skills/` (ou dans `.claude/skills/` d'un projet), puis demander par exemple :

> Fais-moi un audit RGAA de ce projet avec le taux de conformité.

Python 3 est nécessaire pour les scripts ; aucune dépendance à installer.

## Contenu

| Chemin | Rôle |
|---|---|
| `rgaa-audit/SKILL.md` | Démarche d'audit et règles d'interprétation des critères |
| `rgaa-audit/data/` | Données officielles du RGAA 4.1 (critères, glossaire, méthodologies) |
| `rgaa-audit/references/` | Critères par thématique, glossaire, particularités des frameworks et du DSFR, niveau d'automatisation par critère |
| `rgaa-audit/scripts/scan.py` | Pré-analyse statique du code |
| `rgaa-audit/scripts/contraste.py` | Calcul des rapports de contraste |
| `rgaa-audit/scripts/score.py` | Taux de conformité, grilles CSV et Markdown |
| `rgaa-audit/scripts/build_references.py` | Régénère `references/` depuis `data/` |
| `rgaa-audit/assets/rapport-template.md` | Modèle du rapport |
| `rgaa-audit/evals/` | Cas de test avec erreurs d'accessibilité volontaires (Angular, Vue, React) |

## Tests réalisés

**Cas de test** (petits projets avec des erreurs connues, notés par des critères automatiques) : 52/53 critères réussis avec le skill, contre 43/53 sans.

**Projets réels** (analyse du code seul, résultats provisoires) :

| Projet | Framework | Taux global | Coût d'un audit |
|---|---|---|---|
| Application Angular privée | Angular 21 + Tailwind | 46 à 49 % | 1 à 1,65 $ (Sonnet) · ~5 $ (Opus) |
| [sveltejs/realworld](https://github.com/sveltejs/realworld) | SvelteKit / Svelte 5 | 45 à 47 % | 0,65 à 0,80 $ (Sonnet) |
| [template-nextjs](https://github.com/betagouv/template-nextjs) (betagouv) | Next.js 15 + DSFR | 63 à 65 % | 0,80 à 0,95 $ (Sonnet) |
| [agir-front](https://github.com/betagouv/agir-front) (betagouv) | Vue 3 + DSFR | 77 % | ~1,20 $ (Sonnet) |

Deux passes successives sur le projet Svelte donnent 92 statuts identiques sur 106. Opus est plus fiable sur les cas délicats (modales, ordre de tabulation) ; Sonnet coûte 3 à 5 fois moins cher et suffit pour un tri par l'équipe de développement.

## Limites connues

- Analyse du code uniquement : zoom 200 %, reflow 320 px, espacement du texte et contrastes des couleurs calculées à l'exécution restent « à vérifier ».
- Le scanner est heuristique : ses pistes sont des candidats à confirmer. Il ne voit pas la hiérarchie des titres d'une page assemblée, ni les défauts de logique (menu mort, champ « facultatif » marqué `required`).
- Le rendu des composants de bibliothèques (DSFR, MUI, PrimeNG…) n'est vérifiable que si `node_modules` est présent ; sinon ces points restent « à vérifier ».
- Deux audits du même projet ne sont pas identiques : quelques critères limites (10.2, 12.8, 5.4…) peuvent changer de statut d'une passe à l'autre.

## Pistes pour la suite

- Vérification sur le rendu : brancher un navigateur (Playwright, axe-core) pour lever les critères « à vérifier ».
- Extraction automatique des couples de couleurs texte/fond depuis le CSS et les classes Tailwind.
- Carte routes → composants → titres générée par script pour accélérer l'échantillonnage.
