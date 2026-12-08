---
name: rgaa-audit
description: Audite l'accessibilité d'un frontend (Angular, Vue, Nuxt, React, Next.js, Svelte, Astro, HTML ou gabarits serveur) selon le RGAA 4.1 (106 critères, 13 thématiques) et produit un rapport d'audit avec statut par critère, preuves fichier:ligne, corrections et taux de conformité ; peut aussi corriger le code. Utilise ce skill dès qu'il est question de RGAA, d'audit ou de conformité d'accessibilité, de déclaration d'accessibilité, d'a11y ou d'accessibilité numérique sur un projet web, d'accessibilité d'un composant ou d'une page, ou de mise en conformité pour un site public français, même si le mot « RGAA » n'est pas prononcé (« est-ce que mon appli est accessible ? », « vérifie l'accessibilité de ce formulaire », « on doit être conformes pour la mairie »).
---

# Audit RGAA d'un frontend

Ce skill transforme le **Référentiel général d'amélioration de l'accessibilité (RGAA 4.1)** en une méthode d'audit appliquée au **code source** d'une application web, quel que soit son framework. Le référentiel officiel complet (critères, tests, méthodologies, glossaire) est embarqué dans `references/` ; tu n'as pas besoin de le connaître par cœur, mais tu dois t'y référer plutôt que de réciter des règles approximatives.

Un audit RGAA est un document qui engage : il sert à publier une déclaration d'accessibilité, à prioriser des corrections, parfois à répondre à une obligation légale. Sa valeur tient à deux choses : **chaque non-conformité est prouvée** (fichier, ligne, test RGAA non satisfait) et **chaque statut est honnête** (on ne déclare pas conforme ce qu'on n'a pas pu vérifier).

## Ressources du skill

| Fichier | Quand le lire |
|---|---|
| `references/index.md` | Toujours, au début : la liste des 106 critères, pour couvrir tout le référentiel |
| `references/automatisation.md` | Toujours : jusqu'où le code permet de conclure pour chaque critère, et la correspondance axe-core |
| `references/frameworks.md` | Dès que le projet utilise un framework : syntaxes de liaison, où trouver `lang`/titre, SPA, bibliothèques UI |
| `references/criteres/NN-<thematique>.md` | Quand un critère est ambigu ou que tu rédiges une non-conformité : tests exacts, méthodologie officielle, cas particuliers, notes techniques |
| `references/glossaire.md` | Quand un terme du test décide du statut (« image porteuse d'information », « champ de formulaire », « contenu caché »…) |
| `scripts/scan.py` | Pré-analyse statique : repère les erreurs détectables mécaniquement |
| `scripts/score.py` | Calcule les taux de conformité officiels et peut exporter la grille en CSV |
| `assets/rapport-template.md` | Structure du rapport final |
| `scripts/build_references.py` | Uniquement pour régénérer `references/` si `data/*.json` est mis à jour |

Les chemins sont relatifs au dossier de ce skill.

## Déroulé

### 1. Cadrer la demande

Déduis de la demande, sans multiplier les questions :

- **Périmètre** : toute l'application, quelques routes, ou un composant précis. Pour un composant ou une page isolée, l'audit porte seulement sur les critères qui le concernent ; ne produis pas une grille de 106 lignes remplie de « non évalué ».
- **Livrable** : rapport seul (par défaut), ou rapport + corrections dans le code (si l'utilisateur demande de « corriger », « mettre en conformité », « fixer »).
- **Moyens** : code seul (par défaut), ou application lançable avec un navigateur ou un outil comme axe, Playwright, pa11y ou Lighthouse disponible. Si l'application peut être lancée et qu'un outil de test navigateur est déjà installé, utilise-le en complément pour les critères qui dépendent du rendu (`references/automatisation.md`, section axe-core). N'installe rien sans l'accord de l'utilisateur.

Ne pose une question que si la réponse change vraiment le travail (par exemple : quelles pages auditer dans une application de 80 routes).

### 2. Reconnaître le projet

1. Identifie le framework, le routeur, les bibliothèques UI et l'i18n (`package.json`, fichiers de configuration). `scripts/scan.py` affiche les frameworks détectés.
2. Repère le gabarit racine (`index.html`, `app.html`, `layout.tsx`, `_document`…), le ou les layouts partagés et la configuration des routes. Voir `references/frameworks.md` §3 et §4.
3. **Constitue l'échantillon de pages.** La méthode RGAA évalue un échantillon représentatif. Pour une application entière, retiens selon ce qui existe : accueil, contact, mentions légales, page de déclaration d'accessibilité, plan du site, aide, authentification, une page par gabarit significatif (liste, détail, formulaire, tableau de bord), et les étapes d'un processus important (commande, démarche). Dans une SPA, une page = une route = layout + composant de route + enfants. Donne un identifiant à chaque page (P01, P02…).

### 3. Pré-analyse automatique

```bash
python <chemin-du-skill>/scripts/scan.py <racine-du-projet> --md scan.md --json scan.json
```

Le script parcourt les templates (HTML, Angular, Vue, JSX/TSX, Svelte, Astro, gabarits serveur), les styles et les scripts. Il comprend les syntaxes de liaison des frameworks (`[attr.aria-label]`, `:alt`, `htmlFor`…) et produit des **pistes** rattachées à des critères, avec fichier et ligne.

Traite ces pistes comme des indices, pas comme des verdicts :

- **Confirme ou écarte** chacune en lisant le code autour. Un `<input>` signalé sans étiquette peut recevoir son `aria-label` d'une directive ou d'un composant parent ; un `svg` peut être masqué par son conteneur.
- **Le scanner ne voit pas tout.** Il ne comprend que les éléments HTML natifs, ignore la logique des composants et ne juge aucune pertinence. La plupart des critères demandent ta lecture du code (voir l'étape 4). Une page sans piste n'est pas une page conforme.

### 4. Évaluer les 106 critères

Parcours les 13 thématiques dans l'ordre de `references/index.md`. Pour chaque critère, décide d'un statut **par page de l'échantillon** :

| Statut | Quand l'utiliser |
|---|---|
| **C**, conforme | Tous les éléments concernés satisfont **tous** les tests du critère, et tu les as tous examinés |
| **NC**, non conforme | Au moins un élément échoue à au moins un test, et tu peux le montrer (fichier:ligne + test RGAA) |
| **NA**, non applicable | Aucun élément concerné dans la page (pas de tableau, pas de média…), ou un cas particulier du référentiel s'applique |
| **AV**, à vérifier | Le code ne permet pas de conclure (contraste sans couleurs explicites, zoom, contenu venant d'un CMS, composant tiers dont le rendu est incertain) |

Pourquoi le statut AV : un auditeur humain qui travaille sur le site rendu peut toujours conclure ; toi, sur du code, pas toujours. Inventer un C pour un critère de rendu ferait croire à un niveau de conformité faux, ce qui est le pire résultat possible pour un audit. À l'inverse, n'abuse pas de AV : si un indice clair suffit (`outline: none` sans remplacement → NC 10.7 ; aucune balise `<video>`/`<audio>`/`<iframe>` de lecteur → NA thématique 4), conclus.

`references/automatisation.md` indique pour chaque critère ce que le code permet de conclure. Quelques points qui demandent une lecture attentive, parce que le scanner ne les voit pas :

- **Structure du layout** (9.2, 12.6, 12.7) : `header`/`nav`/`main`/`footer` ou rôles équivalents, lien d'évitement. Un défaut du layout touche **toutes** les pages.
- **Titre de page par route** (8.5, 8.6) : une SPA avec un seul `<title>` statique est NC 8.6.
- **Messages de statut** (7.5) : toasts, « produit ajouté », nombre de résultats, erreurs asynchrones sans `role="status"`/`role="alert"`/`aria-live`.
- **Composants scriptés** (7.1, 7.3) : modales (rôle `dialog`, nom, gestion du focus, `Échap`), menus burger (`button` + `aria-expanded`), onglets, accordéons, listes déroulantes personnalisées.
- **Formulaires** (11.5 à 11.11) : groupes radio/checkbox sans `fieldset`/`legend`, champs obligatoires sans indication visible, messages d'erreur non reliés au champ ou sans suggestion.
- **Information par la couleur seule** (3.1) : prix promo en rouge, erreurs signalées par une bordure rouge.
- **Listes visuelles** (9.3) : cartes produits, actualités générées par une boucle sur des `div`.
- **Éléments répétés par une boucle** : un `id` statique à l'intérieur d'un `v-for`/`*ngFor`/`.map()` est dupliqué au rendu (8.2) et casse les `label for` (11.1).

Quand tu hésites sur un critère, ouvre le fichier `references/criteres/NN-…md` correspondant et applique la **méthodologie officielle** du test, en vérifiant les définitions du glossaire. Le RGAA est plus précis et parfois plus strict que l'intuition ou que WCAG. Par exemple, le test 11.1.1 ne liste pas l'étiquette implicite (`<label>` englobant sans `for`). Et un `placeholder` n'est jamais une étiquette.

**Statut global d'un critère** sur l'échantillon : NC s'il est NC sur une page au moins, C s'il est C sur une page au moins et NC nulle part, NA s'il est NA partout.

### 5. Calculer les taux

Écris les statuts dans un fichier `resultats.json` (format décrit en tête de `scripts/score.py`), puis :

```bash
python <chemin-du-skill>/scripts/score.py resultats.json --md taux.md --csv grille.csv
```

Le script applique les formules officielles (taux global = C / (C + NC) ; taux moyen = moyenne des taux par page), exclut les critères AV en marquant le taux comme provisoire, et donne le niveau : totalement conforme (100 %), partiellement conforme (≥ 50 %), non conforme (< 50 %). Ne calcule pas ces chiffres de tête ; recopie-les depuis la sortie du script.

Pour un audit limité à un composant, ne calcule pas de taux, car il n'aurait pas de sens au regard de la méthode RGAA. Dis-le dans le rapport.

### 6. Rédiger le rapport

Suis la structure de `assets/rapport-template.md`. Rédige en français, sauf si l'utilisateur écrit dans une autre langue.

Dans le rapport, écris les statuts **en toutes lettres** (Conforme, Non conforme, Non applicable, À vérifier), y compris dans les tableaux et la grille : le rapport est lu par des chefs de projet et des clients qui ne connaissent pas les abréviations d'audit. Les codes C / NC / NA / AV ne servent qu'à la saisie dans `resultats.json`.

Pour chaque non-conformité, donne :

- le **critère et le test** RGAA non satisfaits (par exemple « 11.1, test 11.1.1 ») ;
- la **preuve** : `chemin/fichier:ligne`, avec l'extrait de code ;
- l'**impact** concret pour un utilisateur, en une phrase (« un lecteur d'écran annonce "bouton" sans dire ce qu'il fait ») ;
- la **correction**, écrite dans la syntaxe du framework du projet (un `[attr.aria-label]` en Angular, `:aria-label` en Vue, `aria-label={…}` en JSX), sans patch HTML générique.

Regroupe les occurrences d'un même défaut au lieu de répéter le bloc. Classe les corrections par priorité : d'abord ce qui **bloque** une tâche (impossible de valider un formulaire au clavier, champ non étiqueté), puis ce qui la **gêne fortement**, puis le reste.

Écris le rapport dans un fichier (`rapport-rgaa.md` par défaut, à la racine du projet audité ou à l'endroit indiqué par l'utilisateur), joins `grille.csv` si un taux a été calculé, et termine ta réponse par un résumé court : taux (ou nombre de NC pour un composant), les 3 à 5 problèmes les plus graves, et ce qui reste à vérifier sur le rendu.

### 7. Corriger (si demandé)

1. Corrige dans le style du projet : mêmes conventions de nommage, composants existants (un `VisuallyHidden`, une classe `sr-only` ou `fr-sr-only` déjà présents), i18n si les textes passent par des clés de traduction.
2. Préfère l'élément natif à l'ARIA : un `<button type="button">` plutôt qu'un `div` avec `role="button"`, `tabindex` et gestion clavier. Moins de code, et le comportement est correct par défaut.
3. Ne change pas le rendu visuel sans le signaler. Si une correction en exige un (contraste, indicateur de focus, astérisque de champ obligatoire), propose une valeur et mentionne-la.
4. Relance `scripts/scan.py` après correction et indique dans le rapport, pour chaque NC, si elle est corrigée, partiellement corrigée (avec ce qui reste) ou laissée telle quelle (avec la raison).
5. Les textes alternatifs, intitulés et titres que tu rédiges doivent être **pertinents** (1.3, 6.1, 8.6, 11.2). S'il te manque le contexte métier pour en écrire un juste, laisse une proposition clairement marquée à valider.

## Pièges fréquents

- **Conclure C par défaut.** L'absence de piste du scanner ne prouve rien. Un C se justifie par ce que tu as examiné.
- **Confondre C et NA.** Si ta note dit « aucun élément concerné », le statut est NA, pas C : un C compte dans le taux et le gonfle.
- **Confondre WCAG et RGAA.** Cite les numéros RGAA (critère.test). Les correspondances WCAG figurent dans les fichiers de critères si l'utilisateur les demande.
- **Ignorer le layout.** C'est souvent là que sont les défauts les plus répandus (logo-lien sans alternative, recherche sans étiquette, absence de `main`, pas de lien d'évitement).
- **Juger un composant tiers sur son nom.** `mat-form-field` + `mat-label` est correct, mais un `p-button` avec seulement une icône ne l'est pas. Vérifie ce que le développeur fournit au composant (`references/frameworks.md` §6).
- **Oublier les états.** Un formulaire s'audite aussi dans son état d'erreur, une modale ouverte, un menu déplié.
