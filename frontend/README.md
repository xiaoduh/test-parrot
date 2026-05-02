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
  "anomaly_count": 3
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
│   ├── models.py            # Pydantic schemas + validators
│   └── routers/
│       ├── events.py        # GET /events avec filtres et pagination
│       └── stats.py         # GET /stats

frontend/
├── src/
│   ├── api/client.ts        # fetch wrapper, AbortController
│   └── App.tsx              # Filtres, table paginée, highlighting anomalies
```

---

## Dataset — pièges volontaires

Le seed contient trois événements pathologiques intentionnels, marqués `is_anomaly = 1` en base.

| Piège                | Valeur                | Traitement appliqué                                 |
|----------------------|-----------------------|-----------------------------------------------------|
| Status inconnu       | `"unknown"`           | `warnings` renseigné, `is_anomaly` passé à `True`   |
| Batterie négative    | `-5`                  | `warnings` renseigné, `is_anomaly` passé à `True`   |
| Timestamp hors-ordre | `2025-12-31T23:59:00` | `warnings` renseigné, `is_anomaly` passé à `True`   |

La détection se fait via un `model_validator` Pydantic à la lecture. La donnée brute n'est pas modifiée en base — on ajoute juste une liste `warnings` qui explique pourquoi l'événement est considéré anormal. Côté frontend, les lignes concernées sont surlignées en rouge avec un `⚠` au survol.

---

## Choix techniques

**FastAPI + aiosqlite**  
J'ai choisi FastAPI pour son support natif de l'async et sa génération automatique de doc Swagger, utile pour tester les endpoints rapidement. `aiosqlite` était suffisant pour ce volume et évitait d'avoir à configurer une base externe.

**Index SQLite sur les colonnes filtrées**  
J'ai ajouté des index sur `device`, `status` et `timestamp` après avoir réalisé que sans eux, chaque requête avec filtre scannait toute la table. Avec les index, SQLite va directement aux lignes concernées, ce qui permet de tenir sous les 200ms même sur 10k lignes.

**`model_validator` Pydantic pour les edge cases**  
J'ai centralisé la détection des anomalies dans le modèle plutôt que dans les routers. L'avantage c'est que la règle s'applique partout où le modèle est utilisé, sans avoir à y penser à chaque fois. La donnée brute reste intacte en base.

**`is_anomaly` stocké en base**  
Ça permet de faire un `SUM(is_anomaly)` directement en SQL pour compter les anomalies, sans avoir à les recompter côté Python après lecture.

**React avec `useState` uniquement**  
Pas de Redux ou autre librairie de state — pour ce périmètre, `useState` dans le composant principal suffisait largement. J'ai ajouté un debounce de 300ms sur les filtres texte et un `AbortController` pour annuler la requête précédente quand les filtres changent avant que la réponse soit revenue.

---

## Stratégie de scaling en production

Si le volume passe à 1M+ événements, je vois trois problèmes principaux :

**1. SQLite ne tiendra pas**  
SQLite gère mal les écritures concurrentes à fort volume. Il faudrait migrer vers **PostgreSQL**, qui supporte nativement la concurrence et offre de meilleures performances sur les grosses tables.

**2. La pagination par offset devient lente**  
Avec `OFFSET 50000`, SQLite (ou Postgres) parcourt quand même les 50 000 premières lignes avant de les ignorer. Sur 1M+ lignes ça devient problématique. La solution serait une pagination par curseur : plutôt qu'un offset, on passe le dernier `timestamp` vu et on fait `WHERE timestamp < :last_seen LIMIT n`. Bien plus efficace car ça utilise directement l'index.

**3. `/stats` recalcule tout à chaque appel**  
`COUNT(*)` et `AVG()` sur 1M+ lignes à chaque requête, c'est coûteux. Un cache simple (Redis ou même un cache en mémoire avec TTL de 30 secondes) éviterait de tout recalculer en permanence alors que ces chiffres ne changent pas à la seconde.

---

## Question monitoring

Pour détecter un problème de performance sur `/events` en production, j'utiliserais deux niveaux :

D'abord les logs — le router logue déjà `duration_ms` sur chaque requête. En centralisant ces logs (avec un outil comme Grafana ou même un simple grep sur les logs), on peut repérer quand les requêtes commencent à dépasser les 200ms et sur quels filtres.

Ensuite, si le problème persiste, un `EXPLAIN ANALYZE` sur la requête SQL concernée permet de voir si un index n'est pas utilisé ou si c'est la pagination qui dégrade.

---

## Axes d'amélioration

**1. Ajouter des tests**  
Je n'ai pas eu le temps d'en écrire. La priorité serait des tests unitaires sur les validators Pydantic (pour s'assurer que les 3 edge cases sont bien détectés) et des tests d'intégration sur les endpoints avec une base SQLite en mémoire. Sans ça, on ne peut pas refactoriser en confiance.

**2. Remplacer la pagination offset par une pagination curseur**  
Comme expliqué dans la partie scaling, l'offset se dégrade sur les grandes tables. C'est un changement que je ferais assez tôt si le projet devait évoluer.

**3. Améliorer la gestion d'erreur côté frontend**  
Pour l'instant, une erreur affiche juste un message texte. Il manque un timeout explicite sur le fetch, la distinction entre erreur réseau et erreur serveur, et idéalement un bouton de retry.

---

## Ce que je n'ai pas eu le temps de faire

- Chart d'évolution de la batterie
- Panel de stats visuel côté frontend
- Tests automatisés
- Logging en JSON structuré (j'ai gardé le `basicConfig` par défaut)

J'ai fait le choix de finir proprement le backend avec une gestion correcte des edge cases plutôt que de bâcler un frontend plus complet.

---

## Objectif du test

Ce test vise à évaluer votre capacité à concevoir et implémenter une application full-stack en conditions proches de la production.

Nous portons une attention particulière à :
- la qualité du code
- la structuration
- la gestion des cas réels (edge cases)
- la réflexion autour de la performance et du passage à l'échelle

## Workflow attendu

1. Fork du repository
2. Créer une branche dédiée (ex: feature/telemetry)
3. Développer sur cette branche
4. Ouvrir une Pull Request vers main

Les push directs sur main sont bloqués.

La qualité des commits et du workflow Git fait partie de l'évaluation.

## Attendus importants

- L'API doit rester performante (<200ms sur 10k+ événements)
- Les données invalides doivent être traitées proprement (validation ou signalement)
- Une structuration claire du code est attendue (pas de code monolithique)
- Le projet n'a pas besoin d'être complet : la qualité prime sur l'exhaustivité

Il est tout à fait acceptable de ne pas tout terminer. Nous privilégions la qualité, la clarité des choix techniques et la capacité d'analyse.
