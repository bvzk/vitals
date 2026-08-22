export type Source = "garmin" | "fatsecret" | "manual";

export interface DailyMetric {
  userId: string;
  date: string;
  metric: string;
  value: number;
  unit: string;
  source: Source;
  sourceId?: string;
  measuredAt?: string;
  importedAt: string;
}

export interface DailySnapshot {
  date: string;
  body: { weight?: number; bodyFat?: number };
  nutrition: { calories?: number; protein?: number; carbs?: number; fat?: number; fiber?: number };
  activity: { steps?: number; distance?: number; activeCalories?: number; totalCalories?: number };
  cardiovascular: { restingHr?: number; hrv?: number };
  sleep: { duration?: number; score?: number; deep?: number; rem?: number; light?: number };
  recovery: { stress?: number; bodyBatteryMorning?: number; bodyBatteryHigh?: number; bodyBatteryLow?: number };
  training: { sessions?: number; duration?: number; calories?: number; load?: number };
}

export interface HealthProvider {
  sync(from: Date, to: Date): Promise<DailyMetric[]>;
}

export interface NutritionProvider {
  sync(from: Date, to: Date): Promise<DailyMetric[]>;
}

export function ewma(values: number[], span = 7): number | undefined {
  if (values.length === 0) return undefined;
  const alpha = 2 / (span + 1);
  return values.slice(1).reduce((trend, value) => alpha * value + (1 - alpha) * trend, values[0]);
}

export function percentDeviation(current?: number, baseline?: number): number | undefined {
  if (current === undefined || baseline === undefined || baseline === 0) return undefined;
  return ((current - baseline) / baseline) * 100;
}
