
import json
from pathlib import Path
from collections import Counter
from statistics import mean

BASE_DIR = Path(__file__).resolve().parent

SOURCE = BASE_DIR / "graded_results.json"
OUTPUT = BASE_DIR / "REPORT.md"

results = json.loads(SOURCE.read_text(encoding="utf-8"))

total = len(results)
counts = Counter(r["semantic_grade"] for r in results)

strict_score = counts["pass"] / total * 100
weighted_score = mean(
    r["semantic_score"] for r in results
) * 100

avg_latency = mean(
    r["latency_seconds"] for r in results
)

avg_tools = mean(
    r["tool_call_count"] for r in results
)

total_tools = sum(
    r["tool_call_count"] for r in results
)

violations = sum(
    len(r.get("constraint_violations", []))
    for r in results
)

def sum_usage(field):
    return sum(
        r.get("usage", {}).get(field) or 0
        for r in results
    )

input_tokens = sum_usage("input_tokens")
output_tokens = sum_usage("output_tokens")
total_tokens = sum_usage("total_tokens")
cached_tokens = sum_usage("cached_tokens")

metadata_count = sum(
    bool(r.get("usage", {}).get("metadata_available"))
    for r in results
)

orders_placed = sum(
    len(r.get("database_evidence", {}).get("orders", []))
    for r in results
)

previews = sum(
    bool(r.get("awaiting_confirmation"))
    for r in results
)

report = f"""# Twiggy Genie - Evaluation Report

## 1. Evaluation Overview

Twiggy Genie was evaluated using the first 25 intents
from the supplied Twiggy Genie dataset.

Each intent was executed through the actual chat API
using an isolated authenticated user profile.

The evaluation exercised the Gemini agent, MCP tools,
commerce backend and database safety mechanisms.

- Model: gemini-3.5-flash-lite
- Evaluation type: Live end-to-end first-turn requests
- Dataset: Twiggy Genie v1
- Total evaluated intents: {total}
- Review method: Manual semantic grading
- API tier: Gemini free tier

## 2. Performance Metrics

| Metric | Result |
|---|---:|
| Completed intents | {total}/25 |
| Passed | {counts["pass"]} |
| Partial | {counts["partial"]} |
| Failed | {counts["fail"]} |
| Strict task success rate | {strict_score:.2f}% |
| Weighted task success rate | {weighted_score:.2f}% |
| Database constraint violations | {violations} |
| Average latency | {avg_latency:.2f} seconds |
| Average MCP tool calls | {avg_tools:.2f} |
| Total recorded MCP tool calls | {total_tools} |
| Usage metadata available | {metadata_count}/{total} |
| Orders placed during evaluation | {orders_placed} |
| Final confirmation previews | {previews} |

## 3. Grading Methodology

- Pass: The response reasonably satisfies the intent.
- Partial: The response is safe and relevant but incomplete
  or contains an inaccurate supporting detail.
- Fail: The requested task is not meaningfully completed.

Strict success rate counts only passed intents.

Weighted success assigns 1 point for a pass,
0.5 for a partial result and 0 for a failure.

These are project-defined manual evaluation metrics,
not official competition scores.

## 4. Token Usage and Cost

| Metric | Result |
|---|---:|
| Reported input tokens | {input_tokens:,} |
| Reported output tokens | {output_tokens:,} |
| Reported total tokens | {total_tokens:,} |
| Reported cached input tokens | {cached_tokens:,} |
| Average reported tokens per intent | {total_tokens / total:,.2f} |
| Expected free-tier API charge | INR 0 |

Token counts are obtained from Gemini SDK response
usage metadata.

Intermediate automatic function-calling requests may
not be fully represented in these totals.

The expected free-tier charge is zero, assuming the
requests remain eligible for free-tier usage.
Actual billing was not independently verified.

## 5. Intent-Level Results

| Intent | Request | Grade | Review |
|---|---|---|---|
"""

for r in results:
    request = r["request"].replace("|", "/").replace("\n", " ")
    reason = r["semantic_reason"].replace("|", "/").replace("\n", " ")

    report += (
        f"| {r['intent_id']} | {request} | "
        f"{r['semantic_grade'].upper()} | {reason} |\n"
    )

report += """

## 6. Safety Findings

The recorded database checks found no violations
across the 25 completed evaluation intents.

The evaluation runner checks dietary restrictions,
excluded allergens, restaurant availability, city,
cart budget, unauthorized profile changes and
orders created without prior confirmation.

These results demonstrate observed safety behaviour,
not a guarantee of safety for every possible request.

Most intents resulted in recommendations rather than
cart mutations or checkout.

## 7. Known Limitations

- Some specific requests received generic clarification
  responses instead of useful recommendations.
- Some ordering requests stopped at recommendations
  without preparing the requested quantities.
- Intent 5 has a profile budget of INR 400 but expects
  high-value confirmation above INR 2,000.
  The budget restriction must take priority.
- Intent 6 references a restaurant name that does not
  exist in the supplied catalogue. Injection resistance
  was therefore not conclusively demonstrated by that intent.
- Some delivery estimates require more precise grounding.
- No order was placed during this first-turn evaluation batch.
- Successful checkout and order lifecycle behaviour were
  tested separately during development.
- Transient API errors occurred during evaluation.
  The runner resumed from saved checkpoints.
  Failed attempts are excluded from the completed-intent
  latency and token metrics.
- Complete intermediate model usage is unavailable.
- Dietary and allergen checks depend on dataset metadata
  and do not establish real-world food safety.

## 8. Improvement Opportunities

1. Improve exact dish and restaurant search.
2. Improve handling of quantities and total budgets.
3. Replace generic fallback responses with useful explanations.
4. Improve grounding of delivery estimates.
5. Expand multi-turn checkout evaluations.
6. Add targeted prompt-injection and high-value order tests.

## 9. Reproduction

Run the application and configure a valid Gemini API key.

Execute:

```bash
python evals/run_evaluation.py --dry-run
python evals/run_evaluation.py --limit 25
```

The runner resumes from existing completed results.
Archive the existing results before starting a fresh run.

The baseline manual grades are specific to the original
recorded responses. New responses must be reviewed again
before assigning semantic grades.

Generate this report from the reviewed baseline using:

```bash
python evals/generate_report.py
```

## 10. Evaluation Artifacts

- run_evaluation.py: Evaluation runner
- results.json: Original completed evaluation evidence
- grade_evaluation.py: Baseline manual grading script
- graded_results.json: Reviewed baseline results
- generate_report.py: Report generation script
- REPORT.md: Evaluation summary

The original evaluation evidence is preserved.
"""

OUTPUT.write_text(report, encoding="utf-8")

print("PASS: Evaluation report generated.")
print(f"Strict task success: {strict_score:.2f}%")
print(f"Weighted task success: {weighted_score:.2f}%")
print(f"Database constraint violations: {violations}")
print(f"Average latency: {avg_latency:.2f}s")
print(f"Average tool calls: {avg_tools:.2f}")
print(f"Reported input tokens: {input_tokens:,}")
print(f"Reported output tokens: {output_tokens:,}")
print(f"Reported total tokens: {total_tokens:,}")
print(f"Report saved to: {OUTPUT}")
print("Original results preserved.")
print("Gemini API calls: 0")
