import type { DailySnapshot } from "@vitals/core";

const fallback: DailySnapshot = {
  date: "2026-08-22",
  body: { weight: 79.2, bodyFat: 18.4 },
  nutrition: { calories: 2143, protein: 161, carbs: 213, fat: 71, fiber: 29 },
  activity: { steps: 10431, distance: 7.8, activeCalories: 642, totalCalories: 2638 },
  cardiovascular: { restingHr: 51, hrv: 54 },
  sleep: { duration: 468, score: 82 },
  recovery: { stress: 27, bodyBatteryMorning: 78 },
  training: { sessions: 1, duration: 52, calories: 381 }
};

async function getToday(): Promise<DailySnapshot> {
  try {
    const response = await fetch(`${process.env.API_INTERNAL_URL ?? "http://localhost:4000"}/api/v1/today`, { cache: "no-store" });
    if (!response.ok) return fallback;
    return (await response.json()).data;
  } catch { return fallback; }
}

const fmt = (value?: number) => value === undefined ? "—" : new Intl.NumberFormat("en-US").format(value);
const duration = (minutes?: number) => minutes === undefined ? "—" : `${Math.floor(minutes / 60)}h ${minutes % 60}m`;

function Metric({ label, value, note }: { label: string; value: string; note?: string }) {
  return <div className="metric"><span>{label}</span><strong>{value}</strong>{note && <small>{note}</small>}</div>;
}

export default async function Dashboard() {
  const data = await getToday();
  const energy = (data.activity.totalCalories ?? 0) - (data.nutrition.calories ?? 0);
  const date = new Date(`${data.date}T12:00:00`).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
  return <main>
    <header>
      <div><div className="brand"><span className="pulse" />VITALS</div><p>{date}</p></div>
      <div className="sync"><span>LAST SYNC</span><b><i /> Garmin · 4 min ago</b><b><i /> FatSecret · 12 min ago</b></div>
    </header>

    <section className="hero">
      <div><p className="eyebrow">YOUR BODY, IN CONTEXT</p><h1>Good momentum.<br/><em>Keep the signal clear.</em></h1></div>
      <div className="hero-stat"><span>28-DAY WEIGHT TREND</span><strong>−1.8 <small>kg</small></strong><p>−0.43 kg / week</p></div>
    </section>

    <div className="grid">
      <article className="card weight">
        <div className="card-title"><span>01</span><h2>WEIGHT</h2><b>↘ ON TRACK</b></div>
        <div className="big-number">{data.body.weight?.toFixed(1)} <small>kg</small></div>
        <div className="spark"><svg viewBox="0 0 500 90" preserveAspectRatio="none"><path d="M0,18 C45,26 60,12 100,30 S165,34 205,46 S265,36 300,57 S370,50 405,68 S465,57 500,77"/><circle cx="500" cy="77" r="5"/></svg></div>
        <div className="triplet"><Metric label="7D TREND" value="79.4 kg"/><Metric label="30D CHANGE" value="−1.8 kg"/><Metric label="RATE" value="−0.43 kg/wk"/></div>
      </article>

      <article className="card energy">
        <div className="card-title"><span>02</span><h2>ENERGY</h2><b>ESTIMATED</b></div>
        <div className="energy-row"><Metric label="INTAKE" value={`${fmt(data.nutrition.calories)} kcal`}/><span>−</span><Metric label="EXPENDITURE" value={`${fmt(data.activity.totalCalories)} kcal`}/></div>
        <div className="balance"><span>ESTIMATED ENERGY BALANCE</span><strong>−{fmt(energy)} <small>kcal</small></strong></div>
        <p className="fine">Based on Garmin expenditure and FatSecret intake.</p>
      </article>

      <article className="card nutrition">
        <div className="card-title"><span>03</span><h2>NUTRITION</h2></div>
        <div className="macro protein"><span>PROTEIN</span><strong>{fmt(data.nutrition.protein)}g</strong><div><i style={{width:"81%"}}/></div><small>81% of 200g target</small></div>
        <div className="macro-grid"><Metric label="CARBS" value={`${fmt(data.nutrition.carbs)} g`}/><Metric label="FAT" value={`${fmt(data.nutrition.fat)} g`}/><Metric label="FIBER" value={`${fmt(data.nutrition.fiber)} g`}/></div>
      </article>

      <article className="card activity">
        <div className="card-title"><span>04</span><h2>ACTIVITY</h2></div>
        <div className="steps"><strong>{fmt(data.activity.steps)}</strong><span>STEPS</span></div>
        <div className="triplet"><Metric label="DISTANCE" value={`${data.activity.distance ?? "—"} km`}/><Metric label="ACTIVE" value={`${fmt(data.activity.activeCalories)} kcal`}/><Metric label="TRAINING" value={duration(data.training.duration)} note="Strength"/></div>
      </article>

      <article className="card recovery">
        <div className="card-title"><span>05</span><h2>RECOVERY</h2><b>VS 28D BASELINE</b></div>
        <div className="recovery-grid">
          <Metric label="SLEEP" value={duration(data.sleep.duration)} note="+21 min ↗"/><Metric label="SLEEP SCORE" value={fmt(data.sleep.score)} note="Good"/>
          <Metric label="HRV" value={`${fmt(data.cardiovascular.hrv)} ms`} note="+6% ↗"/><Metric label="RHR" value={`${fmt(data.cardiovascular.restingHr)} bpm`} note="−2 bpm ↘"/>
          <Metric label="STRESS" value={fmt(data.recovery.stress)} note="−4 ↘"/><Metric label="BODY BATTERY" value={fmt(data.recovery.bodyBatteryMorning)} note="+8 ↗"/>
        </div>
      </article>
    </div>
    <footer><span>Vitals v0.1 · Demo data</span><a href="/privacy">Garmin MCP privacy notice</a><span>Track nothing twice.</span></footer>
  </main>;
}
