"""
Data models for the Entra Conditional Access Simulator.

These are simplified representations of the real Microsoft Graph
conditionalAccessPolicy resource, trimmed down to the fields that
actually drive evaluation logic in this simulator.

Reference: https://learn.microsoft.com/en-us/graph/api/resources/conditionalaccesspolicy
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class GrantControl(str, Enum):
    BLOCK = "block"
    MFA = "mfa"
    COMPLIANT_DEVICE = "compliantDevice"
    DOMAIN_JOINED_DEVICE = "domainJoinedDevice"
    APPROVED_APP = "approvedApplication"
    APP_PROTECTION = "appProtectionPolicy"
    PASSWORD_CHANGE = "passwordChange"


class GrantOperator(str, Enum):
    AND = "AND"
    OR = "OR"


@dataclass
class Conditions:
    """Assignment conditions that determine whether a policy applies."""

    include_users: List[str] = field(default_factory=lambda: ["All"])
    exclude_users: List[str] = field(default_factory=list)
    include_groups: List[str] = field(default_factory=list)
    exclude_groups: List[str] = field(default_factory=list)

    include_applications: List[str] = field(default_factory=lambda: ["All"])
    exclude_applications: List[str] = field(default_factory=list)

    include_platforms: List[str] = field(default_factory=lambda: ["All"])
    exclude_platforms: List[str] = field(default_factory=list)

    include_locations: List[str] = field(default_factory=lambda: ["All"])
    exclude_locations: List[str] = field(default_factory=list)

    client_app_types: List[str] = field(default_factory=lambda: ["all"])

    sign_in_risk_levels: List[str] = field(default_factory=list)
    user_risk_levels: List[str] = field(default_factory=list)


@dataclass
class GrantControls:
    operator: GrantOperator = GrantOperator.OR
    controls: List[GrantControl] = field(default_factory=list)


@dataclass
class CAPolicy:
    id: str
    display_name: str
    state: str  # "enabled", "disabled", "enabledForReportingButNotEnforced"
    conditions: Conditions
    grant_controls: Optional[GrantControls] = None
    block: bool = False  # True if the policy's sole control is Block


@dataclass
class Scenario:
    """A hypothetical sign-in event to evaluate against policies."""

    user: str
    user_groups: List[str]
    application: str
    platform: str
    location: str
    client_app_type: str = "browser"
    device_compliant: bool = False
    device_domain_joined: bool = False
    mfa_satisfied: bool = False
    sign_in_risk: str = "none"  # none, low, medium, high
    user_risk: str = "none"
