# Test report — generated evidence, not CI

Generated from a real local run. This repo has no GitHub Actions
workflow (the integration cannot push workflow files); this file
is the honest substitute, regenerated on each release build.

- Date (UTC): 2026-12-28T01:58:30Z
- Python: Python 3.12.3
- Command: `python3 -m unittest discover -s tests -t . -v`

```
test_memory_survives_restart (tests.test_agent.TestAgent.test_memory_survives_restart) ... ok
test_no_receipt (tests.test_agent.TestAgent.test_no_receipt) ... ok
test_rejected_not_remembered (tests.test_agent.TestAgent.test_rejected_not_remembered) ... ok
test_remembers_and_flags_duplicate (tests.test_agent.TestAgent.test_remembers_and_flags_duplicate) ... ok
test_arithmetic_mismatch_flagged (tests.test_checker.TestChecker.test_arithmetic_mismatch_flagged) ... ok
test_duplicate_flagged (tests.test_checker.TestChecker.test_duplicate_flagged) ... ok
test_expected_total_and_currency (tests.test_checker.TestChecker.test_expected_total_and_currency) ... ok
test_fingerprint_stable (tests.test_checker.TestChecker.test_fingerprint_stable) ... ok
test_future_date_flagged (tests.test_checker.TestChecker.test_future_date_flagged) ... ok
test_good_receipt_ok (tests.test_checker.TestChecker.test_good_receipt_ok) ... ok
test_minor (tests.test_checker.TestChecker.test_minor) ... ok
test_missing_field_rejected (tests.test_checker.TestChecker.test_missing_field_rejected) ... ok
test_bad_expected_total_flagged_not_crash (tests.test_checker.TestHardening.test_bad_expected_total_flagged_not_crash) ... ok
test_bad_qty_rejected (tests.test_checker.TestHardening.test_bad_qty_rejected) ... ok
test_bool_money_rejected (tests.test_checker.TestHardening.test_bool_money_rejected) ... ok
test_env_override_gateway_error_never_leaks (tests.test_connector.ConnectorCheck.test_env_override_gateway_error_never_leaks) ... ok
test_gateway_discovery_no_auth_header (tests.test_connector.ConnectorCheck.test_gateway_discovery_no_auth_header) ... ok
test_not_configured_without_gateway (tests.test_connector.ConnectorCheck.test_not_configured_without_gateway) ... ok
test_restricted_connector_is_not_configured (tests.test_connector.ConnectorCheck.test_restricted_connector_is_not_configured) ... ok
test_client_cannot_dictate_verdict (tests.test_credential.CredentialEndpoints.test_client_cannot_dictate_verdict) ... ok
test_issue_then_verify_and_tamper (tests.test_credential.CredentialEndpoints.test_issue_then_verify_and_tamper) ... ok
test_no_signing_secret_is_503_fail_closed (tests.test_credential.CredentialEndpoints.test_no_signing_secret_is_503_fail_closed) ... ok
test_token_guard_applies (tests.test_credential.CredentialEndpoints.test_token_guard_applies) ... ok
test_accepts_checker_result_dict (tests.test_credential.IssueVerify.test_accepts_checker_result_dict) ... ok
test_env_secret_used_when_not_passed (tests.test_credential.IssueVerify.test_env_secret_used_when_not_passed) ... ok
test_key_order_does_not_change_hash (tests.test_credential.IssueVerify.test_key_order_does_not_change_hash) ... ok
test_malformed_never_raises (tests.test_credential.IssueVerify.test_malformed_never_raises) ... ok
test_no_secret_fails_closed (tests.test_credential.IssueVerify.test_no_secret_fails_closed) ... ok
test_round_trip_shape_and_secret_not_leaked (tests.test_credential.IssueVerify.test_round_trip_shape_and_secret_not_leaked) ... ok
test_tamper_any_field_fails (tests.test_credential.IssueVerify.test_tamper_any_field_fails) ... ok
test_wrong_secret_and_wrong_receipt_fail (tests.test_credential.IssueVerify.test_wrong_secret_and_wrong_receipt_fail) ... ok
test_no_secret_fails_closed (tests.test_credential_v2.V2Credentials.test_no_secret_fails_closed) ... ok
test_round_trip_offline_no_secret_needed (tests.test_credential_v2.V2Credentials.test_round_trip_offline_no_secret_needed) ... ok
test_self_signed_forgery_fails_against_pin (tests.test_credential_v2.V2Credentials.test_self_signed_forgery_fails_against_pin) ... ok
test_tamper_fails (tests.test_credential_v2.V2Credentials.test_tamper_fails) ... ok
test_wrong_receipt_and_wrong_pin_fail (tests.test_credential_v2.V2Credentials.test_wrong_receipt_and_wrong_pin_fail) ... ok
test_public_key_and_v2_flow_and_guards (tests.test_credential_v2.V2Server.test_public_key_and_v2_flow_and_guards) ... ok
test_malformed_inputs_never_raise (tests.test_ed25519.Rejection.test_malformed_inputs_never_raise) ... ok
test_s_plus_l_rejected (tests.test_ed25519.Rejection.test_s_plus_l_rejected) ... ok
test_small_order_public_key_rejected (tests.test_ed25519.Rejection.test_small_order_public_key_rejected) ... ok
test_wrong_message_and_tampered_signature (tests.test_ed25519.Rejection.test_wrong_message_and_tampered_signature) ... ok
test_vector_1_empty_message (tests.test_ed25519.Rfc8032Vectors.test_vector_1_empty_message) ... ok
test_vector_2_one_byte_message (tests.test_ed25519.Rfc8032Vectors.test_vector_2_one_byte_message) ... ok
test_convert_injected (tests.test_fx_history.Fx.test_convert_injected) ... ok
test_ngn_unavailable_not_invented (tests.test_fx_history.Fx.test_ngn_unavailable_not_invented) ... ok
test_history_persists_summaries (tests.test_fx_history.History.test_history_persists_summaries) ... ok
test_history_and_connector_require_token_when_set (tests.test_regression_audit.SensitiveGetGuards.test_history_and_connector_require_token_when_set) ... /home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:41: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 36855)>
  self.assertEqual(self._get("/history"),401)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:42: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 41833)>
  self.assertEqual(self._get("/connector-check"),401)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:43: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 37599)>
  self.assertEqual(self._get("/history",{"Authorization":"Bearer "+os.environ["SPRITE_TOKEN"]}),200)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:44: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 37231)>
  self.assertEqual(self._get("/health"),200)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
ok
test_array_body_400 (tests.test_regression_audit.ServerGuards.test_array_body_400) ... /home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:17: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 35487)>
  code,body=self._post("/check",b"[]"); self.assertEqual(code,400); self.assertIn("JSON object required",body)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
ok
test_wrong_token_401 (tests.test_regression_audit.ServerGuards.test_wrong_token_401) ... /home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:21: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 38231)>
  code,_=self._post("/check",b"{}",{"Authorization":"Bearer wrong"}); self.assertEqual(code,401)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:22: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 46291)>
  code,_=self._post("/check",b"{}",{"Authorization":"Bearer audit-test-token"}); self.assertEqual(code,200)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
ok
test_demo_does_not_mutate (tests.test_regression_audit.WorkstreamDGuards.test_demo_does_not_mutate) ... /home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:61: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 37725)>
  code,body=self._get("/demo"); self.assertEqual(code,200)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/home/hatch/workspace/goals/10k-from-faceless-web3-work-by-february-7/hidden_files/fly-hackmas/tests/test_regression_audit.py:63: ResourceWarning: unclosed <socket.socket fd=3, family=2, type=1, proto=0, laddr=('127.0.0.1', 39135)>
  code,body=self._get("/demo"); self.assertEqual(code,200)
ResourceWarning: Enable tracemalloc to get the object allocation traceback
ok
test_public_bind_without_token_refused (tests.test_regression_audit.WorkstreamDGuards.test_public_bind_without_token_refused) ... ok
test_exact_duplicate_not_near (tests.test_split.T.test_exact_duplicate_not_near) ... ok
test_exact_split_odd_pennies (tests.test_split.T.test_exact_split_odd_pennies) ... ok
test_near_duplicates (tests.test_split.T.test_near_duplicates) ... ok
test_rejects_float_total_and_bad_weights (tests.test_split.T.test_rejects_float_total_and_bad_weights) ... ok
test_summary_keeps_currencies_separate (tests.test_split.T.test_summary_keeps_currencies_separate) ... ok
test_weighted (tests.test_split.T.test_weighted) ... ok
test_empty_rejected (tests.test_textparse.TestTextParse.test_empty_rejected) ... ok
test_missing_fields_reported_not_invented (tests.test_textparse.TestTextParse.test_missing_fields_reported_not_invented) ... ok
test_naira_and_slash_date (tests.test_textparse.TestTextParse.test_naira_and_slash_date) ... ok
test_sample_parses_and_checks_ok (tests.test_textparse.TestTextParse.test_sample_parses_and_checks_ok) ... ok

----------------------------------------------------------------------
Ran 61 tests in 5.906s

OK
```
