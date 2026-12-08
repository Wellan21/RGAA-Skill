# RGAA-Skill

> ⚠️ **Bêta — travail en cours (WIP).** Le skill est fonctionnel mais encore en phase de test : les règles, le format du rapport et les scripts peuvent changer. Un audit produit par ce skill ne remplace pas un audit RGAA réalisé par un auditeur humain sur le site rendu.

Skill pour Claude Code qui audite le **code source** d'une application frontend (Angular, Vue, React, Svelte…) selon le [RGAA 4.1](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/) et produit un rapport de conformité.

## Ce que fait le skill

- Évalue les 106 critères du RGAA sur un échantillon de pages (routes) de l'application.
- Lance une pré-analyse statique (`scripts/scan.py`) qui repère les pistes probables : images sans alternative, champs sans étiquette, éléments cliquables non natifs, etc.
- Classe chaque critère : Conforme, Non conforme, Non applicable, ou **À vérifier** quand le code ne suffit pas à conclure (contrastes, zoom, reflow…).
- Calcule les taux de conformité selon la méthode officielle (`scripts/score.py`). Le taux est marqué « provisoire » tant que des critères restent à vérifier.
- Rédige un rapport en Markdown : synthèse, non-conformités avec preuve `fichier:ligne`, corrections dans la syntaxe du framework, grille complète.
- Peut aussi corriger directement le code si on le demande.

## Installation

Copier le dossier `rgaa-audit/` dans `~/.claude/skills/` (ou dans `.claude/skills/` d'un projet), puis demander par exemple :

> Fais-moi un audit RGAA de ce projet avec le taux de conformité.

## Contenu

| Chemin | Rôle |
|---|---|
| `rgaa-audit/SKILL.md` | Démarche d'audit et pièges fréquents |
| `rgaa-audit/data/` | Données officielles du RGAA 4.1 (critères, glossaire, méthodologies) |
| `rgaa-audit/references/` | Critères par thématique, glossaire, particularités des frameworks, niveau d'automatisation par critère |
| `rgaa-audit/scripts/` | `scan.py` (pré-analyse), `score.py` (taux), `build_references.py` (génération des références) |
| `rgaa-audit/assets/rapport-template.md` | Modèle du rapport |
| `rgaa-audit/evals/` | Cas de test avec erreurs d'accessibilité volontaires (Angular, Vue, React) |

## Limites connues

- Analyse du code uniquement : les critères qui dépendent du rendu (contrastes, zoom 200 %, reflow 320 px, espacement du texte) restent « à vérifier ».
- Le scanner est heuristique : ses pistes sont des candidats à confirmer, avec des faux positifs possibles.
- Testé pour l'instant sur trois petits projets d'exemple seulement.
