export type Mode = 'LIVE' | 'DEMO'
export interface Labelled { mode: Mode; data_label: string }
export interface Metrics { forecast_demand: number | null; estimated_capacity: number | null; active_seats: number | null; occupancy: number | null; cancellation_rate: number | null; revenue: number | null }
export interface Gaps { demand_pct: number | null; occupancy_pts: number | null; cancellation_pts: number | null; revenue_pct: number | null }
export interface GapCats { demand: string; occupancy: string; cancellation: string; revenue: string }
export interface ScenarioSnapshot { action: string; demand: number | null; active_seats: number | null; occupancy: number | null; cancellation_rate: number | null; revenue: number | null; assumptions: { demand_lift: number; cancellation_reduction: number } | null; label: string }
export type Priority = 'High Priority' | 'Medium Priority' | 'Low Priority' | 'Monitor'
export interface Recommendation {
  id: string; service: string; origin: string; destination: string; date: string
  diagnosis: string; root_cause: string; action: string; priority: Priority
  actionability: number | null; confidence_percent: number | null; confidence_band: string
  do: string; dont: string; narrative: string; business_state: string
  metrics: Metrics
  benchmark: { demand: number | null; occupancy: number | null; cancellation_rate: number | null; revenue: number | null }
  gaps: Gaps; gap_categories: GapCats; scenario: ScenarioSnapshot
  decision?: { decision: 'accepted' | 'dismissed'; at: string; note?: string | null } | null
}
export interface WindowAgg {
  days: number; forecast_demand: number; active_seats: number; avg_occupancy: number; avg_cancellation: number; revenue: number
  gaps: Gaps & { categories: GapCats }; dominant_diagnosis: string; dominant_action: string; high_priority_days: number
  avg_actionability: number; avg_confidence: number; diagnosis_counts: Record<string, number>
}
export interface RouteCard {
  service: string; id: string; origin: string; destination: string; forecast_eligible: boolean; coverage_percent: number
  observed_dates: number; expected_dates: number; estimated_capacity: number | null; observed_max_seats: number | null
  benchmark: Record<string, number> | null; revenue_summary: Record<string, number> | null
  selected_model: { model: string; wmape_percent: number } | null; forecast: WindowAgg | null; window?: WindowAgg | null
}
export interface Pulse { metric: string; gap: number; unit: string; category: string; direction: 'up' | 'down' | 'flat' }
export interface Overview extends Labelled {
  horizon_days: number; period: { start: string; end: string }
  kpis: { forecast_demand: number; active_seats: number; avg_occupancy: number; revenue: number; avg_cancellation: number; routes_needing_attention: number; critical_decisions: number; recommended_actions: number; services_total: number; services_forecasted: number }
  pulse: Pulse[]; diagnosis_counts: Record<string, number>; business_state_counts: Record<string, number>
  daily: { Forecast_Date: string; demand: number; active: number; revenue: number; occupancy: number; cancellation: number; bench_demand: number; bench_revenue: number }[]
  top_decisions: Recommendation[]; routes: RouteCard[]; coverage_limited_services: string[]
  timeline: { step: string; detail: string }[]
}
export interface Health extends Labelled { status: string; synced_at: string; services: number; forecasted_services: number; forecast_start: string; forecast_end: string; llm: { provider: string; configured: boolean; fallback: string } }
export interface RouteDetail extends RouteCard, Labelled { recommendations: Recommendation[]; history: Record<string, number | string>[]; limitation: string | null }
export interface ForecastSeries { service: string; history: { 'Journey Date': string; Seats_Booked: number }[]; forecast: { Forecast_Date: string; Forecasted_Demand_Seats: number; Historical_Avg_Demand: number; Demand_Gap_Percent: number }[]; benchmark_demand: number | null; trend: string; gap_category: string; model: { name: string; wmape_percent: number } | null }
export interface ForecastResp extends Labelled { series: ForecastSeries[]; uncertainty: string; weekday_pattern: { service: string; weekday: string; avg_seats: number }[] }
export interface OccRoute { service: string; estimated_capacity: number; avg_forecast_demand: number; avg_active_seats: number; avg_occupancy: number; historical_avg_occupancy: number; state: string; state_counts: Record<string, number>; daily: { Forecast_Date: string; Expected_Occupancy_Percentage: number; Expected_Active_Seats: number; Forecasted_Demand_Seats: number }[]; days_over_capacity: number }
export interface OccResp extends Labelled { thresholds: { state: string; rule: string }[]; routes: OccRoute[]; capacity_note: string }
export interface CancelResp extends Labelled { monthly_history: { service: string; month: string; rate: number; cancelled_seats: number }[]; routes: { service: string; historical_rate: number; predicted_rate: number; gap_pts: number; gap_category: string; predicted_cancelled_seats: number; daily: { Forecast_Date: string; Predicted_Cancellation_Rate: number; Historical_Avg_Cancellation: number; Cancellation_Gap_Points: number }[] }[]; gap_distribution: Record<string, number>; caveat: string }
export interface RevResp extends Labelled { service_summary: Record<string, string | number>[]; monthly_history: { service: string; month: string; revenue: number }[]; routes: { service: string; forecast_revenue: number; benchmark_revenue: number; gap_pct: number; gap_category: string; revenue_per_active_seat: number; contribution_pct: number; daily: { Forecast_Date: string; Predicted_Revenue: number; Historical_Avg_Revenue: number }[] }[]; note: string }
export interface DiagResp extends Labelled { rules: { diagnosis: string; rule: string }[]; counts: Record<string, number>; items: Recommendation[] }
export interface RecList extends Labelled { count: number; items: Recommendation[] }
export interface RecDetail extends Labelled { recommendation: Recommendation; limitations: string[]; what_ai_does_not_know: string[] }
export interface Evidence extends Labelled { recommendation_id: string; recommendation: Recommendation; trail: { level: string; detail: string }[]; model_source: Record<string, string | null>; prediction_date: string; data_timestamp: string; scenario_assumptions: Record<string, { demand_lift: number; cancellation_reduction: number }> }
export interface ScenarioResult extends Labelled {
  recommendation_id: string; service: string; date: string; action: string
  assumptions: { demand_lift: number; cancellation_reduction: number; custom: boolean }
  base: { demand: number; active_seats: number; occupancy: number; cancellation_rate: number; revenue: number; business_state: string; diagnosis: string }
  scenario: { demand: number; active_seats: number; occupancy: number | null; cancellation_rate: number; revenue: number; business_state: string; diagnosis: string }
  change: { occupancy_pts: number | null; revenue: number; revenue_pct: number | null }; exceeds_capacity: boolean; label: string
}
export interface Explain extends Labelled { recommendation_id: string; explanation: { business_situation: string; primary_reason: string; recommendation: string; why: string; avoid: string; key_evidence: string[]; confidence: string; scenario_note: string }; provider: string; status: string; consistency: string; unsupported_numbers: string[]; note: string | null; question_blocked: boolean }
export interface DQResp extends Labelled { audit: Record<string, Record<string, unknown>>; coverage: { Service: string; Observed_Dates: number; Expected_Dates: number; Coverage_Percent: number; Min_Date: string; Max_Date: string; Forecast_Eligible: boolean }[]; coverage_threshold_percent: number; limitations: string[]; chain: string[] }
export interface ModelResp extends Labelled { comparison: { Service: string; Model: string; MAE: number; RMSE: number; WMAPE_Percent: number; Validation_Observed_Days: number }[]; selected: { Service: string; Model: string; WMAPE_Percent: number }[]; selection_rule: string; pipeline: { component: string; model: string }[]; forecast_horizon_days: number; validation_days: number; candidates: string[] }
export interface ScenariosResp extends Labelled { assumptions: { action: string; demand_lift: number; cancellation_reduction: number }[]; disclaimer: string }
