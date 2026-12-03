from typing import Literal

from typing_extensions import TypedDict


class ManagedScheduleConfigParam(TypedDict, total=False):
    """Schedule management scope; omission defaults to identity."""

    access_scope: Literal["identity", "template"]


class ManagedToolConfigParam(TypedDict, total=False):
    """Replaces the entire Template baseline; {} or enabled_tools=[] clears it."""

    enabled_tools: list[str]
    schedule: ManagedScheduleConfigParam | None
