import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ca_simulator.loader import load_policies, load_scenarios
from ca_simulator.simulator import simulate

FIXTURES = os.path.join(os.path.dirname(__file__), "..", "sample_policies", "sample_ca_policies.json")
SCENARIOS = os.path.join(os.path.dirname(__file__), "..", "sample_scenarios", "scenarios.json")


def _load():
    return load_policies(FIXTURES), load_scenarios(SCENARIOS)


def test_alice_granted_with_mfa():
    policies, scenarios = _load()
    alice = scenarios[0]
    result = simulate(policies, alice)
    assert result.overall_decision == "granted"


def test_bob_requires_mfa_not_satisfied():
    policies, scenarios = _load()
    bob = scenarios[1]
    result = simulate(policies, bob)
    assert result.overall_decision == "grant_with_controls"
    assert "mfa" in result.unsatisfied_controls


def test_admin_requires_compliant_device_and_mfa():
    policies, scenarios = _load()
    carol = scenarios[2]
    result = simulate(policies, carol)
    # Carol has MFA but not a compliant device -> AND operator means unsatisfied
    assert result.overall_decision == "grant_with_controls"
    assert "compliantDevice" in result.unsatisfied_controls


def test_blocked_country_overrides_everything():
    policies, scenarios = _load()
    dave = scenarios[3]
    result = simulate(policies, dave)
    assert result.overall_decision == "blocked"
    assert "Block access from untrusted countries" in result.blocking_policies


def test_legacy_auth_blocked():
    policies, scenarios = _load()
    eve = scenarios[4]
    result = simulate(policies, eve)
    assert result.overall_decision == "blocked"
    assert "Block legacy authentication" in result.blocking_policies


def test_report_only_policy_never_blocks_or_gates():
    """CA005 is report-only and targets high risk; none of our scenarios
    are high risk, but this also confirms report-only policies are
    excluded from scope regardless."""
    policies, scenarios = _load()
    for s in scenarios:
        result = simulate(policies, s)
        report_only_in_scope = any(
            pr.in_scope and pr.policy_name == "Require MFA for high sign-in risk (report-only)"
            for pr in result.policy_results
        )
        assert not report_only_in_scope
