# Lire un frontend selon son framework

Le RGAA s'évalue sur le HTML **généré**. Avec un framework, ce HTML est éclaté entre un gabarit racine, un layout partagé, des composants et des bibliothèques UI. Cette fiche indique où trouver chaque information et comment lire les syntaxes de liaison.

## Sommaire

1. Détection du framework
2. Syntaxes de liaison d'attributs
3. Où trouver les éléments obligatoires (doctype, `lang`, titre)
4. Reconstituer une « page » dans une SPA
5. Problèmes propres aux SPA
6. Bibliothèques de composants
7. Rendu conditionnel et listes

## 1. Détection du framework

| Indice (`package.json`, fichiers) | Framework |
|---|---|
| `@angular/core`, `angular.json`, `*.component.html` | Angular |
| `vue`, `*.vue` ; `nuxt` + `nuxt.config.*` | Vue / Nuxt |
| `react`, `*.jsx`/`*.tsx` ; `next` + `app/` ou `pages/` | React / Next.js |
| `svelte`, `*.svelte` ; `@sveltejs/kit` + `src/app.html` | Svelte / SvelteKit |
| `astro`, `*.astro` | Astro |
| `lit`, `` html`…` `` | Lit / Web Components |
| `*.twig`, `*.blade.php`, `*.cshtml`, `*.erb`, `*.hbs`, `*.njk` | Rendu serveur (Symfony, Laravel, ASP.NET, Rails, Handlebars, Nunjucks) |

## 2. Syntaxes de liaison d'attributs

Un attribut **lié** (dynamique) compte comme présent. Sa valeur n'est pas connue statiquement : remonte jusqu'à la source (variable, fichier i18n) pour juger de sa pertinence, et sinon classe-le « À vérifier ».

| | HTML | Angular | Vue | React (JSX) | Svelte |
|---|---|---|---|---|---|
| Attribut statique | `alt="x"` | `alt="x"` | `alt="x"` | `alt="x"` | `alt="x"` |
| Attribut lié | — | `[alt]="v"`, `[attr.aria-label]="v"`, `attr.alt="{{v}}"`, `alt="{{v}}"` | `:alt="v"`, `v-bind:alt="v"` | `alt={v}` | `alt={v}`, `{alt}` |
| `for` | `for` | `for`, `[for]`, `[attr.for]` | `for`, `:for` | `htmlFor` | `for` |
| `class` | `class` | `class`, `[class.x]`, `[ngClass]` | `class`, `:class` | `className` | `class`, `class:x` |
| `tabindex` | `tabindex` | `tabindex`, `[tabindex]`, `[attr.tabindex]` | `tabindex`, `:tabindex` | `tabIndex` | `tabindex` |
| Clic | `onclick` | `(click)` | `@click`, `v-on:click` | `onClick` | `on:click`, `onclick` (Svelte 5) |
| Clavier | `onkeydown` | `(keydown)`, `(keydown.enter)` | `@keydown`, `@keyup.enter` | `onKeyDown` | `on:keydown` |
| Contenu texte | | `{{ v }}`, `[innerHTML]`, `[textContent]` | `{{ v }}`, `v-text`, `v-html` | `{v}`, `dangerouslySetInnerHTML` | `{v}`, `{@html v}` |
| Attributs dispersés | | — | `v-bind="obj"` | `{...props}` | `{...props}` |

Pièges :

- En Angular, `[aria-label]="x"` **échoue** à la compilation (aria-label n'est pas une propriété DOM) ; seule la forme `[attr.aria-label]` fonctionne. Si tu la vois, signale-la : l'attribut n'est pas rendu.
- En JSX, `aria-*` et `data-*` restent en kebab-case ; `htmlFor`, `tabIndex`, `className` sont en camelCase. Un `for=` en JSX est une erreur (React l'ignore avec un avertissement).
- Avec des attributs dispersés (`{...props}`, `v-bind="$attrs"`), l'attribut peut venir du parent. Va lire les appels du composant avant de conclure à une absence.
- Un composant maison (`<AppButton>`, `<app-icon>`) se juge sur le HTML qu'il produit **et** sur la façon dont il est appelé : un `<AppIcon name="close" />` sans prop de libellé est un problème si le composant ne fournit pas de nom accessible.

## 3. Où trouver les éléments obligatoires (doctype, `lang`, titre)

| Framework | Doctype et `lang` (8.1, 8.3) | Titre de page par route (8.5, 8.6) |
|---|---|---|
| Angular | `src/index.html` | `title` dans les `Routes` (v14+), `TitleStrategy` personnalisée, ou `Title.setTitle()` dans les composants |
| Vue (Vite) | `index.html` | `meta.title` + `router.afterEach(() => document.title = …)`, `@unhead/vue` / `useHead` |
| Nuxt | `app.head.htmlAttrs.lang` dans `nuxt.config`, `useHead({ htmlAttrs: { lang } })` | `useHead({ title })`, `useSeoMeta`, `definePageMeta({ title })` + `titleTemplate` |
| React (Vite/CRA) | `index.html` / `public/index.html` | `document.title` dans un `useEffect`, `react-helmet(-async)`, `<title>` en React 19 |
| Next.js (app router) | `<html lang>` dans `app/layout.tsx` | `export const metadata = { title }` ou `generateMetadata` dans chaque `page.tsx` / `layout.tsx` |
| Next.js (pages router) | `pages/_document.tsx` (`<Html lang>`) ou `i18n` dans `next.config` | `<Head><title>` de `next/head` |
| SvelteKit | `src/app.html` (`%lang%` possible via `transformPageChunk`) | `<svelte:head><title>` dans chaque `+page.svelte` |
| Astro | layout `.astro` (`<html lang>`) | `<title>` dans le layout, passé en prop |

Un `lang` fixé en dur alors que le site est multilingue (i18n avec `ngx-translate`, `vue-i18n`, `next-intl`, `i18next`) : vérifie que la langue de `<html>` suit la langue active (8.3, 8.4).

Une SPA dont toutes les routes partagent un même `<title>` statique est **non conforme au 8.6** (le titre n'est pas pertinent pour chaque page), même si 8.5 est respecté.

## 4. Reconstituer une « page » dans une SPA

L'échantillon d'audit porte sur des pages. Dans une SPA, une page = une route. Pour chaque route retenue :

1. Trouve la configuration du routeur (`app.routes.ts`, `app-routing.module.ts`, `router/index.ts`, dossier `pages/` ou `app/` des frameworks à routage par fichiers).
2. Assemble : gabarit racine (`index.html`) → layout(s) partagé(s) (`app.component.html`, `App.vue`, `layout.tsx`, `+layout.svelte`) → composant de la route → composants enfants.
3. Évalue les critères sur cet ensemble. Les problèmes du layout comptent pour **toutes** les pages, ce qui est fréquent pour 9.2, 12.6, 12.7, 6.2 (logo, réseaux sociaux) et 11.1 (recherche dans l'en-tête).

## 5. Problèmes propres aux SPA

- **Changement de route** : le focus reste sur le lien cliqué et rien n'est annoncé. Ce n'est pas un critère RGAA en tant que tel, mais c'est lié à 7.1 et 7.5 si un contenu dynamique n'est pas restitué. Recommande de déplacer le focus sur le `h1` ou le `main` et/ou d'annoncer la nouvelle page via une région live.
- **Messages de statut (7.5)** : toasts (`MatSnackBar` utilise une région live : OK ; `ngx-toastr`, `vue-toastification`, `react-toastify` : vérifier la config `role`/`aria-live`), compteurs de résultats de filtres, « ajouté au panier ».
- **Modales** : focus déplacé dans la modale à l'ouverture, piégé tant qu'elle est ouverte (piège **voulu**, pas 12.9), `Échap` pour fermer, focus rendu à l'élément déclencheur. `role="dialog"` + `aria-modal="true"` + nom accessible. Pour corriger, préférer le `<dialog>` natif ouvert avec `showModal()` : il rend le reste de la page inerte (le curseur virtuel d'un lecteur d'écran ne peut plus en sortir, ce qu'un piège `Tab` fait main ne garantit pas) et gère `Échap` via l'événement `cancel`, à relier à l'état du composant (`onCancel` → `preventDefault()` + fermeture contrôlée) pour éviter la désynchronisation. Avec une `div role="dialog"`, rendre les éléments frères `inert`. Gérer `Échap` sur la modale elle-même, pas sur `document`, pour ne pas fermer d'autres composants en même temps.
- **Liens-boutons** : `<a (click)>` sans `href`, `<a href="#" @click.prevent>`, `<div onClick>`. Navigation = `<a href>` (ou `routerLink`, `<router-link>`, `<Link>`, qui rendent un vrai `href`), action = `<button type="button">`.
- **Chargements asynchrones** : squelettes et spinners sans texte alternatif ni `aria-busy`.

## 6. Bibliothèques de composants

Les composants de bibliothèques connues sont souvent accessibles **si on leur fournit les bonnes entrées**. Concentre-toi sur ce que le développeur doit fournir :

| Bibliothèque | Points à vérifier dans le code de l'application |
|---|---|
| Angular Material / CDK | `mat-label` dans `mat-form-field` ; `aria-label` sur les `mat-icon-button` ; `mat-icon` décoratif = `aria-hidden="true"` (défaut) et porteur d'information = `fontIcon` + libellé ; `matTooltip` n'est pas un nom accessible fiable |
| PrimeNG / PrimeVue / PrimeReact | `ariaLabel`/`ariaLabelledBy` sur les inputs sans `label for` ; boutons icône (`icon="pi pi-…"` sans `label`) à nommer |
| Vuetify | `label` sur `v-text-field`/`v-select` ; `v-btn icon` sans `aria-label` ; `v-img` : prop `alt` |
| Element Plus / Ant Design | `el-form-item label` associe-t-il réellement le champ (`for`/`id`) ? Icônes seules dans les boutons |
| MUI | `TextField label` : OK ; `IconButton` sans `aria-label` ; `Tooltip` seul ne suffit pas |
| Bootstrap / ng-bootstrap / BootstrapVue | Modales et menus déroulants : attributs ARIA fournis, libellés à compléter |
| Headless UI, Radix, Reka, Ark, Angular CDK | Comportements ARIA gérés ; vérifier les libellés et les titres de dialogues |
| Système de design de l'État (DSFR) | Conçu pour le RGAA, mais l'intégration peut le casser : classes `fr-sr-only`, `title` des liens externes « - nouvelle fenêtre », attributs requis par la doc DSFR |

Quand le rendu d'un composant tiers est incertain, ne devine pas : classe-le « À vérifier dans le navigateur » en nommant le composant.

## 7. Rendu conditionnel et listes

- `*ngIf`/`@if`, `v-if`/`v-show`, `{cond && …}`, `{#if}` : un élément peut être absent du DOM selon l'état. Évalue chaque état utile (formulaire avec erreurs, panneau ouvert…). `v-show` et `[hidden]` laissent l'élément dans le DOM mais masqué, ce qui est OK pour 10.8 s'il est masqué à tous.
- `*ngFor`/`@for`, `v-for`, `.map()`, `{#each}` : un seul élément dans le code donne N éléments rendus. Un `id` en dur dans une boucle génère des ID dupliqués (8.2) et casse `label for` (11.1). Des `div` répétés qui forment visuellement une liste relèvent du 9.3.
- `[innerHTML]`, `v-html`, `dangerouslySetInnerHTML`, `{@html}` : contenu venant d'un CMS ou d'une API, impossible à évaluer depuis le code. Liste-les comme zones « À vérifier sur le contenu réel ».
