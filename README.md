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

Exemple d'appel :

```bash
curl "http://localhost:8000/events?device=anafi&status=flying&limit=10&offset=0&sort=desc"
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

### Gestion implémentée des données pathologiques

Les 3 événements pathologiques sont **retournés** par l'API (ils ne cassent pas la requête) et sont **signalés explicitement** dans `GET /events` :

- `is_anomaly: true` si au moins une anomalie est détectée
- `anomaly_reason` avec la/les cause(s) concaténée(s) avec des retours à la ligne (`\n`)
- `anomaly_count` au niveau de la réponse paginée

Règles appliquées :

- `status` hors liste autorisée (`flying`, `landing`, `idle`, `takeoff`) -> anomalie `status does not match known values`
- `battery < 0` ou `battery > 100` -> anomalie `battery is out of range`
- `timestamp < 2026-01-01T00:00:00Z` -> anomalie `timestamp is out of order`

Exemple de ligne retournée :

```json
{
  "id": 10002,
  "device": "bebop",
  "status": "unknown",
  "battery": -5,
  "timestamp": "2025-12-31T23:59:00+00:00",
  "is_anomaly": true,
  "anomaly_reason": "battery is out of range (-5)\nstatus does not match known values: 'unknown'\ntimestamp is out of order"
}
```

---

### Choix techniques

> Expliquez vos principaux choix d'implémentation : stack, librairies, décisions d'architecture notables.

- **Backend FastAPI + aiosqlite** : API async simple et rapide à mettre en place pour un test technique, avec accès SQL explicite (pas d'ORM) pour garder le contrôle des requêtes et de leurs performances.
- **Architecture en couches** : séparation `routers -> services -> repositories` pour isoler transport HTTP, logique métier/validation et accès données. Cette structure facilite les tests unitaires et les évolutions.
- **Validation/signalement des anomalies** : les événements pathologiques du dataset ne font pas échouer l'API ; ils sont retournés avec `is_anomaly` et `anomaly_reason` pour garder la traçabilité côté dashboard.
- **Optimisation de pagination** : `COUNT(*) OVER()` permet de récupérer page + total dans une seule requête SQL sur `/events`.
- **Frontend React + TypeScript** : typage strict des contrats API, hooks dédiés (`useEvents`, `useStats`), debounce sur recherche et AbortController pour éviter les appels obsolètes. Le rafraîchissement global est déclenché depuis `App` et propagé via `refresh()` sur les hooks.
- **Observabilité minimale intégrée** : logs JSON structurés + header `X-Response-Time` sur `/events` et `/stats` pour une première base d'analyse de latence.

### Limitations connues

- Le tri `Nb anomalies` du dashboard est réalisé côté frontend et s'applique à la page courante déjà récupérée.
- La pagination SQL via `OFFSET` se dégrade sur des profondeurs de page élevées.
- SQLite convient au test technique, mais limite la concurrence en écriture pour un usage production.

### Stratégie de scaling en production

> Quels seraient les points de scaling de cette app si elle devait passer en production avec un volume de données 100x supérieur ?

- **Base de données** : migrer de SQLite vers PostgreSQL (ou MySQL) pour concurrence, index avancés, partitionnement temporel et meilleure tenue en charge.
- **Indexation & requêtes** : conserver les index de filtres fréquents (`device`, `status`, `timestamp`) et ajouter des index composites alignés sur les patterns réels (ex. `status,timestamp`), avec revue via `EXPLAIN ANALYZE`.
- **Partitionnement** : partition par plage de temps (jour/semaine/mois) pour limiter le volume scanné sur les recherches temporelles.
- **Cache** : mettre en cache `/stats` (Redis, TTL court) et potentiellement certains filtres fréquents de `/events` si la fraîcheur attendue le permet.
- **Scalabilité applicative** : exécuter plusieurs workers API derrière un load balancer et externaliser les traitements lourds (ingestion, nettoyage) en jobs asynchrones.

### Question monitoring

> Comment détecteriez-vous un problème de performance en production sur l'endpoint `/events` ?

- **Métriques endpoint** : exposer p50/p95/p99 de latence, taux d'erreur, RPS et taux de timeouts spécifiquement pour `GET /events`.
- **APM/Tracing** : instrumenter l'endpoint (OpenTelemetry) pour distinguer temps applicatif vs temps SQL et identifier les spans lents.
- **Logs corrélables** : enrichir les logs structurés avec `request_id`, paramètres de requête (`limit`, `offset`, filtres), taille de réponse et temps DB pour corrélation rapide.
- **Alerting** : alerte automatique si p95 dépasse un SLO (ex. 200ms sur N minutes) ou si le taux d'erreur/timeouts franchit un seuil.
- **Analyse SQL** : monitorer les requêtes lentes (slow query log) et vérifier régulièrement le plan d'exécution pour détecter une dérive d'index/perf.

### Axes d'amélioration

> Donnez 3 axes d'amélioration de votre code si vous aviez 1 jour de plus.

1. **Tests automatisés** : ajouter des tests backend (service + API) et frontend (hooks + composants) couvrant filtres/pagination/performance et les trois événements pathologiques.
2. **Monitoring de bout en bout** : brancher OpenTelemetry + Prometheus/Grafana, avec dashboards/alertes prêts pour production.
3. **Data layer** : migration vers PostgreSQL, ajout de migration tooling (Alembic).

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
