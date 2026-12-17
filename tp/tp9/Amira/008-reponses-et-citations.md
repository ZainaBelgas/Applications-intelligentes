# ADR 008 : réponses et citations

Date : 17/12/2026 · Auteurs : Amira Zahr (G1)

## Contexte
Les techniciens interrogent les documents de l'atelier et doivent savoir d'où vient chaque réponse.
Le modèle (`qwen2.5:1.5b`) est petit : il peut se tromper, inventer une source ou obéir à une phrase d'un document.

## Options étudiées
1. Réponse libre, sources écrites dans le texte : simple, mais rien n'est vérifiable par le code.
2. JSON imposé (`reponse`, `sources` obligatoire), sources vérifiées : vérifiable, mais ne prouve pas que la phrase est vraie.
3. Seuil plus haut (0,45) : moins de questions hors sujet envoyées au LLM, mais des bonnes questions perdues.

## Décision
- k = 3 morceaux de 150 mots (ADR 007).
- `SCORE_MIN` = 0,35.
- Format : option 2 ; on ne garde que les sources réellement données au modèle, sans doublon.
- Rien de pertinent, JSON invalide ou aucune source vérifiable : « Je ne trouve pas la réponse dans les documents. »
  Sans morceau au-dessus du seuil, le LLM n'est pas appelé.

## Mesures (à remplir avec les vôtres)
| Mesure | Résultat |
|---|---|
| Questions du corpus jugées : justes / fausses mais citées / abandons | sur 3 : 0 juste, 1 partielle, 1 fausse mais citée, 1 abandon |
| Questions hors corpus : « Je ne trouve pas » | 1 sur 2 questions testées |
| Meilleur cosinus des questions hors corpus | non mesuré |
| Temps par réponse (s) | 12 à 30 |

## Conséquences
- Toute réponse affichée cite au moins un document que le modèle a reçu : le technicien peut vérifier.
- Une réponse fausse mais citée reste possible : MaintAI affiche, il n'agit jamais à partir de la réponse.
- À revoir si le corpus ou le modèle change.
