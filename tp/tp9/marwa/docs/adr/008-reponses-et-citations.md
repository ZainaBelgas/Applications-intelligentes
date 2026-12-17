# ADR 008 : réponses et citations de l'assistant

Date : 17/12/2026 · Auteurs : Marwa El Omari Alaoui

## Contexte
Le chef d'atelier veut un assistant qui réponde aux techniciens à partir des 18 documents de l'atelier (23 morceaux de 150 mots, ADR 007), en indiquant toujours d'où vient la réponse. Le modèle `qwen2.5:1.5b` tourne sur un portable sans carte graphique (10 à 40 s par réponse) et se trompe parfois : il faut décider combien de passages lui donner, à partir de quel score, comment il cite, et ce qu'il fait quand rien ne convient.

## Options étudiées
1. **k = 3 morceaux, seuil SCORE_MIN = 0,35, citations vérifiées par le code.**
   Avantages : environ 450 mots de contexte, donc une réponse en 12 à 26 s. Le seuil écarte les questions sans rapport sans appeler le LLM, et une source inventée est retirée. Inconvénients : le seuil seul ne sépare pas les questions hors corpus (cosinus de 0,198 à 0,616) des bonnes (de 0,415 à 0,733).
2. **Seuil plus haut (0,45).**
   Avantage : moins d'appels inutiles. Inconvénient : d'après la mesure de la séance, 2 bonnes questions sur 15 seraient perdues.
3. **Pas de seuil, et laisser le LLM décider seul.**
   Inconvénient : le LLM est appelé pour toutes les questions, même absurdes, ce qui coûte du temps et des risques de réponse inventée.

Mes mesures, sur 5 questions jugées à la main :
- **Questions du corpus :** 2 justes sur 3 (vibration, vidange). 1 réponse fausse mais citée : la presse brûlante, où le modèle dit de ne pas arrêter alors que la procédure dit d'arrêter au-delà de 85 °C.
- **Questions hors corpus :** 1 « Je ne trouve pas » (couple de serrage). La question du prix du roulement a donné 38 dirhams au technicien avant le filtre de rôle ; après le sprint 3, elle donne « Je ne trouve pas ».
- **Temps de réponse :** 12,8 s en ligne de commande, de 12 à 26 s par l'API.

## Décision
- **k = 3 et SCORE_MIN = 0,35.** Ce seuil est juste sous la plus faible bonne question (0,415). Il écarte seulement les questions sans rapport ; la règle 2 de la consigne fait le reste.
- **Le format des citations :** chaque morceau est donné entre `<document source="...">` et `</document>`. La réponse est un JSON imposé `{"reponse": ..., "sources": [...]}`, où `sources` est obligatoire dans le schéma. Le code garde seulement les sources réellement données, sans doublon.
- **Quand rien de pertinent n'est trouvé :** aucun morceau au-dessus du seuil, JSON invalide ou plus aucune source vérifiable. L'assistant rend exactement « Je ne trouve pas la réponse dans les documents. », avec `sources = []`. Dans le premier cas, le LLM n'est pas appelé.

## Conséquences
- Chaque réponse affichée est accompagnée d'au moins un document que le modèle a vraiment reçu, et le technicien peut relire la source.
- Une source citée ne prouve pas que la réponse est juste. La réponse sur la presse brûlante en est la preuve : la fidélité doit être jugée à la main, et MaintAI affiche la réponse sans jamais agir à partir d'elle.
- Les documents réservés (`<!-- acces: admin -->`) sont filtrés avant la recherche, et les phrases d'injection sont retirées à l'indexation (1 phrase retirée de `note_fournisseur_filtres.md`).
- À surveiller : mesure faite sur peu de questions. Il faudra la refaire sur les 20 questions de `rag_eval/` quand le corpus grandit, et revoir le seuil si de nouveaux documents changent les cosinus.
