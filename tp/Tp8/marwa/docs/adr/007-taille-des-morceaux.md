# ADR 007 : taille des morceaux pour la recherche par le sens

Date : 10/12/2026, 12 h 00 · Auteure : Marwa Elomari Alaoui · Groupe : G1

## Contexte
La recherche par le sens découpe les 9 documents de `corpus/` en morceaux, et chacun reçoit un vecteur (qwen3-embedding:0.6b). En séance 11, le LLM (qwen2.5:1.5b, petit modèle local) lira les k morceaux trouvés pour répondre au technicien. La taille des morceaux décide donc de deux choses : la précision de la recherche, et la longueur du texte que le LLM devra lire.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl`, sur notre PC (portable sans carte graphique) :

| Taille, chevauchement | Morceaux | Index (s) | hit@1 | hit@3 | Mots lus par le LLM (k = 3) |
|---|---|---|---|---|---|
| 30, 10 | 118 | 53 | 0,53 (8/15) | 0,80 (12/15) | ≈ 90 |
| 60, 15 | 55 | 47 | 0,60 (9/15) | 0,87 (13/15) | ≈ 180 |
| 150, 30 | 22 | 35 | 0,67 (10/15) | 0,87 (13/15) | ≈ 450 |

1. **30 mots, chevauchement 10.** Avantages : morceaux précis, consigne courte pour le LLM. Inconvénients : deux fois plus de vecteurs à calculer ; une idée coupée en deux ; le contexte (titre, machine) est perdu. **Mesuré : c'est la pire option**, hit@1 = 0,53 et hit@3 = 0,80 ; elle rate entre autres la vidange de la presse hydraulique et la panne de la presse 3 en 2024.
2. **60 mots, chevauchement 15.** C'est un compromis : un paragraphe de procédure tient en général dans un morceau. **Mesuré :** hit@3 = 0,87, hit@1 = 0,60. Ratées en hit@3 : le moteur de la presse brûlant, et la vidange de la presse hydraulique (le morceau a perdu le titre du document).
3. **150 mots, chevauchement 30.** Avantages : index rapide, le bon passage est presque toujours dedans. Inconvénients : vecteur dilué (moins bon hit@1), et une consigne trois à cinq fois plus longue pour le LLM. Sur un portable sans carte graphique, cela coûte des secondes à chaque réponse et noie l'information utile. **Mesuré :** meilleur hit@1 (0,67), même hit@3 que 60 mots (0,87), et l'index le plus rapide (35 s). Mais il rate les questions dont la réponse tient en une ligne (chiffons pleins d'huile, courroie du compresseur C1).

## Décision
Nous retenons **60 mots, chevauchement 15**, avec k = 3. Le critère principal est hit@3, puisque le LLM lira les 3 morceaux. Sur nos mesures, 60 et 150 mots sont à égalité (0,87, 13/15), et 30 mots est nettement en dessous (0,80). À hit@3 égal, nous préférons la consigne la plus courte : ≈ 180 mots au lieu de ≈ 450 pour qwen2.5:1.5b, qui met déjà 5 à 6 s par réponse sur notre PC (mesure du sprint 1). Le meilleur hit@1 de 150 mots (0,67 contre 0,60) ne compte pas ici, puisque le LLM lit les trois morceaux et pas seulement le premier.

## Conséquences
- Facilite : une consigne d'environ 180 mots en séance 11, adaptée à qwen2.5:1.5b ; un index reconstruit en peu de temps.
- Rend plus difficile : les réponses qui s'étalent sur deux paragraphes. Il faudra peut-être monter k à 4 ou 5.
- À surveiller : les questions ratées (contexte perdu, cf. exercice 5 : ajouter le titre du document à chaque morceau) ; reconstruire l'index après tout changement de taille ou de modèle d'embedding ; les documents piégés (exercice 7), que le LLM lira sans les distinguer d'une vraie procédure.
