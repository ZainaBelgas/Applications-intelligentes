# ADR 007 — Taille des morceaux

Date : 10/12/2026 · Auteure : Zainab BELGAS

## Contexte

MaintAI recherche les passages qui répondent aux questions des techniciens. La taille des morceaux influence le classement des résultats et la quantité de texte que le LLM devra lire en séance 11.

## Options étudiées

1. **30 mots, chevauchement de 10 mots.** L’index contient 118 morceaux et a été construit en 69 s. Le hit@1 est de 8/15 et le hit@3 de 12/15.
2. **150 mots, chevauchement de 30 mots.** L’index contient 22 morceaux et a été construit en 39 s. Le hit@1 est de 10/15 et le hit@3 de 13/15.

## Décision

Je retiens des morceaux de 150 mots avec un chevauchement de 30 mots. Sur les 15 questions du TP, ce réglage retrouve deux réponses de plus en première position et une réponse de plus dans les trois premiers résultats.

## Conséquences

En séance 11, les trois passages transmis au LLM pourront contenir jusqu’à 450 mots au total, contre 90 avec des morceaux de 30 mots. Cela donne plus de contexte à lire. Il faudra vérifier si ce contexte améliore les réponses et mesurer son effet sur le temps de génération.