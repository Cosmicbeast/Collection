"""Central execution tool registry uniting Activities 11-30 for ExecutionAgent and HITL Gate."""

from __future__ import annotations

from apps.agents.tools.inbound_tools import INBOUND_PREVIEWS, INBOUND_RUNNERS, INBOUND_TOOLS
from apps.agents.tools.inventory_tools import INVENTORY_PREVIEWS, INVENTORY_RUNNERS, INVENTORY_TOOLS
from apps.agents.tools.ops_desk_tools import OPS_DESK_PREVIEWS, OPS_DESK_RUNNERS, OPS_DESK_TOOLS
from apps.agents.tools.outbound_tools import OUTBOUND_PREVIEWS, OUTBOUND_RUNNERS, OUTBOUND_TOOLS

ALL_EXECUTION_TOOLS = [
    *INBOUND_TOOLS,
    *INVENTORY_TOOLS,
    *OUTBOUND_TOOLS,
    *OPS_DESK_TOOLS,
]

ALL_PREVIEW_VALIDATORS = {
    **INBOUND_PREVIEWS,
    **INVENTORY_PREVIEWS,
    **OUTBOUND_PREVIEWS,
    **OPS_DESK_PREVIEWS,
}

ALL_GUARDED_RUNNERS = {
    **INBOUND_RUNNERS,
    **INVENTORY_RUNNERS,
    **OUTBOUND_RUNNERS,
    **OPS_DESK_RUNNERS,
}
