# Vitals — Product & Technical Specification v0.1

## 1. Product

**Name:** Vitals
**Web:** `vitals.bvzk.io`
**Type:** Open-source, self-hosted personal health analytics
**Initial integrations:** Garmin + FatSecret

### Core idea

> **Track nothing twice.**

Vitals не є fitness tracker, calorie tracker чи заміною Garmin/FatSecret.

Користувач продовжує:

* носити Garmin;
* зважуватися через Garmin-connected scale;
* записувати їжу у FatSecret;
* тренуватися як зазвичай.

Vitals автоматично збирає ці дані, нормалізує їх і будує longitudinal analytics.

```text
Garmin ─────────────┐
                    │
                    ▼
               ┌─────────┐
FatSecret ────►│ VITALS  │
               └────┬────┘
                    │
          ┌─────────┼──────────┐
          ▼         ▼          ▼
        Trends   Analytics   Insights
```

Головне питання продукту:

> **How is what I'm doing affecting my body?**

---

# 2. Product principles

### 2.1 Track nothing twice

У Vitals v0.1 немає власного food logger, workout logger чи weight logger.

### 2.2 Own your data

Користувач може self-host систему та експортувати всі normalized data.

### 2.3 Provider agnostic

Core не повинен знати специфіку Garmin/FatSecret.

```ts
HealthProvider
NutritionProvider
```

Garmin/FatSecret — лише adapters.

### 2.4 Trends > individual measurements

`79.7 → 80.2 kg` саме по собі практично нічого не означає.

Vitals працює з trend/baseline/window.

### 2.5 Explainable analytics

Ніяких:

> AI says your recovery is bad.

Натомість:

```text
Recovery below baseline

HRV       -11%
RHR       +4 bpm
Sleep     -42 min
Stress    +18%

vs your 28-day baseline
```

### 2.6 Raw data ≠ derived data

Зберігати окремо:

```text
raw/imported
normalized
derived
```

Щоб алгоритми можна було змінювати й перераховувати історію.

---

# 3. Target user

v0.1:

> Tech-savvy person using Garmin + FatSecret who wants better analytics over their own health data.

Не будуємо SaaS для масового користувача на першій версії.

Основний сценарій:

```text
I already collect the data.
I want to understand it.
```

---

# 4. Data sources

## Garmin

Garmin — primary health/activity/body provider.

Потрібні категорії:

**Body**

```text
weight
body_fat_percentage
bmi
muscle_mass        // if available
water_percentage   // if available
```

**Activity**

```text
steps
distance
active_calories
total_calories
floors
```

**Cardiovascular**

```text
resting_heart_rate
average_heart_rate
max_heart_rate
hrv
```

**Recovery**

```text
body_battery
stress
```

**Sleep**

```text
sleep_start
sleep_end
sleep_duration
sleep_score

deep_sleep
light_sleep
rem_sleep
awake_time
```

**Training**

```text
activity_type
started_at
duration
distance
calories
average_hr
max_hr
training_load // when available
```

Important: availability залежить від Garmin device/API/import method.

Adapter повинен gracefully працювати з відсутніми metrics.

---

# 5. FatSecret

FatSecret — nutrition provider.

Vitals цікавлять **daily aggregates**, а не власний каталог продуктів.

```text
calories
protein
carbohydrates
fat
fiber // when available
```

Опціонально для майбутнього:

```text
breakfast
lunch
dinner
snacks
individual food entries
```

Але для v0.1 individual foods нам не потрібні.

Це також зменшує проблеми зі storage/API restrictions.

---

# 6. Provider architecture

Core interface приблизно:

```ts
interface HealthProvider {
    sync(from: Date, to: Date): Promise<HealthData>;
}

interface NutritionProvider {
    sync(from: Date, to: Date): Promise<NutritionData>;
}
```

Implementations:

```text
providers/
    garmin/
    fatsecret/
```

Майбутнє:

```text
providers/
    apple-health/
    whoop/
    oura/
    strava/
    cronometer/
    csv/
```

---

# 7. Normalized data model

Не робимо:

```text
garmin_weight
garmin_sleep
fatsecret_calories
```

Core працює зі своїми entities.

## DailyMetric

```ts
{
    userId,
    date,

    metric,
    value,
    unit,

    source,
    sourceId,

    measuredAt,
    importedAt
}
```

Наприклад:

```json
{
  "date": "2026-08-22",
  "metric": "resting_heart_rate",
  "value": 52,
  "unit": "bpm",
  "source": "garmin"
}
```

---

# 8. DailySnapshot

Це головний aggregate.

```ts
DailySnapshot {
    date: Date;

    body: {
        weight?: number;
        bodyFat?: number;
    };

    nutrition: {
        calories?: number;
        protein?: number;
        carbs?: number;
        fat?: number;
        fiber?: number;
    };

    activity: {
        steps?: number;
        distance?: number;
        activeCalories?: number;
        totalCalories?: number;
    };

    cardiovascular: {
        restingHr?: number;
        hrv?: number;
    };

    sleep: {
        duration?: number;
        score?: number;
        deep?: number;
        rem?: number;
        light?: number;
    };

    recovery: {
        stress?: number;
        bodyBatteryMorning?: number;
        bodyBatteryHigh?: number;
        bodyBatteryLow?: number;
    };

    training: {
        sessions?: number;
        duration?: number;
        calories?: number;
        load?: number;
    };
}
```

---

# 9. Workouts

Workouts треба зберігати окремо.

```ts
Workout {
    id
    provider
    providerId

    type

    startedAt
    endedAt

    duration

    calories
    distance

    averageHr
    maxHr

    trainingLoad
}
```

Наприклад:

```text
Strength Training
52 min
381 kcal
Avg HR 121
Max HR 161
```

---

# 10. Dashboard

Route:

```text
/
```

Головний dashboard показує **сьогодні + поточні trends**.

### Header

```text
VITALS

Saturday, August 22

Last sync
Garmin       4 min ago
FatSecret    12 min ago
```

---

# 11. Today / Daily view

Route:

```text
/day/2026-08-22
```

або `/today`.

### Body

```text
WEIGHT

79.2 kg

7d trend       79.4
30d            -1.8 kg
Rate           -0.43 kg/week
```

### Energy

```text
ENERGY

Intake            2,143 kcal
Expenditure       2,638 kcal
──────────────────────────
Estimated deficit   495 kcal
```

Не називати це точним deficit.

UI:

> Estimated energy balance

бо Garmin expenditure є estimate.

### Nutrition

```text
NUTRITION

Calories    2,143
Protein       161 g
Carbs         213 g
Fat            71 g
Fiber          29 g
```

### Activity

```text
ACTIVITY

Steps       10,431
Distance      7.8 km
Active        642 kcal

Strength
52 min
```

### Recovery

```text
RECOVERY

Sleep          7h 48m
Sleep score        82
HRV              54 ms
RHR              51 bpm
Stress               27
Body Battery         78
```

---

# 12. Trends

Route:

```text
/trends
```

Ranges:

```text
7D
30D
90D
6M
1Y
ALL
```

Metrics selectable:

```text
Weight
Calories In
Calories Out
Protein
Steps
Sleep
HRV
RHR
Body Battery
Stress
Training
```

Не робити 12 graphs одночасно.

Один головний graph + metric selector.

---

# 13. Weight analytics

Це одна з core features.

Зберігаємо raw:

```text
Aug 20    79.7
Aug 21    79.1
Aug 22    79.5
```

Але UI primary показує smoothed trend.

Для v0.1:

**7-day exponentially weighted moving average.**

Рахуємо:

```text
current_weight
trend_weight
7d_change
30d_change
weekly_rate
```

UI:

```text
WEIGHT TREND

Current          79.5 kg
Trend            79.3 kg

7 days           -0.4 kg
30 days          -1.7 kg

Current rate
-0.42 kg/week
```

---

# 14. Energy analytics

Спочатку:

```text
reported_balance =
Garmin total expenditure
-
FatSecret intake
```

Наприклад:

```text
2638 - 2143 = 495 kcal
```

Але це тільки **reported/estimated balance**.

---

# 15. Adaptive TDEE

Одна з головних фіч Vitals.

Має бути два значення:

```text
Garmin expenditure
Observed expenditure
```

Observed TDEE визначається через:

```text
nutrition intake
+
observed weight trend
```

Спрощена модель:

```text
observed_tdee =
average_calorie_intake
+
energy_equivalent(weight_loss)
```

Але не використовувати тупо кожен день:

```text
1 kg = 7700 kcal
```

на короткому window.

Для v0.1 беремо minimum:

**28 days of data.**

Показуємо confidence.

```text
OBSERVED ENERGY EXPENDITURE

Garmin
2,742 kcal/day

Observed
2,615 kcal/day

Difference
-127 kcal/day

Confidence
Moderate
```

При недостатній кількості даних:

```text
Collecting baseline

18 / 28 days
```

---

# 16. Baselines

Для recovery metrics використовуємо rolling baseline.

Default:

```text
28 days
```

Наприклад:

```text
HRV today
48 ms

28d baseline
54 ms

Deviation
-11.1%
```

Те саме:

```text
HRV
RHR
Sleep
Stress
Body Battery
```

---

# 17. Recovery

У v0.1 **не створюємо proprietary recovery score**.

Показуємо:

```text
RECOVERY

HRV
54 ms
+6% vs baseline

RHR
51 bpm
-2 bpm vs baseline

Sleep
7h 48m
+21 min

Body Battery
78
+8

Stress
27
-4
```

Так значно чесніше.

---

# 18. Weekly report

Route:

```text
/reports/weekly
```

Автоматично генерується за останні 7 днів.

```text
WEEK 34

BODY

Weight trend
79.8 → 79.3 kg

Change
-0.5 kg

────────────────────

ENERGY

Avg intake
2,087 kcal

Garmin expenditure
2,643 kcal

Estimated balance
-556 kcal/day

────────────────────

NUTRITION

Protein
158 g/day

Carbs
207 g/day

Fat
69 g/day

────────────────────

TRAINING

Strength       3
Swimming       2

Training time
4h 38m

────────────────────

RECOVERY

Sleep        +12 min
HRV          +3%
RHR          -1 bpm
Stress       stable
```

---

# 19. Insights engine v0.1

**Без LLM.**

Rule-based.

Приклади:

### Weight

```text
Your 30-day weight trend is
-0.43 kg/week.
```

### Protein

Якщо заданий target:

```text
You hit your protein target
6 of the last 7 days.
```

### Recovery

```text
Your HRV has been below baseline
for 4 consecutive days.
```

### Sleep

```text
Average sleep this week is
34 minutes lower than your
28-day baseline.
```

### Energy

```text
Your observed weight change suggests
Garmin may be overestimating expenditure
by approximately 130 kcal/day.
```

---

# 20. Insights повинні мати evidence

Data structure:

```ts
Insight {
    type
    severity

    title
    description

    metric
    currentValue
    baselineValue

    startDate
    endDate

    confidence
}
```

UI може дозволяти натиснути:

**Why?**

і показувати дані, на яких зроблений висновок.

---

# 21. Goals

Settings:

```text
Weight goal
optional

Weekly weight change target
optional

Daily protein target
optional

Sleep target
optional

Steps target
optional
```

Calories target я б **не робив mandatory**.

Vitals повинен аналізувати фактичні дані, а не перетворюватися на diet app.

---

# 22. Sync engine

Потрібна окрема abstraction:

```text
SyncJob
```

```ts
{
    provider
    startedAt
    finishedAt
    status

    from
    to

    recordsReceived
    recordsCreated
    recordsUpdated

    error
}
```

Sync має бути **idempotent**.

Повторний import того самого Garmin activity не створює duplicate.

---

# 23. Initial sync

Після setup:

```text
Connecting Garmin...
Connecting FatSecret...

Importing history...
```

Бажано дозволити:

```text
30 days
90 days
1 year
All available
```

Для першого MVP можна обмежити:

**90 days.**

Цього достатньо для baseline і TDEE.

---

# 24. Scheduled sync

Наприклад:

```text
Garmin       every 30 min
FatSecret    every 60 min
```

Але provider визначає можливу cadence.

Architecture не повинна вимагати саме polling — підтримуємо:

```text
poll
webhook
file import
```

---

# 25. Missing data

Це важливо.

Не перетворювати:

```text
no data
```

на:

```text
0
```

Наприклад:

```ts
protein: null
```

≠

```ts
protein: 0
```

Charts повинні мати gaps.

---

# 26. Time zones

Daily aggregation завжди прив'язаний до **user timezone**, а не UTC.

DB timestamps:

```text
UTC
```

Daily snapshots:

```text
Europe/Lisbon
2026-08-22
```

Timezone configurable.

---

# 27. Suggested DB

Я б брав **PostgreSQL**.

Core tables приблизно:

```text
users

provider_connections
sync_jobs

metrics
workouts

daily_snapshots

goals
insights

settings
```

Можна ще мати:

```text
provider_raw_data
```

для debugging/import replay.

Але треба продумати retention/privacy.

---

# 28. API

Навіть якщо UI монолітний, core API варто мати.

```text
GET /api/v1/today

GET /api/v1/days/:date

GET /api/v1/metrics
GET /api/v1/metrics/:metric

GET /api/v1/workouts

GET /api/v1/trends/weight
GET /api/v1/trends/recovery
GET /api/v1/trends/energy

GET /api/v1/reports/weekly

GET /api/v1/insights

POST /api/v1/sync/:provider
```

---

# 29. Stack

Я б для цього конкретного проекту не ускладнював.

### Backend

```text
Node.js
TypeScript
```

Framework:

```text
Fastify
```

або NestJS, якщо хочеться більше structure.

Особисто тут я б узяв **Fastify**.

### Frontend

```text
Next.js
React
TypeScript
```

### DB

```text
PostgreSQL
```

### ORM

```text
Drizzle
```

### Jobs

На старті навіть:

```text
pg-boss
```

щоб не піднімати Redis.

### Charts

```text
Recharts
```

### Deployment

```text
Docker
Docker Compose
```

У результаті:

```text
Next.js
   │
   ▼
Fastify API
   │
   ├── Analytics Engine
   ├── Insights Engine
   ├── Sync Engine
   │
   └── Providers
         ├── Garmin
         └── FatSecret
   │
   ▼
PostgreSQL
```

---

# 30. Repo structure

Я б робив monorepo:

```text
vitals/

apps/
  web/
  api/

packages/
  core/
  analytics/
  providers/
    garmin/
    fatsecret/

  database/
  shared/
  ui/

docker/
docs/

README.md
SPEC.md

docker-compose.yml
.env.example
```

Пізніше:

```text
providers/
  oura/
  whoop/
  apple-health/
  cronometer/
```

дуже природно додаються.

---

# 31. Self-hosting

Ideal setup:

```bash
git clone <repo>
cd vit
```
