# AI usage and validation
## Where AI helped
Claude (AI) profiled the data and drafted the pipeline, SQL, dashboard and reports.
## Validation
All 12 answers are computed twice, in pandas and in DuckDB SQL from the raw CSVs; the build fails on any mismatch. Duplicate agreement, refund matching and the 896-row grid are asserted. Both implementations were AI-written, so they can share a wrong assumption.
## AI mistake caught
The first refund check assumed refund rows reuse the order_id, as "linked by order_id" suggests. It matched 0 of 10,128 refund rows. Inspecting the IDs showed a -R suffix; stripping it matched every unique refund.
## Human review
Add the checks you performed yourself before submitting.
