# Rapport d'audit d'accessibilité RGAA 4.1 — <Nom du projet>

- **Date** : <AAAA-MM-JJ>
- **Référentiel** : RGAA 4.1 (106 critères)
- **Périmètre** : <application complète | routes … | composant …>
- **Technologies** : <framework + version, bibliothèques UI, i18n>
- **Méthode** : analyse du code source (pré-analyse automatique + revue manuelle critère par critère)<, complétée par … si un outil navigateur a été utilisé>

## 1. Synthèse

<Copier ici la sortie de scripts/score.py : taux global, taux moyen, niveau, répartition conformes / non conformes / non applicables / à vérifier. Pour un audit de composant : nombre de non-conformités par thématique, sans taux.>

**Problèmes les plus graves**

1. <Problème bloquant — critères — pages concernées>
2. …

**À vérifier sur le site rendu** : <critères à vérifier regroupés, par ex. contrastes (3.2, 3.3), zoom et reflow (10.4, 10.11, 10.12)…>

## 2. Échantillon

| ID | Page | Route / URL | Fichiers principaux |
|---|---|---|---|
| P01 | Accueil | `/` | `src/app/app.component.html`, `src/app/pages/accueil/…` |

## 3. Non-conformités

<Une sous-section par thématique qui contient au moins une NC, dans l'ordre du référentiel.>

### Thématique <N> — <Nom>

#### Critère <N.M> — <intitulé court> · Non conforme · Priorité <bloquante | majeure | mineure>

- **Test(s) non satisfait(s)** : <N.M.T> — <reformulation courte du test>
- **Pages** : P01, P02
- **Preuve** :
  - `<chemin/fichier>:<ligne>`
    ```html
    <extrait>
    ```
- **Impact** : <une phrase sur ce que vit l'utilisateur>
- **Correction** :
  ```<langage du framework>
  <code corrigé dans la syntaxe du projet>
  ```
- <**Statut après correction** : corrigé | partiellement corrigé (reste : …) | non corrigé (raison) — seulement si des corrections ont été faites>

## 4. Plan de correction

| Priorité | Correction | Critères levés | Fichiers | Effort |
|---|---|---|---|---|
| Bloquante | Remplacer la `div` « Envoyer » par un `<button type="submit">` | 7.1, 7.3, 12.8 | `contact.component.html` | S |

<Effort : S (moins d'une heure), M (une demi-journée), L (plus). Ordre : ce qui bloque une tâche, puis ce qui la gêne fortement, puis le reste. Regrouper les corrections qui touchent le même fichier ou le même composant partagé.>

## 5. Obligations hors grille

- **Déclaration d'accessibilité** : <présente (route …) | absente>
- **Mention « Accessibilité : … conforme » sur chaque page** : <présente (`footer…:ligne`) | absente>
- **Schéma pluriannuel et plan d'actions** (si l'organisme y est soumis) : <présent | absent | non vérifiable depuis le code>

## 6. Critères à vérifier

| Critère | Pourquoi le code ne suffit pas | Comment vérifier |
|---|---|---|
| 3.2 | Couleurs issues de variables de thème non résolues | Mesurer les contrastes sur le rendu (Colour Contrast Analyser, axe) |

## 7. Grille complète

<Tableau des 106 critères : critère | statut global | statut par page | note courte (preuve d'une conformité, raison d'une non-applicabilité). Statuts toujours en toutes lettres : Conforme, Non conforme, Non applicable, À vérifier. Pour un composant : seulement les critères concernés. Joindre grille.csv si généré.>

| Critère | Global | P01 | P02 | Note |
|---|---|---|---|---|
| 1.1 | Non conforme | Non conforme | Conforme | Logo sans alternative (layout) |
