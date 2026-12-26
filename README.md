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

1. The simulator skips policies outside the `enabled` state. Entra evaluates
   [report-only policies](https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-conditional-access-report-only)
   without enforcing their grant controls. Check the sign-in logs for those
   results before enabling a policy.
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

---

# Admin Quick-Start Guide

*Sample tenant used throughout: contoso.com*

## Why This Tool Exists

Conditional Access (CA) policies in Entra ID interact with each other in ways
that aren't always obvious. A change that looks safe on its own — tightening
one policy, adding a new group to another — can silently lock out an admin,
block a service account, or leave a gap that lets in exactly the sign-in you
meant to stop.

This tool lets you test a proposed set of CA policies against realistic
sign-in scenarios entirely offline, before anything touches your production
tenant. Think of it as a dry run for policy changes: you describe who's
signing in, from where, on what device — and the simulator tells you exactly
what Entra would decide, and which policy caused that decision.

**When to use it:**

- Before deploying a new or modified CA policy to production
- When onboarding a new app and you need to confirm existing policies will apply correctly
- To document "known good" policy behavior as version-controlled test cases
- To explain CA behavior to auditors or stakeholders without needing tenant access

## Step 1 — Install and Verify

Clone the repository and confirm the test suite passes. This proves the
simulator itself is working correctly before you trust any output from it.

```bash
git clone https://github.com/dilawarhassanshaikh/entra-conditional-access-simulator.git
cd entra-conditional-access-simulator
pip install -r requirements.txt
python -m pytest tests/ -v
```

![Cloning the repo and confirming all 6 built-in tests pass](docs/images/01_install_and_test.png)

*Figure 1 — Cloning the repo and confirming all 6 built-in tests pass.*

If you see "6 passed" like above, the simulator's logic is verified and
you're ready to test your own scenarios.

## Step 2 — Understand the Sample Policies

The repo ships with `sample_policies/sample_ca_policies.json` — five example
CA policies modeled on a typical contoso.com tenant. This is the file you'll
eventually replace with your own tenant's real policy logic.

![Two sample policies: org-wide MFA and a stricter admin rule](docs/images/02_view_policies.png)

*Figure 2 — Two of the five sample policies: an org-wide MFA requirement, and a stricter rule for admin groups.*

Each policy mirrors the real Microsoft Graph `conditionalAccessPolicy` shape:
who it targets (users/groups), what it targets (apps, platforms, locations),
and what it demands (grant controls like MFA or a compliant device). The five
samples cover the patterns most tenants use:

- **CA001** — Require MFA for all users
- **CA002** — Block legacy authentication protocols
- **CA003** — Require MFA + compliant device for Global/Security Admins
- **CA004** — Block sign-ins from untrusted countries
- **CA005** — Require MFA on high risk sign-ins (report-only — doesn't enforce yet)

## Step 3 — Describe a Sign-In Scenario

A "scenario" is a hypothetical sign-in: a user, their group membership, the
app they're hitting, their device state, and where they're signing in from.
`sample_scenarios/scenarios.json` has five ready-made examples for contoso.com.

![Carol, a Global Admin, signing in from a trusted network on a non-compliant laptop](docs/images/03_scenario_preview.png)

*Figure 3 — Carol, a Global Admin, signing in from a trusted network but on a non-compliant personal laptop.*

This is the question every admin actually cares about: "if this exact
situation happened, what would Entra do?" Instead of guessing, you can
answer it precisely.

## Step 4 — Run the Simulation

Point the CLI at your policies file and your scenarios file. It evaluates
every scenario against every enabled policy and prints a clear decision for
each.

```bash
python -m ca_simulator.cli \
    --policies sample_policies/sample_ca_policies.json \
    --scenarios sample_scenarios/scenarios.json
```

![Simulation results: Carol granted with controls, Dave blocked](docs/images/04_run_results.png)

*Figure 4 — Carol is granted access but only after satisfying the compliant-device control; Dave is blocked outright by the geo-block policy.*

### Reading the output

| Decision | Meaning |
|---|---|
| **GRANTED** | All in-scope policies are satisfied. Access proceeds. |
| **GRANT_WITH_CONTROLS** | At least one required control (e.g. MFA, compliant device) isn't yet satisfied in this scenario. |
| **BLOCKED** | An in-scope Block policy fired. Access is denied outright, regardless of other policies. |

The per-policy breakdown underneath each scenario shows exactly which
policies were "in scope" (their conditions matched) versus skipped, and why —
so there's never any guesswork about which rule caused a given outcome.

## Step 5 — Test Your Own Tenant's Policies

Once you're comfortable with the sample data, replace it with your own:

1. Export or transcribe your real CA policies into the same JSON shape as `sample_ca_policies.json`
2. Write out the sign-in scenarios you're worried about — e.g. "contractor from an unmanaged device," "break-glass account from an unusual location"
3. Run the CLI against your files instead of the samples
4. Add `--json-out results.json` to get machine-readable output you can archive or feed into a pipeline

![Exporting results as JSON for CI](docs/images/05_ci_output.png)

*Figure 5 — Exporting results as JSON, e.g. to fail a CI build automatically if a policy change accidentally allows legacy auth through.*

## Step 6 — Keep It Honest

This is a planning and regression-testing aid, not a certified replica of
Entra's production evaluation engine. Two rules keep it useful rather than
misleading:

- Always validate real policy behavior in a test tenant (or Entra's own What If tool) before trusting a production rollout to this simulator alone.
- Treat the JSON policy files as the source of truth for testing — if your real tenant policies change, update the JSON to match, or the simulator will be testing a stale copy of reality.

### Quick Reference

| Task | Command |
|---|---|
| Install dependencies | `pip install -r requirements.txt` |
| Run built-in tests | `python -m pytest tests/ -v` |
| Run a simulation | `python -m ca_simulator.cli --policies <file> --scenarios <file>` |
| Export machine-readable results | `...add --json-out results.json` |

A downloadable Word version of this guide is also available at
[`docs/Entra_CA_Simulator_Admin_Guide.docx`](docs/Entra_CA_Simulator_Admin_Guide.docx).

---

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
