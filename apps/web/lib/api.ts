export interface Bank {
  instrument: string; version: string; name: string; framework: string; language: string;
  total: number; source: string; license: string; order: string;
}
export interface Questions extends Bank {
  items: {id: string; wording: string}[];
  response_scale: string[];
  facets: Record<string,string>;
}
export interface Summary {
  language?: "en"|"ru"|"kk"; adaptation_sha256?: string|null;
  id: string; instrument: string; version: string; created_at: string; finalized_at: string | null;
  total: number; answered: number; revision: number;
}
export type Assessment = Summary & { answers: Record<string,number> };
export interface Scale {
  raw_score: number; normalized_scale_score: number; answered: number; total: number;
  raw_minimum: number; raw_maximum: number;
}
export interface Report {
  questionnaire_language?:string; adaptation_sha256?:string|null;
  instrument: string; instrument_version: string; scoring_version: string; finalized_at: string;
  domains: Record<string,Scale>; facets: Record<string,Scale>;
  domain_response_counts?: Record<string,number[]>;
  quality: { flags: string[]; longest_same_option_run: number; timed_responses: number; median_recorded_ms: number | null; };
}
export interface Profile { username: string | null; ai_enabled: boolean; research_enabled: boolean; research_withdrawal: boolean }
export interface Notes {
  turns?: {intent:string;focus:string[];locale:string; observations: {text:string;evidence:string[]}[];questions:string[]}[];
  observations: {text: string; evidence: string[]}[];
  questions: string[];
}
export class ApiError extends Error {
  constructor(readonly status: number, message: string) { super(message); }
}
export async function api<T>(path: string, method = "GET", payload?: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch("/api/v1" + path, {
    method, cache: "no-store", signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(30000)]) : AbortSignal.timeout(30000),
    headers: payload === undefined ? {} : {"Content-Type": "application/json"},
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  if (!response.ok) {
    const failure = await response.json().catch(() => ({})) as {detail?: string};
    throw new ApiError(response.status, failure.detail ?? response.statusText);
  }
  if (response.status === 204) return undefined as T;
  return await response.json() as T;
}
export const url = (id: string) => "/assessments/" + encodeURIComponent(id);
export const form = (bank: {instrument:string; version:string}) => "/instruments/" + bank.instrument + "/" + bank.version;
export const domainOrder = ["O","C","E","A","N"] as const;
export const progress = (answered: number, total: number) => total ? Math.round(answered * 100 / total) : 0;
