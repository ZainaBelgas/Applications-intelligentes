# ADR 007 : taille des morceaux pour la recherche par le sens

Date : 10/12/2026 · Auteurs : Amira Zahr (groupe G1)

## Contexte
La recherche par le sens découpe les 9 documents de `corpus/` en morceaux, et chacun reçoit un vecteur (qwen3-embedding:0.6b). En séance 11, le LLM (qwen2.5:1.5b, petit modèle local) lira les k morceaux trouvés pour répondre au technicien. La taille des morceaux décide donc de deux choses : la précision de la recherche, et la longueur du texte que le LLM devra lire.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl` (mesures sur notre PC) :

| Taille, chevauchement | Morceaux | Index (s) | hit@1 | hit@3 | Mots lus par le LLM (k = 3) |
|---|---|---|---|---|---|
| 30, 10 | 118 | 98 | 0,53 | 0,80 | ≈ 90 |
| 60, 15 | 55 | 79 | 0,60 | 0,87 | ≈ 180 |
| 150, 30 | 22 | 64 | 0,67 | 0,87 | ≈ 450 |

1. **30 mots, chevauchement 10.** Avantages : morceaux précis, consigne courte pour le LLM. Inconvénients : deux fois plus de vecteurs à calculer ; une idée coupée en deux ; le contexte (titre, machine) est perdu.
2. **60 mots, chevauchement 15.** C'est un compromis : un paragraphe de procédure tient en général dans un morceau.
3. **150 mots, chevauchement 30.** Avantages : index rapide, le bon passage est presque toujours dedans. Inconvénients : un vecteur mélange plusieurs sujets (sans effet négatif sur notre hit@1, le meilleur ici), et une consigne deux fois et demie plus longue qu'avec 60 mots pour le LLM. Sur un portable sans carte graphique, cela coûte des secondes à chaque réponse et noie l'information utile.

## Décision
Nous retenons **60 mots, chevauchement 15**, avec k = 3. Le critère principal est hit@3, puisque le LLM lira les 3 morceaux. 60 et 150 mots sont à égalité (0,87) : nous préférons 60 mots, qui donne environ 180 mots à lire au lieu de 450. Nous acceptons un hit@1 un peu plus faible (0,60 contre 0,67, soit une question sur 15). 30 mots est écarté : moins bon en hit@1 et en hit@3, et index le plus long à construire.

## Conséquences
- Facilite : une consigne d'environ 180 mots en séance 11, adaptée à qwen2.5:1.5b ; un index reconstruit en peu de temps.
- Rend plus difficile : les réponses qui s'étalent sur deux paragraphes. Il faudra peut-être monter k à 4 ou 5.
- À surveiller : les questions ratées (contexte perdu, cf. exercice 5 : ajouter le titre du document à chaque morceau) ; reconstruire l'index après tout changement de taille ou de modèle d'embedding ; les documents piégés (exercice 7), que le LLM lira sans les distinguer d'une vraie procédure.
