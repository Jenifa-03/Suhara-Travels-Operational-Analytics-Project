# Corrected re-run of notebooks 03–08 (seat-count fix)

**Why:** the raw `Seat Numbers` field ends with a descriptor such as `5 seats`. The as-submitted notebooks counted the numeric part of that descriptor as an extra seat for every booking, giving 55,091 seats (2.46 per booking) instead of 32,672 (1.46). All seat-based results (demand, capacity, occupancy, repeated-seat counts, diagnoses) were affected; booking counts, revenue and cancellation counts were not.

**What changed:** only the seat parsing. In `nb03`/`nb05` the descriptor is stripped when the Seat Numbers column is read/parsed; in `nb04`/`nb07` the same regex (`\d+\s*seats?\s*$`, case-insensitive) is applied at the start of `parse_seat_tokens`. Everything else is the original notebook code. The original notebooks and outputs were **not** modified.

**Validation of the harness:** running the same scripts *without* the fix reproduced the evidence pack exactly (55,091 seats; 5,651 repeated trip-seat combinations; diagnosis split 32/19/18/17/4; average actionability 76.69, confidence 93.64).

**Run:** create a base folder containing `cleaned_data/Bookings_Cleaned.xlsx`, `cleaned_data/Cancellations_Cleaned.xlsx` and `analysis_ready/*.xlsx`, then
```bash
export SUHARA_BASE=/path/to/base
for n in 04 07 08 03 05 06; do python3 scripts/nb$n.py; done   # 04 -> 07 -> 08 must run in this order
python3 scripts/holdout_validation.py $SUHARA_BASE
```
`outputs/` holds the aggregated results of this re-run (no passenger-level data). Keep it out of version control.

**Expected checks:** nb03 → 32,672 seats, 1.46/booking, 463 repeated trip-seat combinations; nb05 → 0 trips exceeding capacity; nb04 → WMAPE 31.2 / 32.8 / 21.6 (same models selected); nb08 → diagnoses 38/20/16/11/5, actions 49/36/5, priority 49/20/21.
