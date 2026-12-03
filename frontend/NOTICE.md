# Notices de licence — dépendances de conception

## TailAdmin React

Le langage visuel de l'interface (anatomie des surfaces, échelle d'ombres,
police, barre latérale claire, mode sombre à bascule, carte de métrique) est
**adapté de TailAdmin React 2.5.1**, distribué sous licence MIT.

- Projet : https://tailadmin.com
- Dépôt : https://github.com/TailAdmin/free-react-tailwind-admin-dashboard

Ce qui a été repris est le **dessin**, réimplémenté dans la couche de thème de
`src/index.css` : aucun fichier source de TailAdmin n'est présent dans ce
dépôt, et aucune de ses 25 dépendances d'exécution n'a été ajoutée — le projet
trace ses graphiques avec Recharts, qu'il utilisait déjà.

Deux écarts assumés par rapport au template :

- **la teinte de marque reste le sarcelle ASECNA** (`--color-asecna-*`,
  contrastes vérifiés AA) et non l'indigo `#465FFF` de TailAdmin. Les cinq
  jetons `--brand-*` de `src/index.css` suffisent à basculer ;
- **l'impression reste claire** quel que soit le mode : un carnet ARCEP sorti
  sur fond noir serait illisible photocopié (bloc `@media print`).

```
MIT License

Copyright (c) 2023 TailAdmin

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Outfit

La police **Outfit** est servie par Google Fonts sous
[SIL Open Font License 1.1](https://openfontlicense.org/).
