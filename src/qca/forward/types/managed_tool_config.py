from typing import Literal

from qca.common._models import BaseModel


class ManagedScheduleConfig(BaseModel):
    """Template Schedule scope; template confines management to its Schedules."""

    access_scope: Literal["identity", "template"]


class ManagedToolConfig(BaseModel):
    """Forward-managed tools, distinct from tools[].enabled_tools."""

    enabled_tools: list[str]
    schedule: ManagedScheduleConfig | None = None
