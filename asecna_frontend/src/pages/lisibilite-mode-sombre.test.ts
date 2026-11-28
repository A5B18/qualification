/**
 * Mode sombre — aucune couleur claire laissée sans contrepartie.
 *
 * La bascule clair/sombre est la signature de TailAdmin, et l'en-tête la
 * propose sur tous les écrans. Mais une bascule ne suffit pas : les pages
 * écrivaient leurs couleurs en dur, et `text-gray-900` sur une carte sombre
 * donne du texte noir sur fond noir. Le défaut ne se voit pas en mode clair,
 * donc il revient tout seul dès qu'une page est ajoutée.
 *
 * Ce test lit le code source plutôt que le rendu : c'est la seule façon de
 * tenir la règle sur vingt écrans sans les monter un par un. Il échoue dès
 * qu'un utilitaire clair arrive sans sa variante `dark:`, et le message dit
 * quoi écrire.
 */

import { describe, it, expect } from 'vitest'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

/** Les pièces de document : du papier blanc, dans les deux modes. */
const HORS_PERIMETRE = new Set([
    'LoginPage.tsx',          // son propre fond sombre
    'DocumentOfficiel.tsx',   // feuille imprimée
    'ARCEPBookPage.tsx',      // le carnet est une pièce officielle
    'ARCEPBookSections.tsx',
])

/** Utilitaire clair → variante sombre attendue sur la même chaîne. */
const EXIGENCES: [RegExp, (jeton: string) => string][] = [
    [/^text-gray-900$/, () => 'dark:text-white'],
    [/^text-gray-800$/, () => 'dark:text-gray-100'],
    [/^text-gray-700$/, () => 'dark:text-gray-200'],
    [/^bg-white$/, () => 'dark:bg-gray-900'],
    [/^bg-gray-50$/, () => 'dark:bg-white/[0.03]'],
    [/^bg-gray-100$/, () => 'dark:bg-white/5'],
    [/^bg-(asecna|info|success|warning|danger|accent)-100$/,
        j => `dark:bg-${j.split('-')[1]}-500/20`],
    [/^text-(asecna|info|success|warning|danger|accent)-700$/,
        j => `dark:text-${j.split('-')[1]}-400`],
]

function fichiers(racine: string): string[] {
    return readdirSync(racine).flatMap(nom => {
        const chemin = join(racine, nom)
        if (statSync(chemin).isDirectory()) return fichiers(chemin)
        if (!/\.tsx?$/.test(nom) || nom.includes('.test.')) return []
        if (HORS_PERIMETRE.has(nom)) return []
        return [chemin]
    })
}

/** Les chaînes de classes du fichier : attributs et gabarits. */
function chainesDeClasses(source: string): { ligne: number; classes: string }[] {
    const trouvees: { ligne: number; classes: string }[] = []
    const motifs = [/className="([^"]*)"/g, /className=\{`([^`]*)`\}/g]
    for (const motif of motifs) {
        for (const m of source.matchAll(motif)) {
            const ligne = source.slice(0, m.index).split('\n').length
            // Les segments `${...}` d'un gabarit portent leurs propres
            // chaînes, traitées par le second passage ci-dessous.
            for (const bout of m[1].split(/\$\{[^{}]*\}/)) {
                trouvees.push({ ligne, classes: bout })
            }
        }
    }
    // Les tables de correspondance (`AgentStatusColors`…) sont de simples
    // chaînes : on ne retient que celles qui ne contiennent que des classes.
    for (const m of source.matchAll(/'([^']{4,})'/g)) {
        const jetons = m[1].trim().split(/\s+/)
        if (jetons.every(j => /^(bg|text|border|ring|dark:)[-\w/.[\]]*$/.test(j))) {
            trouvees.push({ ligne: source.slice(0, m.index).split('\n').length, classes: m[1] })
        }
    }
    return trouvees
}

describe('mode sombre — les pages ne laissent pas de couleur claire seule', () => {
    it('chaque utilitaire clair a sa variante dark:', () => {
        const manques: string[] = []

        for (const chemin of [...fichiers('src/pages'), ...fichiers('src/components')]) {
            const source = readFileSync(chemin, 'utf-8')
            for (const { ligne, classes } of chainesDeClasses(source)) {
                const jetons = classes.split(/\s+/).filter(Boolean)
                for (const jeton of jetons) {
                    const exigence = EXIGENCES.find(([motif]) => motif.test(jeton))
                    if (!exigence) continue
                    const attendu = exigence[1](jeton)
                    if (!jetons.includes(attendu)) {
                        manques.push(
                            `${chemin.replace(/\\/g, '/')}:${ligne} — « ${jeton} » sans « ${attendu} »`,
                        )
                    }
                }
            }
        }

        expect(manques, `${manques.length} couleur(s) claire(s) sans contrepartie sombre :\n`
            + manques.slice(0, 40).join('\n')).toEqual([])
    })
})
