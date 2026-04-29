# Telemetry Dashboard — Parrot Technical Test

API de recherche de télémétrie drone + dashboard React/TypeScript.

---

## Démarrage rapide

### Backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

API disponible sur `http://localhost:8000`  
Documentation Swagger : `http://localhost:8000/docs`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard disponible sur `http://localhost:5173`

---

## Endpoints

### `GET /events`

| Paramètre | Type   | Défaut | Description                     |
|-----------|--------|--------|---------------------------------|
| device    | string | —      | Filtre par device               |
| status    | string | —      | Filtre par status               |
| limit     | int    | 20     | Résultats par page (max 100)    |
| offset    | int    | 0      | Décalage de pagination          |
| sort      | string | desc   | Tri timestamp : `asc` / `desc`  |

Réponse :

```json
{
  "items": [...],
  "total": 10003,
  "limit": 20,
  "offset": 0,
  "anomaly_count": 2
}
```

### `GET /stats`

```json
{
  "total": 10003,
  "avg_battery": 49.87,
  "by_status": [
    { "status": "idle", "count": 2531 },
    { "status": "flying", "count": 2512 }
  ]
}
```

---

## Architecture

```
backend/
├── app/
│   ├── main.py              # CORS, lifespan, logging config
│   ├── database.py          # aiosqlite, seed 10k+ événements, index
│   ├── models/event.py      # Pydantic schemas + validators
│   ├── repositories/        # SQL async pur, aucune logique métier
│   ├── services/            # Logique métier, validation des params
│   └── routers/             # HTTP layer + logging structuré JSON

frontend/
├── src/
│   ├── api/client.ts        # fetch wrapper, AbortController, timeout
│   ├── hooks/               # useEvents (debounce), useStats (useMemo)
│   └── components/          # EventList, EventFilters, StatsPanel, BatteryChart
```

---

## Dataset — pièges volontaires

Le seed contient trois événements pathologiques intentionnels. Votre code doit les gérer proprement.

| Piège | Valeur |
|---|---|
| Status inconnu | `"unknown"` |
| Batterie négative | `-5` |
| Timestamp hors-ordre | `2025-12-31T23:59:00` |

---

## À documenter dans ce README

Complétez les sections suivantes avant de rendre le projet.

### Choix techniques

> Expliquez vos principaux choix d'implémentation : stack, librairies, décisions d'architecture notables.
Pour régler ces problèmes de valeurs dans la database, j'ai choisi d'utiliser de simple exception python (pas besoin de librairies), qu'on appellera pour éviter ce genre de situations.
Si on a pas des données conforme, on ne la stocke pas !
Plutot que de flagger les données (sans doute pour l'exercice), on va chercher à stopper l'opération, des fois qu'une donnée ne soit pas conforme et donc possiblement nocive.

Autrement, il aurait été possible de revoir la conception de l'event et de faire en sorte de corriger les défauts (ceux qu'on arrive à voir).
Exemple:  - Un statut inconnu deviendra un status par défaut OU engendrera une suppression de cette donnée
          - Une valeur de batterie hors de 0 et 100 sera mise à 0 OU engendrera une suppression de cette donnée
          - Une date arrivée après la date d'aujourd'hui sera remplacée par la date d'aujourd'hui OU engendrera une suppression de cette donnée. On veillera aussi à bien utiliser le bon formatage pour les dates, afin de ne pas se retrouver avec un mauvais format de date.


### Stratégie de scaling en production

> Quels seraient les points de scaling de cette app si elle devait passer en production avec un volume de données 100x supérieur ?
Afin de faire grandir cette application, il serait pertinant de retirer l'offset de la requete pour /events afin d'afficher tous les résultats possibles.
L'instruction COUNT(*) OVER() semble assez couteuse si la base de donnée ait à grandir.
J'ajoute que l'utilisation de SQlite est intéressante pour une application à une base de données de petite taille, mais il serait pertinant de passer vers PostgreSQL afin de gérer de potentielles connexion multiples.

### Question monitoring

> Comment détecteriez-vous un problème de performance en production sur l'endpoint `/events` ?
Comme énoncé plus haut, il faudra regarder au niveau du temps du sql, pour voir s'il n'est pas possible de tout optimiser en utilisant un index moins important, ou minimiser les COUNT(*). La technologie SQlite ne permet pas forcement un acces simultané aux données aussi bon que PostgreSQL.
### Axes d'amélioration

> Donnez 3 axes d'amélioration de votre code si vous aviez 1 jour de plus.
Revoir la requete du  /events
Revoir la conception de Event, en général, pour éviter les jeux de données qui sont certes flaggés, mais pas rejetées
Migrer vers une BDD Postgresql de façon à avoir une db plus scalable dans le temps

## Objectif du test

Ce test vise à évaluer votre capacité à concevoir et implémenter une application full-stack en conditions proches de la production.

Nous portons une attention particulière à :
- la qualité du code
- la structuration
- la gestion des cas réels (edge cases)
- la réflexion autour de la performance et du passage à l’échelle

## Workflow attendu

1. Fork du repository
2. Créer une branche dédiée (ex: feature/telemetry)
3. Développer sur cette branche
4. Ouvrir une Pull Request vers main

Les push directs sur main sont bloqués

La qualité des commits et du workflow Git fait partie de l’évaluation


## Attendus importants

- L’API doit rester performante (<200ms sur 10k+ événements)
- Les données invalides doivent être traitées proprement (validation ou signalement)
- Une structuration claire du code est attendue (pas de code monolithique)
- Le projet n’a pas besoin d’être complet : la qualité prime sur l’exhaustivité

Il est tout à fait acceptable de ne pas tout terminer. Nous privilégions la qualité, la clarté des choix techniques et la capacité d’analyse.
