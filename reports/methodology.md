# Methodology and data notes
## Cleaning
Timestamps (legacy_pos UTC + 5h30) and city names are normalised before deduplication on order_id. The build stops if duplicates disagree on any business field, so the retained row does not depend on order. Test and cancelled rows are excluded. Refund IDs end in -R and are attached to the original order, so they take its date and city.
## Store-nights
16 night-enabled stores x 56 nights (28 Sep to 22 Nov) = 896 combinations, built as a full cross join. Zero-order combinations: 0. Full grid: outputs/store_night_grid.csv.
## Margin and refunds
cost_sheet.json defines net revenue as 22% of (GMV - discount) plus delivery fee, with no refund term. Margin therefore excludes refunds; this is an interpretation of that definition. Refund rates are reported separately and the CFO memo shows the sensitivity.
## Experiment
Balance: sample ratio p = 0.34; pre-launch orders per user are compared in the table. Welch t-tests for means, two-proportion z-test for conversion, 95% intervals. AOV covers buyers only, so it is conditional on ordering. Variable margin excludes the shared fixed store cost. No multiple-testing correction.
