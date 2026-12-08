# Thématique 2 — Cadres

## Critère 2.1

**Chaque [cadre](../glossaire.md#cadre) a-t-il un [titre de cadre](../glossaire.md#titre-de-cadre) ?**

- *WCAG* : 4.1.2 Name, Role, Value (A)
- *TECHNIQUES* : H64

### Test 2.1.1

Chaque cadre (balise `<iframe>` ou `<frame>`) a-t-il un attribut `title` ?

<details><summary>Méthodologie</summary>

1. Retrouver dans le document les cadres (élément `<iframe>` ou `<frame>`) ;
2. Pour chaque cadre, vérifier qu’il possède un attribut `title `;
3. Si c’est le cas pour chaque cadre, **le test est validé**.


</details>

## Critère 2.2

**Pour chaque [cadre](../glossaire.md#cadre) ayant un [titre de cadre](../glossaire.md#titre-de-cadre), ce titre de cadre est-il pertinent ?**

- *WCAG* : 4.1.2 Name, Role, Value (A)
- *TECHNIQUES* : H64

### Test 2.2.1

Pour chaque cadre (balise `<iframe>` ou `<frame>`) ayant un attribut `title`, le contenu de cet attribut est-il pertinent ?

<details><summary>Méthodologie</summary>

1. Retrouver dans le document les cadres (élément `<iframe>` ou `<frame>`) ;
2. Pour chaque cadre pourvu d’un attribut `title`, vérifier que son contenu est pertinent ;
3. Si c’est le cas pour chaque cadre, **le test est validé**.


</details>
