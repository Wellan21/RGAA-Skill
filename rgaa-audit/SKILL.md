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
| `scripts/contraste.py` | Calcule le rapport de contraste de couleurs écrites en dur dans le code (3.2, 3.3) |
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
   Sur une grosse application (dizaines de routes), vise 6 à 10 pages : une instance par route dynamique (`/produit/:id` → un produit), les pages derrière connexion si elles sont au cœur du service, et un état par gabarit (liste vide ou remplie, formulaire en erreur). Pour une page dont le contenu vient d'un CMS ou d'une API, classe « à vérifier » seulement les critères qui dépendent de ce contenu (images, liens, titres du corps) : la structure, la navigation et les composants codés dans le projet restent évaluables.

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
- **Contrastes calculables** (3.2, 3.3) : quand le texte et son fond ont des couleurs écrites en dur (`color: red` sur le fond blanc par défaut, bordure de champ `#ddd`, bouton `#00a86b` à texte blanc), calcule le rapport avec `scripts/contraste.py` au lieu de laisser le critère « à vérifier ». Le fond par défaut d'une page est blanc si aucun style ne le change. Ne laisse AV que les couleurs issues d'un thème, de variables non résolues ou d'images.
- **Listes visuelles** (9.3) : cartes produits, actualités générées par une boucle sur des `div`.
- **Boutons : 11.9 ou 7.1 ?** Le critère 11.9 ne vise que les boutons **d'un formulaire** (soumission, réinitialisation, boutons à l'intérieur d'un `<form>` ou d'un groupe de champs). Un bouton isolé sans nom pertinent (« J'aime » réduit à un compteur, icône seule, bouton de menu) relève du **7.1** (composant sans nom accessible). Ne classe pas 11.9 non conforme pour un bouton hors formulaire.
- **Modales et ordre de tabulation** (12.8, 12.11, 7.1) : une modale insérée dans le DOM sans recevoir le focus, ou placée avant le bouton qui l'ouvre, est hors de l'ordre de tabulation logique (12.8) et son contenu n'est pas atteignable au clavier à la suite de l'action (12.11). Un `<dialog open>` ou une `div` affichée sans gestion du focus est donc NC 12.8 et souvent 12.11, en plus du 7.1.
- **Tableaux** (5.4) : le RGAA n'exige pas de titre de tableau. Le 5.4 n'est NC que si un titre existe à côté du tableau sans lui être associé (`caption`, `aria-labelledby`) ; un tableau sans titre est NA pour 5.4. Un titre de section (`h2`) placé avant le tableau n'est pas un titre de tableau, sauf s'il ne décrit que ce tableau (« Tableau 2 : budget 2025 ») ; dans le doute, NA ou AV, pas NC.
- **Icônes de police porteuses d'information** (Font Awesome, Material Icons, `ion-*`) : une icône seule qui signale un état (cadenas « privé », coche « vérifié ») est une information donnée par le CSS ; sans texte équivalent (`sr-only`, `aria-label` sur un `role="img"`), c'est NC 10.2 en plus du 1.1.
- **Code mort** : un composant jamais routé ni importé ne fait partie d'aucune page ; ne le compte pas, signale-le seulement en annexe.
- **Cas particuliers** : avant de classer un critère NC, lis ses cas particuliers dans `references/criteres/NN-….md`. Plusieurs critères deviennent NA dans des situations précises : formulaire à un seul champ (11.10), site de très peu de pages (12.1), changement de contexte initié par l'utilisateur (7.4)…
- **Éléments répétés par une boucle** : un `id` statique à l'intérieur d'un `v-for`/`*ngFor`/`.map()` est dupliqué au rendu (8.2) et casse les `label for` (11.1).

Quand tu hésites sur un critère, ouvre le fichier `references/criteres/NN-…md` correspondant et applique la **méthodologie officielle** du test, en vérifiant les définitions du glossaire. Le RGAA est plus précis et parfois plus strict que l'intuition ou que WCAG. Par exemple, le test 11.1.1 ne liste pas l'étiquette implicite (`<label>` englobant sans `for`). Et un `placeholder` n'est jamais une étiquette.

**Statut global d'un critère** sur l'échantillon : NC s'il est NC sur une page au moins ; sinon AV s'il est AV sur une page au moins (un critère n'est pas conforme tant qu'une page reste à vérifier) ; sinon C s'il est C sur une page au moins ; NA s'il est NA partout. C'est la règle appliquée par `scripts/score.py`.

### 5. Calculer les taux

Écris les statuts dans un fichier `resultats.json` (format décrit en tête de `scripts/score.py`). Pour éviter 106 × N saisies, un critère peut prendre une chaîne qui vaut pour toutes les pages (`"4.1": "NA"`) ou une valeur par défaut avec des exceptions (`"1.1": {"*": "C", "P03": "NC"}`). Puis :

```bash
python <chemin-du-skill>/scripts/score.py resultats.json --md taux.md --csv grille.csv --grille-md grille.md
```

Le script applique les formules officielles (taux global = C / (C + NC) ; taux moyen = moyenne des taux par page), exclut les critères AV en marquant le taux comme provisoire, et donne le niveau : totalement conforme (100 %), partiellement conforme (≥ 50 %), non conforme (< 50 %). Ne calcule pas ces chiffres de tête ; recopie-les depuis la sortie du script. `grille.md` est la grille complète, statuts en toutes lettres, à coller dans la section « Grille complète » du rapport ; ajoute une clé `"notes": {"1.1": "…"}` à `resultats.json` pour y faire figurer la note de chaque critère.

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

Termine les non-conformités par un **plan de correction** : un tableau qui regroupe les corrections par priorité, avec les critères levés, les fichiers touchés et un effort estimé (S : moins d'une heure, M : une demi-journée, L : plus). C'est ce que le chef de projet utilise pour planifier ; une liste de 20 non-conformités sans ordre ni effort ne lui sert pas.

Signale aussi les **obligations hors grille** : pour un service public ou une entreprise soumise à l'obligation, la déclaration d'accessibilité, la mention « Accessibilité : non / partiellement / totalement conforme » sur chaque page (en général dans le pied de page) et le lien vers la déclaration. Vérifie si elles existent dans le projet ; ce ne sont pas des critères RGAA, mais leur absence est le premier manquement relevé lors d'un contrôle.

Écris le rapport dans un fichier (`rapport-rgaa.md` par défaut, à la racine du projet audité ou à l'endroit indiqué par l'utilisateur), joins `grille.csv` si un taux a été calculé, et termine ta réponse par un résumé court : taux (ou nombre de NC pour un composant), les 3 à 5 problèmes les plus graves, et ce qui reste à vérifier sur le rendu.

### 7. Corriger (si demandé)

1. Corrige dans le style du projet : mêmes conventions de nommage, composants existants (un `VisuallyHidden`, une classe `sr-only` ou `fr-sr-only` déjà présents), i18n si les textes passent par des clés de traduction.
2. Préfère l'élément natif à l'ARIA : un `<button type="button">` plutôt qu'un `div` avec `role="button"`, `tabindex` et gestion clavier. Moins de code, et le comportement est correct par défaut. C'est aussi vrai pour les **modales** : corrige-les avec un `<dialog>` ouvert par `showModal()`, qui rend le reste de la page inerte. Un piège `Tab` écrit à la main sur une `div role="dialog"` laisse le curseur virtuel d'un lecteur d'écran sortir de la modale. Relie l'événement `cancel` (Échap) à l'état du composant et rends le focus au déclencheur à la fermeture (détails dans `references/frameworks.md` §5).
3. Vérifie que ce que tu utilises existe : une classe utilitaire (`sr-only`, `visually-hidden`) citée dans le code mais définie nulle part ne masque rien. Si tu ne la trouves pas dans les styles du projet, définis-la (dans le module CSS du composant si le projet en utilise) ou signale-le.
4. Ne change pas le rendu visuel sans le signaler. Si une correction en exige un (contraste, indicateur de focus, astérisque de champ obligatoire), propose une valeur et mentionne-la.
5. Relance `scripts/scan.py` après correction et indique dans le rapport, pour chaque NC, si elle est corrigée, partiellement corrigée (avec ce qui reste) ou laissée telle quelle (avec la raison).
6. Les textes alternatifs, intitulés et titres que tu rédiges doivent être **pertinents** (1.3, 6.1, 8.6, 11.2). S'il te manque le contexte métier pour en écrire un juste, laisse une proposition clairement marquée à valider.

## Pièges fréquents

- **Conclure C par défaut.** L'absence de piste du scanner ne prouve rien. Un C se justifie par ce que tu as examiné.
- **Confondre C et NA.** Si ta note dit « aucun élément concerné », le statut est NA, pas C : un C compte dans le taux et le gonfle.
- **Confondre WCAG et RGAA.** Cite les numéros RGAA (critère.test). Les correspondances WCAG figurent dans les fichiers de critères si l'utilisateur les demande.
- **Ignorer le layout.** C'est souvent là que sont les défauts les plus répandus (logo-lien sans alternative, recherche sans étiquette, absence de `main`, pas de lien d'évitement).
- **Juger un composant tiers sur son nom.** `mat-form-field` + `mat-label` est correct, mais un `p-button` avec seulement une icône ne l'est pas. Vérifie ce que le développeur fournit au composant (`references/frameworks.md` §6).
- **Oublier les états.** Un formulaire s'audite aussi dans son état d'erreur, une modale ouverte, un menu déplié.
