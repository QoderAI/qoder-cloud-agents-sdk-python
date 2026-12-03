from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Union

from typing_extensions import TypedDict

if TYPE_CHECKING:
    from .agent_toolset20260401_params import AgentToolset20260401Params
    from .browser_toolset20260714_params import BrowserToolset20260714Params
    from .custom_skill_params import CustomSkillParams
    from .custom_tool_params import CustomToolParams
    from .mcp_toolset_params import MCPToolsetParams
    from .model_config_params import ModelConfigParams
    from .qoder_skill_params import QoderSkillParams
    from .urlmcp_server_params import URLMCPServerParams

__all__ = ["SessionAgentUpdateParam"]


class SessionAgentUpdateParam(TypedDict, total=False):
    """Patch the embedded snapshot, not its ID/version or coordinator roster.

    model, system, skills, name and description require session-agent-patch-2026-07-21.
    Lists are complete replacements; wait for idle for a clean Turn boundary.
    """

    name: str
    description: str
    model: Union[str, ModelConfigParams]
    system: Optional[str]
    skills: List[Union[QoderSkillParams, CustomSkillParams]]
    mcp_servers: List[URLMCPServerParams]
    tools: List[Union[AgentToolset20260401Params, BrowserToolset20260714Params, MCPToolsetParams, CustomToolParams]]
