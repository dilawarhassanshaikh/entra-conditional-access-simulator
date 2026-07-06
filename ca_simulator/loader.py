"""Load CA policies and scenarios from JSON files."""

import json
from typing import List

from .models import CAPolicy, Conditions, GrantControl, GrantControls, GrantOperator, Scenario


def load_policies(path: str) -> List[CAPolicy]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    policies = []
    for item in data["policies"]:
        cond = item.get("conditions", {})
        conditions = Conditions(
            include_users=cond.get("includeUsers", ["All"]),
            exclude_users=cond.get("excludeUsers", []),
            include_groups=cond.get("includeGroups", []),
            exclude_groups=cond.get("excludeGroups", []),
            include_applications=cond.get("includeApplications", ["All"]),
            exclude_applications=cond.get("excludeApplications", []),
            include_platforms=cond.get("includePlatforms", ["All"]),
            exclude_platforms=cond.get("excludePlatforms", []),
            include_locations=cond.get("includeLocations", ["All"]),
            exclude_locations=cond.get("excludeLocations", []),
            client_app_types=cond.get("clientAppTypes", ["all"]),
            sign_in_risk_levels=cond.get("signInRiskLevels", []),
            user_risk_levels=cond.get("userRiskLevels", []),
        )

        block = item.get("block", False)
        grant_controls = None
        gc = item.get("grantControls")
        if gc:
            grant_controls = GrantControls(
                operator=GrantOperator(gc.get("operator", "OR")),
                controls=[GrantControl(c) for c in gc.get("controls", [])],
            )

        policies.append(
            CAPolicy(
                id=item["id"],
                display_name=item["displayName"],
                state=item.get("state", "enabled"),
                conditions=conditions,
                grant_controls=grant_controls,
                block=block,
            )
        )
    return policies


def load_scenarios(path: str) -> List[Scenario]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return [
        Scenario(
            user=s["user"],
            user_groups=s.get("userGroups", []),
            application=s["application"],
            platform=s["platform"],
            location=s["location"],
            client_app_type=s.get("clientAppType", "browser"),
            device_compliant=s.get("deviceCompliant", False),
            device_domain_joined=s.get("deviceDomainJoined", False),
            mfa_satisfied=s.get("mfaSatisfied", False),
            sign_in_risk=s.get("signInRisk", "none"),
            user_risk=s.get("userRisk", "none"),
        )
        for s in data["scenarios"]
    ]
