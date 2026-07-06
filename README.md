# Entra Conditional Access Simulator

A "what-if" engine for Microsoft Entra ID Conditional Access (CA) policies.
Feed it a set of CA policies and a hypothetical sign-in scenario (user,
app, device state, location, risk level), and it tells you what Entra ID
would decide — granted, blocked, or granted-with-unsatisfied-controls —
and exactly which policies drove that outcome.

Built for architects and engineers who need to reason about CA policy
interactions (multiple overlapping policies, AND/OR grant operators,
report-only vs. enforced state) **before** touching a production tenant.

## Why this exists

Entra's own [What If tool](https://learn.microsoft.com/en-us/entra/identity/conditional-access/what-if-tool)
is great, but it only works against policies already live in your tenant.
This simulator lets you:

- Model proposed policies **before** you create them in Entra
- Unit test policy logic in CI (e.g., "no policy change should ever
  leave admins without both MFA and a compliant device requirement")
- Explain CA behavior to stakeholders without a live tenant
- Document known-good policy sets as version-controlled JSON

## Installation

```bash
git clone https://github.com/dilawarhassanshaikh/entra-conditional-access-simulator.git
cd entra-conditional-access-simulator
pip install -r requirements.txt
```

Requires Python 3.9+. No external dependencies for the core simulator;
`pytest` is only needed to run the test suite.

## Quick start

```bash
python -m ca_simulator.cli \
  --policies sample_policies/sample_ca_policies.json \
  --scenarios sample_scenarios/scenarios.json
```

Example output for one scenario:

```
=== Scenario: carol.admin@contoso.com | AzurePortal | Windows | Trusted-Network ===
Decision: GRANT_WITH_CONTROLS
Required controls: compliantDevice, mfa
NOT satisfied: compliantDevice
Policy evaluation:
  - [IN SCOPE] Require MFA for all users: all conditions matched
  - [IN SCOPE] Require compliant device for admins: all conditions matched
  - [skipped] Block access from untrusted countries: location not in scope
```

Add `--json-out results.json` to get machine-readable output for
pipelines or further analysis.

## Writing your own policies

Policies are defined in JSON, structurally similar to the
[Microsoft Graph `conditionalAccessPolicy`](https://learn.microsoft.com/en-us/graph/api/resources/conditionalaccesspolicy)
resource. See `sample_policies/sample_ca_policies.json` for the full
schema in practice. Supported grant controls: `mfa`, `compliantDevice`,
`domainJoinedDevice`, `approvedApplication`, `appProtectionPolicy`,
`passwordChange`.

Scenarios (`sample_scenarios/scenarios.json`) represent a hypothetical
sign-in: user, group memberships, target app, platform, location,
client app type, device state, MFA state, and risk levels.

## Evaluation model

1. Policies not in `enabled` state (e.g. report-only) are skipped —
   matching real CA behavior, where report-only policies never block
   or gate access.
2. A policy is "in scope" only if **every** assignment condition
   matches (users/groups, apps, platforms, locations, client app
   types, risk levels).
3. If any in-scope policy is a Block policy, the sign-in is blocked —
   full stop, regardless of other policies.
4. Otherwise, grant controls from all in-scope policies are combined.
   Each policy's own AND/OR operator is respected internally; across
   policies, all required controls must be satisfied.

This is a simplified model for planning and testing purposes, not a
certified byte-for-byte replica of Microsoft's production CA engine.
Always validate real policy behavior in a test tenant (or with the
Entra What If tool) before relying on it for production decisions.

## Running tests

```bash
pip install pytest
pytest tests/ -v
```

## Roadmap

- [ ] Import real policies directly from Microsoft Graph (`GET /identity/conditionalAccess/policies`)
- [ ] Session controls (sign-in frequency, persistent browser session)
- [ ] Named location resolution from Graph (IP ranges / countries)
- [ ] Web UI for non-CLI users
- [ ] Policy conflict/gap analyzer (e.g., detect users with no MFA-requiring policy in scope)

## License

MIT — see [LICENSE](LICENSE).

## Author

Dilawar Hassan Shaikh — Microsoft Cloud Security Architect (SC-100, AZ-500)
[GitHub](https://github.com/dilawarhassanshaikh) · [LinkedIn](https://linkedin.com/in/dilawarshaikh)
