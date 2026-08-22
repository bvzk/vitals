import Fastify from "fastify";
import cors from "@fastify/cors";
import type { DailySnapshot } from "@vitals/core";

const app = Fastify({ logger: true });
await app.register(cors, { origin: process.env.NODE_ENV === "production" ? false : true });

const today: DailySnapshot = {
  date: new Intl.DateTimeFormat("en-CA", { timeZone: process.env.APP_TIMEZONE ?? "Europe/Lisbon" }).format(new Date()),
  body: { weight: 79.2, bodyFat: 18.4 },
  nutrition: { calories: 2143, protein: 161, carbs: 213, fat: 71, fiber: 29 },
  activity: { steps: 10431, distance: 7.8, activeCalories: 642, totalCalories: 2638 },
  cardiovascular: { restingHr: 51, hrv: 54 },
  sleep: { duration: 468, score: 82, deep: 74, rem: 96, light: 280 },
  recovery: { stress: 27, bodyBatteryMorning: 78, bodyBatteryHigh: 86, bodyBatteryLow: 21 },
  training: { sessions: 1, duration: 52, calories: 381, load: 74 }
};

app.get("/health", async () => ({ status: "ok", version: "0.1.0" }));
app.get("/api/v1/today", async () => ({ data: today, meta: { demo: true, timezone: process.env.APP_TIMEZONE ?? "Europe/Lisbon" } }));
app.get("/api/v1/days/:date", async (request, reply) => {
  const { date } = request.params as { date: string };
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return reply.code(400).send({ error: "Invalid date" });
  return { data: { ...today, date }, meta: { demo: true } };
});

const port = Number(process.env.PORT ?? 4000);
await app.listen({ port, host: "0.0.0.0" });
