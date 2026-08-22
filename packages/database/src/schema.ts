import { bigint, date, doublePrecision, index, integer, jsonb, pgEnum, pgTable, text, timestamp, uniqueIndex, uuid } from "drizzle-orm/pg-core";

export const syncStatus = pgEnum("sync_status", ["pending", "running", "completed", "failed"]);

export const users = pgTable("users", {
  id: uuid("id").primaryKey().defaultRandom(),
  email: text("email").notNull().unique(),
  timezone: text("timezone").notNull().default("Europe/Lisbon"),
  createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow()
});

export const providerConnections = pgTable("provider_connections", {
  id: uuid("id").primaryKey().defaultRandom(), userId: uuid("user_id").notNull().references(() => users.id),
  provider: text("provider").notNull(), credentials: jsonb("credentials"), lastSyncedAt: timestamp("last_synced_at", { withTimezone: true }), createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow()
}, t => [uniqueIndex("provider_user_unique").on(t.userId, t.provider)]);

export const syncJobs = pgTable("sync_jobs", {
  id: uuid("id").primaryKey().defaultRandom(), provider: text("provider").notNull(), status: syncStatus("status").notNull().default("pending"),
  from: timestamp("from", { withTimezone: true }).notNull(), to: timestamp("to", { withTimezone: true }).notNull(), startedAt: timestamp("started_at", { withTimezone: true }), finishedAt: timestamp("finished_at", { withTimezone: true }),
  recordsReceived: integer("records_received").default(0), recordsCreated: integer("records_created").default(0), recordsUpdated: integer("records_updated").default(0), error: text("error")
});

export const metrics = pgTable("metrics", {
  id: bigint("id", { mode: "number" }).primaryKey().generatedAlwaysAsIdentity(), userId: uuid("user_id").notNull().references(() => users.id),
  date: date("date").notNull(), metric: text("metric").notNull(), value: doublePrecision("value").notNull(), unit: text("unit").notNull(), source: text("source").notNull(), sourceId: text("source_id"),
  measuredAt: timestamp("measured_at", { withTimezone: true }), importedAt: timestamp("imported_at", { withTimezone: true }).notNull().defaultNow()
}, t => [index("metrics_user_date_idx").on(t.userId, t.date), uniqueIndex("metrics_source_unique").on(t.userId, t.source, t.sourceId, t.metric)]);

export const workouts = pgTable("workouts", {
  id: uuid("id").primaryKey().defaultRandom(), userId: uuid("user_id").notNull().references(() => users.id), provider: text("provider").notNull(), providerId: text("provider_id").notNull(), type: text("type").notNull(),
  startedAt: timestamp("started_at", { withTimezone: true }).notNull(), endedAt: timestamp("ended_at", { withTimezone: true }), duration: integer("duration"), calories: integer("calories"), distance: doublePrecision("distance"), averageHr: integer("average_hr"), maxHr: integer("max_hr"), trainingLoad: doublePrecision("training_load")
}, t => [uniqueIndex("workout_provider_unique").on(t.userId, t.provider, t.providerId)]);

export const dailySnapshots = pgTable("daily_snapshots", {
  id: bigint("id", { mode: "number" }).primaryKey().generatedAlwaysAsIdentity(), userId: uuid("user_id").notNull().references(() => users.id), date: date("date").notNull(), data: jsonb("data").notNull(), computedAt: timestamp("computed_at", { withTimezone: true }).notNull().defaultNow()
}, t => [uniqueIndex("snapshot_user_date_unique").on(t.userId, t.date)]);

export const goals = pgTable("goals", { id: uuid("id").primaryKey().defaultRandom(), userId: uuid("user_id").notNull().references(() => users.id), metric: text("metric").notNull(), value: doublePrecision("value").notNull(), unit: text("unit").notNull() });
export const insights = pgTable("insights", { id: uuid("id").primaryKey().defaultRandom(), userId: uuid("user_id").notNull().references(() => users.id), type: text("type").notNull(), severity: text("severity").notNull(), title: text("title").notNull(), description: text("description").notNull(), evidence: jsonb("evidence").notNull(), confidence: text("confidence").notNull(), startDate: date("start_date"), endDate: date("end_date"), createdAt: timestamp("created_at", { withTimezone: true }).notNull().defaultNow() });
