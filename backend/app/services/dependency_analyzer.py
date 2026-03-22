"""Cross-workstream dependency analysis for the Waypoint program.

Encapsulates the known dependency relationships between Waypoint workstreams
and evaluates cascade risks when an upstream workstream is in a degraded state.

The dependency map is intentionally hardcoded because the Waypoint program
workstream topology is fixed by program design (not user-configurable).
Allowing ad-hoc user-defined dependencies would introduce data integrity
risks that outweigh the flexibility benefit at this stage.

Per 08-BUSINESS-LOGIC.md and 06-IMPLEMENTATION-PLAN.md (Tier 3).
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Statuses that signal the upstream workstream cannot satisfy its dependents.
_AT_RISK_STATUSES = frozenset({"at_risk", "yellow"})
_BLOCKED_STATUSES = frozenset({"blocked", "red"})


class DependencyAnalyzer:
    """Analyze cross-workstream dependencies and generate cascade risk alerts.

    This class is stateless: all methods are deterministic given their inputs.
    No database access occurs here; the caller is responsible for supplying
    resolved workstream data.
    """

    def define_dependencies(self) -> list[dict[str, Any]]:
        """Return the canonical Waypoint workstream dependency map.

        Each entry describes a directed dependency edge:
            from  – the upstream workstream that a downstream relies on
            to    – the downstream workstream that blocks or is affected
            type  – category of the dependency (spec / policy / integration / readiness)
            description – human-readable explanation of why the dependency exists

        Returns:
            List of dependency dicts. The list is ordered by logical dependency
            depth (upstream-first) to aid human readability.
        """
        return [
            {
                "from": "Agent Design",
                "to": "AgentOps",
                "type": "spec",
                "description": (
                    "AgentOps depends on agent spec from Agent Design"
                ),
            },
            {
                "from": "Governance Alignment",
                "to": "Agent Design",
                "type": "policy",
                "description": (
                    "Agent Design blocked until AI policy approved"
                ),
            },
            {
                "from": "Governance Alignment",
                "to": "Platform",
                "type": "policy",
                "description": (
                    "Platform deployment requires governance sign-off"
                ),
            },
            {
                "from": "Agent Design",
                "to": "Platform",
                "type": "integration",
                "description": (
                    "Platform needs finalized agent APIs"
                ),
            },
            {
                "from": "Change Management",
                "to": "AgentOps",
                "type": "readiness",
                "description": (
                    "AgentOps launch requires change management readiness"
                ),
            },
        ]

    def analyze_cascade_risks(
        self,
        workstreams: list[dict[str, Any]],
        dependencies: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Evaluate each dependency edge against live workstream health data.

        For each dependency where the upstream ("from") workstream is in a
        degraded state (at_risk / yellow or blocked / red), this method
        generates a cascade alert for the downstream ("to") workstream.

        Severity mapping:
            blocked / red  → critical
            at_risk / yellow → high

        Args:
            workstreams:  List of workstream health dicts. Each must have at
                          minimum: name (str), health (str), status (str).
            dependencies: Dependency edges, typically from define_dependencies().

        Returns:
            List of cascade alert dicts with keys:
                from_workstream  (str)
                to_workstream    (str)
                alert_type       (str) dependency type from the edge definition
                severity         (str) "critical" or "high"
                message          (str) human-readable alert narrative
                recommendation   (str) suggested action
        """
        # Build a quick lookup from workstream name → health/status data.
        ws_by_name: dict[str, dict[str, Any]] = {
            ws["name"]: ws for ws in workstreams if "name" in ws
        }

        alerts: list[dict[str, Any]] = []

        for dep in dependencies:
            from_name: str = dep.get("from", "")
            to_name: str = dep.get("to", "")
            dep_type: str = dep.get("type", "")
            description: str = dep.get("description", "")

            upstream = ws_by_name.get(from_name)
            if upstream is None:
                logger.debug(
                    "Upstream workstream %r not found in provided list; skipping.",
                    from_name,
                )
                continue

            health = upstream.get("health", "").lower()
            ws_status = upstream.get("status", "").lower()

            # Determine degradation level using both health colour and lifecycle status.
            is_blocked = health in _BLOCKED_STATUSES or ws_status in _BLOCKED_STATUSES
            is_at_risk = (
                not is_blocked
                and (health in _AT_RISK_STATUSES or ws_status in _AT_RISK_STATUSES)
            )

            if not (is_blocked or is_at_risk):
                continue

            severity = "critical" if is_blocked else "high"
            degradation_label = "blocked" if is_blocked else "at risk"

            message = (
                f"{from_name} is {degradation_label}, which puts {to_name} at risk "
                f"because {description}."
            )

            if is_blocked:
                recommendation = (
                    f"Escalate the blocker in {from_name} immediately. "
                    f"{to_name} cannot proceed until this is resolved."
                )
            else:
                recommendation = (
                    f"Monitor {from_name} closely and prepare contingency plans "
                    f"for {to_name} in case the situation worsens."
                )

            alerts.append(
                {
                    "from_workstream": from_name,
                    "to_workstream": to_name,
                    "alert_type": dep_type,
                    "severity": severity,
                    "message": message,
                    "recommendation": recommendation,
                }
            )

            logger.info(
                "Cascade alert generated: from=%r to=%r severity=%r",
                from_name,
                to_name,
                severity,
            )

        return alerts

    def get_dependency_graph(self) -> dict[str, Any]:
        """Return the dependency map as an adjacency list for frontend visualization.

        The adjacency list maps each workstream name to the list of workstreams
        that depend on it (i.e., downstream consumers).

        Returns:
            Dict with keys:
                nodes  – list of unique workstream names (str)
                edges  – list of {from, to, type, description} dicts
                adjacency – dict mapping each node to its downstream neighbors
        """
        deps = self.define_dependencies()

        node_set: set[str] = set()
        for dep in deps:
            node_set.add(dep["from"])
            node_set.add(dep["to"])

        adjacency: dict[str, list[str]] = {name: [] for name in node_set}
        for dep in deps:
            adjacency[dep["from"]].append(dep["to"])

        return {
            "nodes": sorted(node_set),
            "edges": [
                {
                    "from": d["from"],
                    "to": d["to"],
                    "type": d["type"],
                    "description": d["description"],
                }
                for d in deps
            ],
            "adjacency": adjacency,
        }


# ---------------------------------------------------------------------------
# Module-level singleton factory
# ---------------------------------------------------------------------------


def get_dependency_analyzer() -> DependencyAnalyzer:
    """Return a DependencyAnalyzer instance.

    Suitable for use as a FastAPI dependency. The analyzer is stateless so
    a new instance per request is lightweight.
    """
    return DependencyAnalyzer()
