
## The bilan
One per run: `reports/player/bilan-YYYY-MM-DD-<n>.md`.
- What you tested: version (live date or branch@commit), what you covered, checklist rows done or skipped (with why).
- Findings, one block each: ID (PLY-001…), type (**broken** / **works badly** / **gap** / **unexpected**), severity (blocker/high/medium/low), where, exact steps, expected vs actual, screenshot path, probable owner.
- Numbers: how many things tried, how many failed.
- Re-tests: earlier findings, fixed or still open.
Then send the Master the bilan path, the count of each type and the top 5.

## Exercises with 🧠 {{PREFIX}}Brain
{{PREFIX}}Brain designs exercises (goal, setup, expected result, rules checked). Play them step by step, send it your full trace, and it tells you if the result is right and why. Mark those findings « exercise ».
