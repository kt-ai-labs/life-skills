# Task Plan

- **Task:** synthetic-demand-forecasting
- **Title:** Compare daily demand forecasting methods
- **Status:** Illustrative draft - not approved
- **Created:** 2026-01-01 09:00:00Z
- **Last Updated:** 2026-01-01 09:00:00Z
- **Tool ID High-Water Mark:** 2
- **Task Brief:** [Task Brief](task-brief.md)

## Reviewer Profiles

Proposed — pending human confirmation. Illustrative current harness: Codex; verify actual model/effort support before use.

- **Batch:** Discovery and Execution Batch planning/execution.
  - Codex: Sol High
- **Final Substantive:** Task Definition and final substantive correctness.
  - Codex: Sol High
- **Final Completeness:** Final obligation and evidence completeness.
  - Codex: Sol High

## Checkpointing

Git

## Overall strategy

Use a deterministic synthetic dataset and a chronological split. Fix the data-generation scenario and freeze the evaluation protocol before fitting candidates or inspecting holdout outcomes. Evaluate all methods on the same one-day-ahead forecast dates; do not tune using holdout outcomes. Preserve implementation, evidence and limitations. Model comparison is the goal, not a predetermined winner.

## Tools & Skills

### TS001 | Python

Proposed common environment for reproducible data generation, forecasting and evaluation (O01–O03); confirm feasibility during Definition.

## Objectives

### G01 | Prepare Comparable Forecasts

#### O01 | Establish a valid evaluation dataset and protocol

##### Dependencies

- None.

##### Strategy

Generate 365 daily nonnegative counts from a documented seeded process with weekday effects, random noise and a demand change. Propose the final 90 days as a holdout excluded from fitting, tuning and feature selection, with training-only chronological validation. Define nonempty evaluation periods (for example, pre-change and post-change portions of the holdout if the planned change lies within it) before examining holdout outcomes.

##### Key Assumptions / Decisions

- Dataset length, seed, change timing, split and period boundaries are illustrative proposals. Specify and justify them during Discovery before requesting approval.
- The task measures synthetic performance, not real library behavior.

##### Expected Evidence

- Versioned generator and configuration; generated dataset with dates and generation provenance.
- Frozen split, forecast horizon, period definitions and validation protocol.

##### Verification

- Reproduce the same data from the same configuration; verify dates, counts and documented change.
- Verify nonoverlapping chronological ranges, validation restricted to training and that holdout outcomes cannot affect fitted parameters, learned preprocessing, feature selection or model selection.

##### References

- [R2 — evaluation constraints](request.md#r2--evaluation-constraints): supports the chronology and leakage-prevention strategy.
- [R4 — deliverables](request.md#r4--deliverables): requires reproducibility.
- Hyndman and Athanasopoulos, [Forecasting: Principles and Practice, 3rd ed., §5.10, Time series cross-validation](https://otexts.com/fpp3/toolbox.html): proposed method source for training-only chronological validation.

#### O02 | Produce comparable forecasts for all candidate methods

##### Dependencies

- O01: validated dataset and frozen protocol.

##### Strategy

Compare same-weekday historical value, trailing historical average and regularized regression with weekday and lagged features. Select window lengths and regularization using chronological training-only validation, fitting any learned preprocessing and feature selection inside each training fold. For each one-day-ahead prediction, use only observations available before the forecast date. Freeze model choices, fitted parameters and learned transformations before the holdout; do not refit or update them within it. Apply fixed baseline rules to the observations available before each date.

##### Tools & Skills

###### TS002 | scikit-learn

Proposed implementation of regularized regression; preserve the fitted configuration and version for reproducibility. Confirm suitability during Definition.

##### Key Assumptions / Decisions

- The request permits earlier observed holdout days only as forecast-time inputs for later predictions. The proposed fixed baseline and regression feature rules use that policy without refitting, tuning or feature selection. Confirm the exact feature and cutoff policy in Definition.
- Define missing-prediction handling before evaluating results. No post-hoc removal.

##### Expected Evidence

- Versioned code, candidate configurations, validation results and fitted preprocessing/model provenance.
- Predictions keyed by model and forecast date, actual counts, input cutoff and failures or missing predictions.

##### Verification

- Verify all three candidates against the same expected date set and horizon, with no future inputs; inspect actual training and preprocessing boundaries and confirm frozen fitted state during holdout forecasting.
- Check forecast calculations independently on selected cases; reconcile missing predictions without silently restricting comparison.

##### References

- [R3 — candidate methods](request.md#r3--candidate-methods): establishes candidate families.
- [R2 — evaluation constraints](request.md#r2--evaluation-constraints): establishes comparable dates and forecast-time availability.
- [Forecasting: Principles and Practice, 3rd ed., §5.2, Seasonal naïve method](https://otexts.com/fpp3/toolbox.html): proposed source for the seasonal baseline; [scikit-learn, linear models, Ridge regression](https://scikit-learn.org/stable/modules/linear_model.html#ridge-regression-and-classification): proposed source for the regularized regression option.

### G02 | Assess the Evidence

#### O03 | Assess performance and limitations

##### Dependencies

- O01: evaluation protocol and period definitions.
- O02: comparable forecast records and failure evidence.

##### Strategy

Calculate mean absolute error on the predeclared comparable evaluation population and each declared period. Report coverage and failures separately; if missing predictions prevent a fair primary comparison, report the limitation rather than presenting a misleading ranking. Compare against both baselines and discuss whether gains are meaningful for this synthetic scenario.

##### Key Assumptions / Decisions

- Any additional diagnostic metric is secondary and disclosed; no retrospective replacement of the primary metric.
- No conclusion about real-world generalization is justified by synthetic results alone.

##### Expected Evidence

- Reproducible metric tables and calculation code with period coverage and model provenance.
- Comparative report with findings, negative/inconclusive outcomes and limitations.

##### Verification

- Recompute selected and aggregate errors from the actual predictions and actual values; verify denominator, dates, period coverage and agreement with the report.
- Check all three candidates and every Brief obligation; distinguish observed results from interpretation.

##### References

- [R3 — candidate methods](request.md#r3--candidate-methods): establishes the primary metric and period reporting.
- [R4 — deliverables](request.md#r4--deliverables): establishes the comparative report and evidence requirements.
- [Forecasting: Principles and Practice, 3rd ed., §5.8, Evaluating point forecast accuracy](https://otexts.com/fpp3/toolbox.html): proposed source for mean absolute error and forecast accuracy evaluation.

## References

### Authoritative

For this fictional scenario: [Illustrative request, R1–R4](request.md), governing the matching [Brief](task-brief.md).

### Context

Method sources are identified in Objective References. Applicable illustrative risk: [RT001](risk-tripwires.md#rt001--result-comparability), subject to Definition review and existing Plan approval. No actual governing approval exists. All header times are fictional illustration.
