"""AgentCoordinator — decide whether to delegate or execute locally."""
from __future__ import annotations

import logging
import warnings
from typing import Optional

from .delegation import DelegationRequest
from .registry import AgentCapabilitySet, AgentRegistry

logger = logging.getLogger(__name__)


class ExecutionMode:
    LOCAL    = "local"    # execute on this agent
    DELEGATE = "delegate" # send to a more suitable agent


class AgentCoordinator:
    """Decide how to route an operation: locally or via delegation.

    Args:
        registry:        Registry of available agents.
        local_agent_id:  This agent's own ID (excluded from delegation targets).
        event_bus:       Deprecated and ignored. It was stored and never used, so a
                         bus passed here never received an event (#9). Passing
                         one warns; the parameter goes in a later minor. To
                         publish decisions, call your bus (for example
                         nodus-events' ``EventBus.publish``) around
                         ``decide_mode()``.
    """

    def __init__(
        self,
        registry: AgentRegistry,
        *,
        local_agent_id: str = "local",
        event_bus=None,
    ) -> None:
        self._registry = registry
        self._local_agent_id = local_agent_id
        if event_bus is not None:
            warnings.warn(
                "AgentCoordinator(event_bus=...) is ignored: no event was ever "
                "published to it. The parameter will be removed in a later minor "
                "release; publish decisions from your own code instead.",
                DeprecationWarning,
                stacklevel=2,
            )

    def decide_mode(self, request: DelegationRequest) -> str:
        """Return ``ExecutionMode.LOCAL`` or ``ExecutionMode.DELEGATE``.

        Whether the local agent can take the work is
        ``AgentCapabilitySet.can_handle``, the rule ``find_capable`` uses: available
        (DEGRADED counts) and holding every required capability.

        - Local agent unregistered or UNAVAILABLE: DELEGATE if another agent can
          handle it, else LOCAL (nothing to delegate to). Before #8 this was
          always LOCAL, so work stayed on an agent marked unable to run it.
        - Local agent lacks a required capability: DELEGATE.
        - Another capable agent's load is below 80% of the local agent's:
          DELEGATE.
        - Otherwise LOCAL.
        """
        caps = request.required_capabilities
        local = self._registry.get(self._local_agent_id)
        external = self._external_candidates(caps)
        if local is None or not local.is_available:
            return ExecutionMode.DELEGATE if external else ExecutionMode.LOCAL
        if not local.can_handle(caps):
            return ExecutionMode.DELEGATE
        if external and external[0].load < local.load * 0.8:
            return ExecutionMode.DELEGATE
        return ExecutionMode.LOCAL

    def _external_candidates(self, required_capabilities: list[str]) -> list[AgentCapabilitySet]:
        """Agents other than the local one that can handle the work, by load."""
        return [
            a for a in self._registry.find_capable(required_capabilities)
            if a.agent_id != self._local_agent_id
        ]

    def select_agent(
        self,
        request: DelegationRequest,
    ) -> Optional[AgentCapabilitySet]:
        """Select the best agent to handle *request*.

        Returns None if no capable agent is available (caller should fail-local).
        """
        external = self._external_candidates(request.required_capabilities)
        if not external:
            return None
        return external[0]  # lowest-load capable agent
