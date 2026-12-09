# Ce que le code source permet de conclure, critère par critère

Un audit RGAA porte sur des **pages rendues**, alors que ce skill travaille d'abord sur le **code source** d'un frontend. Ce tableau indique, pour chacun des 106 critères, jusqu'où on peut aller à partir du code. Il sert à choisir un statut honnête plutôt qu'à deviner.

Légende :

- **S** (statique) : on peut conclure C ou NC en lisant les templates, les styles et la configuration, à condition d'avoir trouvé toutes les occurrences concernées.
- **S+H** : le code dit si le dispositif existe (présence d'un `alt`, d'une `<caption>`…), mais sa **pertinence** relève d'un jugement humain. Tu peux donner un avis argumenté à partir du texte présent dans le code, en le signalant comme tel.
- **R** (rendu) : il faut la page affichée (contraste réel, zoom, reflow, ordre visuel, focus visible…). Le code peut fournir des **indices forts** (par ex. `outline: none` sans remplacement, `user-scalable=no`), qui suffisent pour un NC. Sans indice, le statut est « À vérifier ».
- **H** (humain ou contenu) : dépend du contenu éditorial, des médias ou du comportement observé. On ne peut généralement que dire NA (aucun élément concerné dans le code) ou « À vérifier ».

Le statut NA se justifie souvent très bien depuis le code : aucune `<iframe>`, aucun `<video>`, aucun `<table>`… Prouve-le par une recherche (par ex. `grep -rn "<iframe" src/`), et indique la commande ou le constat dans le rapport.

| Critère | Niveau | Ce que le code montre / où regarder |
|---|---|---|
| 1.1 | S | `img`, `svg`, `input[type=image]`, `area`, `[role=img]`, `object`, `embed`, `canvas` et leurs équivalents dans les composants (`<Image>`, `NuxtImg`, `ngSrc`, `v-img`…) : présence d'une alternative |
| 1.2 | S | Images décoratives : `alt=""` sans `title`/`aria-label`, `svg` avec `aria-hidden="true"`, icônes de police (`<i class="fa…">`, `mat-icon`) avec `aria-hidden` |
| 1.3 | S+H | Pertinence des `alt` (« image », nom de fichier, `alt` dupliquant le texte voisin…) |
| 1.4 | S+H | CAPTCHA, images-test |
| 1.5 | S+H | CAPTCHA : alternative non visuelle |
| 1.6 | S+H | Graphiques, schémas, infographies : description détaillée (`aria-describedby`, lien adjacent, `figcaption`) |
| 1.7 | H | Pertinence de la description détaillée |
| 1.8 | H | Images texte (bannières, boutons en image) : repérables par le nom de fichier ou un `alt` long |
| 1.9 | S | `figure` / `figcaption` : `role="figure"` ou `role="group"` et `aria-label` reprenant la légende |
| 2.1 | S | `iframe`, `frame` : attribut `title` |
| 2.2 | S+H | Pertinence du `title` du cadre |
| 3.1 | R | Information par la couleur seule : classes `.error`, `.success`, statuts colorés sans texte ni icône |
| 3.2 | R | Contraste du texte : calculable depuis les variables CSS ou les tokens du thème quand couleurs de texte et de fond sont explicites (`scripts/contraste.py`) ; sinon outil de rendu |
| 3.3 | R | Contraste des composants (bordures de champs, icônes, focus) : même approche, seuil 3:1 |
| 4.1 – 4.6 | H | Médias (`video`, `audio`, lecteurs YouTube/Vimeo embarqués) : `track kind="captions"`/`"descriptions"`, lien de transcription. Sans média : NA |
| 4.7 | S+H | Média identifiable par un texte adjacent |
| 4.8 – 4.9 | H | Médias non temporels (Flash, applets, cartes interactives…) |
| 4.10 | S | `autoplay` sans `muted` ou sans contrôle ; sons joués par script (`new Audio(…).play()` au chargement) |
| 4.11 – 4.12 | S+R | Lecteur : `controls` natif, ou lecteur personnalisé dont les boutons sont des `button` |
| 4.13 | S+R | Lecteur compatible avec les TA : contrôles nommés |
| 5.1 – 5.2 | S+H | Tableau complexe (plusieurs niveaux d'en-têtes) : résumé (`caption` ou texte lié par `aria-describedby`) |
| 5.3 | S+H | Tableaux de mise en forme (`role="presentation"`) : ordre linéarisé |
| 5.4 | S | `caption`, ou `aria-label`/`aria-labelledby`/`title` sur `table` |
| 5.5 | S+H | Pertinence du titre |
| 5.6 | S | `th` pour chaque en-tête ; `role="columnheader"`/`"rowheader"` pour les grilles ARIA ; composants (`mat-table`, `v-data-table`, AG Grid) : vérifier le rendu |
| 5.7 | S | `scope`, `id`/`headers` pour les tableaux complexes |
| 5.8 | S | Tableau `role="presentation"` contenant `th`, `caption`, `thead`, `scope`, `headers` |
| 6.1 | S+H | Intitulés génériques (« ici », « en savoir plus », « lire la suite »), liens image sans `alt` explicite ; le contexte (paragraphe, titre, `aria-label`) peut rendre le lien explicite |
| 6.2 | S | Lien sans intitulé : `<a>` vide, icône seule sans nom accessible |
| 7.1 | S | Composants scriptés : `div`/`span` cliquables sans `role` ni gestion clavier ; motifs ARIA (onglets, accordéons, modales, menus) : rôles, états (`aria-expanded`, `aria-selected`…) mis à jour |
| 7.2 | S+H | Alternative à un script (`<noscript>`, page alternative) |
| 7.3 | S | Handlers souris seuls (`(click)`, `@click`, `onClick`, `mouseover`) sur éléments non focusables ; `keydown` présent ou non |
| 7.4 | S | Changement de contexte : `(change)`/`@change`/`onChange` d'un `select` qui navigue ou soumet sans bouton |
| 7.5 | S | Messages de statut (toasts, « 3 résultats », erreurs asynchrones, panier mis à jour) : `role="status"`, `role="alert"`, `aria-live`, `LiveAnnouncer` (Angular CDK) |
| 8.1 | S | `<!doctype html>` dans le gabarit HTML racine (`index.html`, `app.html`, `_document`, `nuxt.config`) |
| 8.2 | S | ID dupliqués statiques, rôles ARIA inexistants, imbrications interdites (`button` dans `a`, `div` dans `p`, `li` hors liste), attributs ARIA invalides |
| 8.3 | S | `lang` sur `<html>` (`index.html`, `app.html`, `useHead({ htmlAttrs })`, `<html lang>` dans `app/layout.tsx` ou `_document`) ; i18n : mise à jour dynamique de `document.documentElement.lang` |
| 8.4 | S | Code de langue valide et cohérent avec le contenu |
| 8.5 | S | Titre de page : `<title>` statique, et pour une SPA titre **par route** (`title` dans les routes Angular / `Title` service, `meta.title` + `router.afterEach` en Vue, `useHead`, `metadata` Next.js, `<svelte:head>`). Un titre unique pour toute la SPA = NC 8.6 |
| 8.6 | S+H | Pertinence et unicité des titres |
| 8.7 – 8.8 | S+H | Changements de langue : passages en langue étrangère, sélecteur de langue (« English », « Deutsch ») avec `lang` |
| 8.9 | S | Balises détournées : `<br>` pour espacer, `<p>` vides, `h1`–`h6` pour du style, `<table>` de mise en page, `<b>`/`<i>` purement décoratifs |
| 8.10 | S | `dir="rtl"` pour les contenus en arabe ou hébreu |
| 9.1 | S | Titres `h1`–`h6` (ou `role="heading"` + `aria-level`) : présence, hiérarchie. Dans une SPA, reconstituer la page en assemblant layout + composants de la route |
| 9.2 | S | Landmarks : `header`, `nav`, `main` (unique), `footer` ou rôles équivalents |
| 9.3 | S | Listes : `ul`/`ol`/`dl`, ou `role="list"`/`"listitem"` ; suites de `div` qui forment visuellement une liste (`*ngFor`, `v-for`, `.map()` sur des `div`) |
| 9.4 | S | `blockquote`, `q` |
| 10.1 | S | Attributs et balises de présentation : `align`, `bgcolor`, `border`, `width` sur éléments non remplacés, `<font>`, `<center>`, `<u>` |
| 10.2 – 10.3 | R | Contenu porteur d'information injecté par CSS (`::before { content: "Nouveau" }`, images de fond porteuses d'information) |
| 10.4 | R | Indices de NC : `user-scalable=no`, `maximum-scale=1` ; hauteurs fixes en `px` sur des conteneurs de texte avec `overflow: hidden` |
| 10.5 | S | Couleur de texte déclarée sans couleur de fond (ou l'inverse) sur le même sélecteur, notamment pour `body` |
| 10.6 | R | Liens dans le texte distingués par la couleur seule : `text-decoration: none` sur `a` sans autre indicateur |
| 10.7 | S+R | `outline: none` / `outline: 0` sans style `:focus` ou `:focus-visible` de remplacement ; réinitialisations CSS globales |
| 10.8 | S | `aria-hidden="true"` sur un contenu focusable ou porteur d'information ; `display: none`/`hidden` sur du contenu à restituer (texte `sr-only` bien implémenté = OK) |
| 10.9 – 10.10 | H | « cliquez sur le bouton rond », « le champ de droite » |
| 10.11 | R | Reflow 320 px : largeurs fixes (`width: 1200px`, `min-width` élevés), absence de media queries |
| 10.12 | R | Espacement du texte : hauteurs fixes sur des blocs de texte, `line-height` en px avec `overflow: hidden` |
| 10.13 | S+R | Infobulles, menus au survol : fermeture par `Échap`, survol de l'infobulle possible, persistance |
| 10.14 | S | Contenus visibles uniquement en `:hover` sans équivalent `:focus`/`:focus-within` |
| 11.1 | S | Champs (`input` hors `hidden`/`submit`/`button`/`reset`/`image`, `select`, `textarea`, `[contenteditable]`, rôles `textbox`/`combobox`/`listbox`/`slider`…) : `label for`/`id`, `aria-label`, `aria-labelledby`, `title`. Un `placeholder` seul n'est **pas** une étiquette. Composants (`mat-form-field` + `mat-label`, `v-text-field label=`, `el-form-item`) : généralement OK, vérifier le rendu en cas de doute |
| 11.2 | S+H | Pertinence de l'étiquette ; le nom accessible doit contenir l'intitulé visible |
| 11.3 | S+H | Cohérence des étiquettes répétées (recherche dans l'en-tête et le pied de page) |
| 11.4 | R | Étiquette accolée au champ |
| 11.5 – 11.7 | S+H | Groupes de boutons radio, cases à cocher, champs d'adresse ou de date : `fieldset`+`legend`, ou `role="group"`/`"radiogroup"` + `aria-labelledby` |
| 11.8 | S | `select` long : `optgroup` avec `label` |
| 11.9 | S+H | Boutons **d'un formulaire** : intitulé présent et pertinent (`button` vide, icône seule). Un bouton hors formulaire sans nom relève du 7.1 |
| 11.10 | S | Champs obligatoires signalés (`required`/`aria-required` **et** indication visible avant le champ ou dans l'étiquette) ; erreurs liées au champ (`aria-describedby`, `aria-invalid`) ; format attendu indiqué |
| 11.11 | S+H | Messages d'erreur avec suggestion de correction |
| 11.12 | S+H | Formulaires sensibles (paiement, suppression, données personnelles) : étape de confirmation, récapitulatif ou annulation |
| 11.13 | S | `autocomplete` sur les champs relatifs à l'utilisateur (nom, prénom, e-mail, téléphone, adresse, code postal, date de naissance, identifiant, mot de passe…) avec une valeur de la liste WCAG |
| 12.1 | S | Deux systèmes de navigation parmi : menu, plan du site, moteur de recherche (fil d'Ariane ne compte pas seul). NA si le site fait moins de 3 pages ou s'il s'agit d'un processus |
| 12.2 | S | Menu dans le layout partagé (`app.component`, `App.vue`, `layout.tsx`) = même place partout |
| 12.3 – 12.4 | S | Route « plan du site » et lien dans le layout partagé |
| 12.5 | S | Moteur de recherche dans le layout partagé |
| 12.6 | S | Landmarks (`header`, `nav`, `main`, `footer`, `role="search"`) ou liens d'évitement |
| 12.7 | S | Lien d'évitement vers `main` en premier élément focusable du layout ; cible avec `id` et `tabindex="-1"` si besoin |
| 12.8 | S | `tabindex` positif ; ordre DOM différent de l'ordre visuel (`order`, `flex-direction: row-reverse`, `position: absolute`) |
| 12.9 | S+R | Pièges clavier : modales sans gestion de `Échap`/retour du focus, `keydown` avec `preventDefault` sur `Tab` |
| 12.10 | S | Raccourcis à une touche : `keydown`/`keypress` sur `document` ou `window` testant une lettre seule, sans désactivation ni modificateur |
| 12.11 | S+R | Menus déroulants, sous-menus : ouverture au clavier |
| 13.1 | S | `setTimeout`/`setInterval` qui redirigent ou déconnectent ; `<meta http-equiv="refresh">` ; expiration de session sans avertissement |
| 13.2 | S | `window.open` au chargement (`ngOnInit`, `onMounted`, `useEffect` sans action utilisateur) |
| 13.3 – 13.4 | S+H | Liens vers `.pdf`, `.docx`, `.xlsx`, `.odt` : version accessible |
| 13.5 – 13.6 | S+H | Émoticônes, art ASCII, syntaxe cryptique (`:-)`, `->`) sans alternative (`role="img"` + `aria-label`, `abbr`) |
| 13.7 | H | Flashs |
| 13.8 | S | Carrousels en défilement automatique, animations CSS infinies (`animation-iteration-count: infinite`), GIF animés, `marquee` : bouton pause/arrêt, `prefers-reduced-motion` |
| 13.9 | S | Orientation verrouillée : `screen.orientation.lock`, media query `orientation` qui masque le contenu |
| 13.10 | S | Gestes complexes : glisser, pincer, multi-doigts (Hammer.js, `touchmove`, drag & drop) sans alternative simple (boutons) |
| 13.11 | S | Actions sur `mousedown`/`touchstart`/`pointerdown` plutôt que sur `click`/`pointerup` |
| 13.12 | S | `devicemotion`, `deviceorientation` (secouer pour…) sans alternative |

## Correspondance des règles axe-core (si un test dans le navigateur est possible)

Si le projet peut être lancé et qu'un outil comme `@axe-core/playwright`, `@axe-core/cli`, `pa11y` ou Lighthouse est disponible, ses résultats complètent l'analyse du code, surtout pour les critères **R**. Correspondances principales :

| Règle axe | Critère(s) RGAA |
|---|---|
| `image-alt`, `svg-img-alt`, `input-image-alt`, `area-alt`, `role-img-alt`, `object-alt` | 1.1 |
| `image-redundant-alt` | 1.3 |
| `frame-title`, `frame-title-unique` | 2.1, 2.2 |
| `color-contrast` | 3.2 |
| `video-caption` | 4.3 |
| `td-headers-attr`, `th-has-data-cells`, `scope-attr-valid` | 5.6, 5.7 |
| `link-name` | 6.2 |
| `aria-*` (rôles, attributs requis, valeurs), `button-name` | 7.1, 8.2 ; 11.9 seulement pour un bouton de formulaire |
| `document-title` | 8.5 |
| `html-has-lang`, `html-lang-valid`, `valid-lang` | 8.3, 8.4, 8.8 |
| `duplicate-id`, `duplicate-id-aria`, `list`, `listitem`, `nested-interactive` | 8.2, 9.3 |
| `heading-order`, `empty-heading`, `page-has-heading-one` | 9.1 |
| `landmark-*`, `region` | 9.2, 12.6 |
| `meta-viewport` | 10.4 |
| `aria-hidden-focus` | 10.8 |
| `label`, `select-name`, `label-title-only` | 11.1 |
| `autocomplete-valid` | 11.13 |
| `bypass`, `skip-link` | 12.7 |
| `tabindex` | 12.8 |
| `meta-refresh` | 13.1 |
| `marquee`, `blink` | 13.8 |

axe ne couvre qu'une partie du RGAA (environ 30 à 40 % des critères, et rarement la pertinence). Une absence d'erreur axe ne vaut jamais « conforme » à elle seule.
