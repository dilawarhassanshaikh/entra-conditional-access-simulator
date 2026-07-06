"""
Command-line interface for the Entra Conditional Access Simulator.

Usage:
    python -m ca_simulator.cli --policies sample_policies/sample_ca_policies.json \\
        --scenarios sample_scenarios/scenarios.json

    python -m ca_simulator.cli --policies my_policies.json --export-graph my_policies_export.json
"""

import argparse
import json
import sys

from .loader import load_policies, load_scenarios
from .simulator import simulate


def print_result(result) -> None:
    s = result.scenario
    print(f"\n=== Scenario: {s.user} | {s.application} | {s.platform} | {s.location} ===")
    print(f"Decision: {result.overall_decision.upper()}")

    if result.blocking_policies:
        print(f"Blocked by: {', '.join(result.blocking_policies)}")

    if result.required_controls:
        print(f"Required controls: {', '.join(result.required_controls)}")

    if result.unsatisfied_controls:
        print(f"NOT satisfied: {', '.join(result.unsatisfied_controls)}")

    print("Policy evaluation:")
    for pr in result.policy_results:
        flag = "IN SCOPE" if pr.in_scope else "skipped"
        print(f"  - [{flag}] {pr.policy_name}: {pr.reason}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Simulate Entra Conditional Access policy evaluation.")
    parser.add_argument("--policies", required=True, help="Path to CA policies JSON file")
    parser.add_argument("--scenarios", required=True, help="Path to scenarios JSON file")
    parser.add_argument("--json-out", help="Optional path to write full results as JSON")
    args = parser.parse_args(argv)

    policies = load_policies(args.policies)
    scenarios = load_scenarios(args.scenarios)

    results = [simulate(policies, s) for s in scenarios]

    for r in results:
        print_result(r)

    if args.json_out:
        serializable = []
        for r in results:
            serializable.append(
                {
                    "user": r.scenario.user,
                    "application": r.scenario.application,
                    "decision": r.overall_decision,
                    "required_controls": r.required_controls,
                    "unsatisfied_controls": r.unsatisfied_controls,
                    "blocking_policies": r.blocking_policies,
                    "policy_results": [
                        {"policy": pr.policy_name, "in_scope": pr.in_scope, "reason": pr.reason}
                        for pr in r.policy_results
                    ],
                }
            )
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(serializable, f, indent=2)
        print(f"\nFull results written to {args.json_out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
