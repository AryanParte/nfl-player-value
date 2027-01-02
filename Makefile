.PHONY: test check web-check python-quality coverage coverage-report

PYTHON ?= python3
# Incremental format adoption; expand this list when substantially editing modules.
PYTHON_FORMAT_FILES = src/nfl_value/baseline_cli.py tests/test_release_reliability.py \
 src/nfl_value/weekly_rosters.py src/nfl_value/roster_inputs.py src/nfl_value/roster_cli.py \
 tests/test_roster_inputs.py src/nfl_value/contrast_math.py src/nfl_value/contrast_cohorts.py \
 src/nfl_value/contrasts.py src/nfl_value/contrast_cli.py tests/test_contrasts.py tests/test_contrast_cli.py \
 src/nfl_value/calibration.py src/nfl_value/calibration_math.py src/nfl_value/calibration_cli.py \
 tests/test_calibration.py tests/test_calibration_cli.py \
 src/nfl_value/transitions.py src/nfl_value/transition_cli.py \
 tests/test_transitions.py tests/test_transition_cli.py \
 src/nfl_value/admission.py src/nfl_value/admission_cli.py tests/test_admission.py \
 src/nfl_value/review_bundle.py src/nfl_value/review_cli.py tests/test_review_bundle.py \
 src/nfl_value/recovery_io.py src/nfl_value/recovery.py src/nfl_value/recovery_cli.py tests/test_recovery.py \
 src/nfl_value/readiness.py src/nfl_value/refresh_candidate.py src/nfl_value/readiness_cli.py tests/test_readiness.py \
 src/nfl_value/launch_bundle.py src/nfl_value/launch_cli.py tests/test_launch_bundle.py \
 src/nfl_value/production.py src/nfl_value/production_cli.py tests/test_production.py \
 src/nfl_value/qb_math.py src/nfl_value/qb_recovery.py src/nfl_value/qb_simulation.py \
 src/nfl_value/qb_recovery_cli.py src/nfl_value/qb_variance_control.py src/nfl_value/research_roster.py \
 tests/test_qb_math.py tests/test_qb_recovery.py tests/test_research_roster.py \
 src/nfl_value/variance_mixture.py src/nfl_value/multiseason_math.py src/nfl_value/multiseason.py \
 src/nfl_value/multiseason_simulation.py src/nfl_value/multiseason_cli.py src/nfl_value/multiseason_control.py src/nfl_value/defense_variance.py \
 tests/test_variance_mixture.py tests/test_multiseason.py \
 src/nfl_value/continuous_math.py src/nfl_value/continuous_recovery.py src/nfl_value/continuous_cli.py \
 tests/test_continuous_math.py tests/test_continuous_recovery.py \
 src/nfl_value/variance_reference.py src/nfl_value/reference_pilot.py src/nfl_value/reference_cli.py \
 tests/test_variance_reference.py tests/test_reference_pilot.py \
 src/nfl_value/dimension_cubature.py tests/test_dimension_cubature.py \
 src/nfl_value/sparse_cubature.py tests/test_sparse_cubature.py \
 src/nfl_value/tensor_cubature.py src/nfl_value/tensor_controls.py tests/test_tensor_cubature.py \
 src/nfl_value/replicated_reference.py src/nfl_value/randomized_controls.py \
 src/nfl_value/randomized_cli.py src/nfl_value/randomized_pilot.py \
 src/nfl_value/adaptive_proposal.py tests/test_replicated_reference.py \
 src/nfl_value/density_holdout.py src/nfl_value/density_cli.py tests/test_density_holdout.py \
 scripts/trace_density_failure.py \
 src/nfl_value/conditional_solver.py src/nfl_value/conditional_reference.py \
 src/nfl_value/conditional_study.py src/nfl_value/conditional_cli.py src/nfl_value/conditional_archive.py \
 tests/test_conditional_solver.py \
 src/nfl_value/repaired_functional.py src/nfl_value/repaired_cli.py \
 src/nfl_value/two_level_reference.py tests/test_two_level_reference.py \
 scripts/diagnose_two_level_coverage.py tests/test_two_level_diagnosis.py \
 scripts/recover_repaired_controls.py tests/test_repaired_storage.py \
 src/nfl_value/control_variates.py src/nfl_value/coarse_control_study.py \
 src/nfl_value/coarse_control_cli.py tests/test_control_variates.py \
 scripts/analyze_coarse_controls.py tests/test_coarse_diagnostics.py \
 src/nfl_value/integration_controls.py tests/test_integration_controls.py \
 src/nfl_value/study_blocks.py tests/test_study_blocks.py \
 src/nfl_value/joint_controls.py src/nfl_value/tail_controls.py tests/test_joint_controls.py \
 src/nfl_value/functional_proposal.py tests/test_functional_proposal.py \
 scripts/functional_population_diagnostic.py tests/test_functional_population.py \
 src/nfl_value/mode_proposal.py src/nfl_value/mode_preflight.py src/nfl_value/mode_preflight_cli.py \
 tests/test_mode_preflight.py scripts/analyze_mode_preflight.py \
 scripts/mode_tail_geometry.py tests/test_mode_tail_geometry.py \
 src/nfl_value/tail_mixture.py tests/test_tail_mixture.py \
 src/nfl_value/protective_mixture.py tests/test_protective_mixture.py \
 src/nfl_value/component_allocation.py tests/test_component_allocation.py \
 src/nfl_value/endpoint_controls.py tests/test_endpoint_controls.py \
 src/nfl_value/cdf_increment.py tests/test_cdf_increment.py \
 src/nfl_value/coarse_work.py tests/test_coarse_work.py \
 src/nfl_value/stable_svd.py tests/test_stable_svd.py \
 scripts/replay_svd_failure.py scripts/diagnose_control_svd.py \
 src/nfl_value/confirmation_study.py tests/test_confirmation_study.py \
 scripts/analyze_confirmation.py \
 src/nfl_value/powered_reference.py src/nfl_value/powered_reference_cli.py \
 tests/test_powered_reference.py scripts/analyze_powered_reference.py \
 scripts/archived_reference.py scripts/run_archived_reference.py \
 scripts/analyze_archived_reference.py tests/test_archived_reference.py tests/test_archived_log_scale.py \
 scripts/diagnose_archived_variance.py tests/test_archived_variance.py \
 scripts/family_controls.py scripts/family_targets.py scripts/family_study.py \
 tests/test_family_controls.py tests/test_family_study.py \
 scripts/analyze_family_controls.py tests/test_family_diagnostics.py \
 scripts/recover_family_manifest.py tests/test_family_evidence.py \
 scripts/control_capacity.py scripts/capacity_study.py scripts/analyze_control_capacity.py tests/test_control_capacity.py \
 scripts/cubic_controls.py scripts/cubic_study.py scripts/analyze_cubic_controls.py tests/test_cubic_controls.py \
 scripts/full_family_allocation.py scripts/allocation_study.py scripts/analyze_family_allocation.py tests/test_full_family_allocation.py \
 scripts/conditional_axis.py scripts/conditional_axis_study.py tests/test_conditional_axis.py scripts/analyze_conditional_axis.py \
 scripts/inner_residual.py scripts/inner_residual_study.py tests/test_inner_residual.py scripts/analyze_inner_residual.py \
 scripts/amortized_controls.py scripts/amortized_study.py tests/test_amortized_controls.py scripts/analyze_amortized_controls.py \
 scripts/kernel_controls.py scripts/kernel_study.py scripts/analyze_kernel_controls.py tests/test_kernel_controls.py \
 scripts/triangular_transport.py scripts/transport_study.py scripts/analyze_transport.py tests/test_triangular_transport.py \
 scripts/protected_transport.py scripts/protected_transport_study.py tests/test_protected_transport.py \
 scripts/diagnose_protected_transport.py tests/test_protected_transport_diagnostics.py \
 scripts/training_selection.py scripts/training_selection_study.py tests/test_training_selection.py tests/test_training_selection_study.py \
 scripts/analyze_training_selection.py tests/test_training_selection_analysis.py \
 scripts/paired_training_loss.py tests/test_paired_training_loss.py \
 scripts/fitted_paired_loss.py scripts/check_fitted_pair.py tests/test_fitted_paired_loss.py \
 scripts/paired_selection_study.py tests/test_paired_selection_study.py \
 scripts/analyze_paired_selection.py tests/test_paired_selection_analysis.py \
 scripts/review_paired_proxy.py tests/test_paired_proxy_review.py \
 scripts/within_stratum.py tests/test_within_stratum.py \
 scripts/within_stratum_study.py tests/test_within_stratum_study.py \
 scripts/analyze_within_stratum.py tests/test_within_stratum_analysis.py \
 scripts/within_stratum_span.py tests/test_within_stratum_span.py \
 scripts/posterior_gradient.py scripts/check_posterior_gradient.py tests/test_posterior_gradient.py \
 scripts/check_archived_gradient.py tests/test_archived_gradient.py \
 scripts/gradient_family.py tests/test_gradient_family.py \
 scripts/gradient_comparison.py scripts/gradient_study.py tests/test_gradient_study.py \
 scripts/analyze_gradient_study.py tests/test_gradient_analysis.py \
 scripts/training_risk.py tests/test_training_risk.py \
 scripts/independent_training.py scripts/independent_study.py tests/test_independent_training.py \
 scripts/analyze_independent_training.py tests/test_independent_analysis.py \
 scripts/independent_coverage.py tests/test_independent_coverage.py \
 scripts/independent_power.py tests/test_independent_power.py \
 scripts/gradient_candidate.py scripts/gradient_parity.py tests/test_gradient_candidate.py \
 scripts/gradient_confirmation.py scripts/gradient_verdict.py tests/test_gradient_confirmation.py \
 scripts/gradient_error_controls.py scripts/gradient_error.py tests/test_gradient_error.py \
 scripts/qb_workload.py scripts/qb_game_counts.py scripts/qb_bounds_study.py tests/test_qb_workload.py \
 scripts/qb_appearances.py scripts/qb_appearance_bounds.py scripts/qb_appearance_study.py tests/test_qb_appearances.py \
 scripts/actor_disagreement.py tests/test_actor_disagreement.py \
 scripts/lineup_roster_check.py tests/test_lineup_roster_check.py \
 scripts/qb_components.py scripts/qb_support.py scripts/qb_support_study.py tests/test_qb_support.py \
 scripts/qb_allocation.py scripts/qb_allocation_study.py tests/test_qb_allocation.py \
 scripts/qb_component_stress.py tests/test_qb_component_stress.py \
 scripts/continuous_allocation.py scripts/continuous_allocation_check.py tests/test_continuous_allocation.py \
 scripts/synthetic_allocation.py tests/test_synthetic_allocation.py \
 scripts/chart_timing.py scripts/chart_sensitivity.py scripts/chart_timing_study.py tests/test_chart_timing.py \
 scripts/chart_hourly.py tests/test_chart_hourly.py \
 scripts/pregame_releases.py scripts/pregame_pairs.py scripts/pregame_evidence.py \
 scripts/pregame_study.py tests/test_pregame_evidence.py \
 scripts/pregame_diagnostic.py tests/test_pregame_diagnostic.py \
 scripts/dropback_support.py scripts/pregame_followup.py \
 scripts/pregame_identity.py tests/test_pregame_followup.py \
 scripts/qb_weight_support.py tests/test_qb_weight_support.py \
 scripts/qb_group_shifts.py scripts/pregame_revisions.py scripts/ten_game_support.py \
 tests/test_ten_game_support.py \
 scripts/qb_season_graph.py scripts/qb_season_evidence.py scripts/qb_season_links.py \
 tests/test_qb_season_links.py \
 scripts/qb_link_strength.py tests/test_qb_link_strength.py \
 scripts/qb_mover_cohort.py scripts/qb_mover_data.py tests/test_qb_mover_cohort.py \
 scripts/qb_mover_study.py scripts/qb_mover_influence.py tests/test_qb_mover_study.py \
 scripts/qb_line_rank.py tests/test_qb_line_rank.py \
 scripts/qb_line.py scripts/qb_line_study.py tests/test_qb_line.py \
 scripts/qb_credit_inputs.py scripts/qb_credit_math.py scripts/qb_credit_study.py scripts/qb_team_signal.py tests/test_qb_credit_study.py \
 scripts/qb_team_history.py tests/test_qb_team_history.py

python-quality:
	$(PYTHON) -m ruff check src scripts tests
	$(PYTHON) -m ruff format --check $(PYTHON_FORMAT_FILES)

coverage:
	PYTHONPATH=src $(PYTHON) -m coverage run -m unittest discover -s tests -v
	$(MAKE) coverage-report

coverage-report:
	$(PYTHON) -m coverage report
	$(PYTHON) -m coverage html
	$(PYTHON) -m coverage xml
	$(PYTHON) -m coverage json

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v

web-check:
	npm --prefix web run check

check: python-quality test web-check
	$(PYTHON) -m compileall -q src scripts tests
	git diff --check
	git diff --cached --check
