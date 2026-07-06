"""
Evaluation engine for the Entra Conditional Access Simulator.

This mimics (at a conceptual level, not byte-for-byte) how Entra ID
evaluates Conditional Access policies during sign-in:

1. Filter to policies in "enabled" state (report-only policies are
   evaluated separately and never block).
2. For each enabled policy, check whether ALL assignment conditions
   match the scenario (users, apps, platforms, locations, risk).
3. Any policy whose conditions match is "in scope" for the sign-in.
4. Grant controls from all in-scope policies are combined:
   - If ANY in-scope policy is Block -> overall result is Block.
   - Otherwise, all required grant controls from all in-scope
     policies must be satisfied (AND across policies), honoring
     each policy's own internal AND/OR operator.

This is a simplified teaching/testing model, not a certified
replica of Microsoft's production CA engine. Always validate real
policy behavior in a test tenant before relying on this tool for
production decisions.
"""

from dataclasses import dataclass, field
from typing import List

from .models import CAPolicy, GrantControl, GrantOperator, Scenario


@dataclass
class PolicyEvaluationResult:
    policy_id: str
    policy_name: str
    in_scope: bool
    reason: str = ""


@dataclass
class SimulationResult:
    scenario: Scenario
    overall_decision: str  # "granted", "blocked", "grant_with_controls"
    required_controls: List[str] = field(default_factory=list)
    unsatisfied_controls: List[str] = field(default_factory=list)
    policy_results: List[PolicyEvaluationResult] = field(default_factory=list)
    blocking_policies: List[str] = field(default_factory=list)


def _matches(value: str, include: List[str], exclude: List[str]) -> bool:
    if value in exclude:
        return False
    if "All" in include or value in include:
        return True
    return False


def _matches_any(values: List[str], include: List[str], exclude: List[str]) -> bool:
    if any(v in exclude for v in values):
        return False
    if "All" in include:
        return True
    return any(v in include for v in values)


def evaluate_policy(policy: CAPolicy, scenario: Scenario) -> PolicyEvaluationResult:
    c = policy.conditions

    if policy.state != "enabled":
        return PolicyEvaluationResult(
            policy.id, policy.display_name, False, f"policy state is '{policy.state}'"
        )

    user_match = _matches(scenario.user, c.include_users, c.exclude_users) or _matches_any(
        scenario.user_groups, c.include_groups, c.exclude_groups
    )
    if not user_match:
        return PolicyEvaluationResult(policy.id, policy.display_name, False, "user/group not in scope")

    if not _matches(scenario.application, c.include_applications, c.exclude_applications):
        return PolicyEvaluationResult(policy.id, policy.display_name, False, "application not in scope")

    if not _matches(scenario.platform, c.include_platforms, c.exclude_platforms):
        return PolicyEvaluationResult(policy.id, policy.display_name, False, "platform not in scope")

    if not _matches(scenario.location, c.include_locations, c.exclude_locations):
        return PolicyEvaluationResult(policy.id, policy.display_name, False, "location not in scope")

    if "all" not in c.client_app_types and scenario.client_app_type not in c.client_app_types:
        return PolicyEvaluationResult(policy.id, policy.display_name, False, "client app type not in scope")

    if c.sign_in_risk_levels and scenario.sign_in_risk not in c.sign_in_risk_levels:
        return PolicyEvaluationResult(policy.id, policy.display_name, False, "sign-in risk not in scope")

    if c.user_risk_levels and scenario.user_risk not in c.user_risk_levels:
        return PolicyEvaluationResult(policy.id, policy.display_name, False, "user risk not in scope")

    return PolicyEvaluationResult(policy.id, policy.display_name, True, "all conditions matched")


def _control_satisfied(control: GrantControl, scenario: Scenario) -> bool:
    return {
        GrantControl.MFA: scenario.mfa_satisfied,
        GrantControl.COMPLIANT_DEVICE: scenario.device_compliant,
        GrantControl.DOMAIN_JOINED_DEVICE: scenario.device_domain_joined,
        # Approved app / app protection / password change are treated as
        # satisfied-by-default placeholders; extend as needed for your use case.
        GrantControl.APPROVED_APP: True,
        GrantControl.APP_PROTECTION: True,
        GrantControl.PASSWORD_CHANGE: True,
    }.get(control, False)


def simulate(policies: List[CAPolicy], scenario: Scenario) -> SimulationResult:
    policy_results = [evaluate_policy(p, scenario) for p in policies]
    in_scope_policies = [
        p for p, r in zip(policies, policy_results) if r.in_scope
    ]

    blocking = [p.display_name for p in in_scope_policies if p.block]
    if blocking:
        return SimulationResult(
            scenario=scenario,
            overall_decision="blocked",
            policy_results=policy_results,
            blocking_policies=blocking,
        )

    required: set = set()
    unsatisfied: set = set()

    for p in in_scope_policies:
        if not p.grant_controls or not p.grant_controls.controls:
            continue
        controls = p.grant_controls.controls
        satisfied_flags = [_control_satisfied(c, scenario) for c in controls]

        for c in controls:
            required.add(c.value)

        if p.grant_controls.operator == GrantOperator.AND:
            policy_satisfied = all(satisfied_flags)
        else:  # OR
            policy_satisfied = any(satisfied_flags)

        if not policy_satisfied:
            # Record whichever controls were not individually satisfied
            for c, ok in zip(controls, satisfied_flags):
                if not ok:
                    unsatisfied.add(c.value)

    decision = "granted" if not unsatisfied else "grant_with_controls"

    return SimulationResult(
        scenario=scenario,
        overall_decision=decision,
        required_controls=sorted(required),
        unsatisfied_controls=sorted(unsatisfied),
        policy_results=policy_results,
    )
