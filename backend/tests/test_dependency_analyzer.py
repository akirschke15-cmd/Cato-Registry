"""Tests for DependencyAnalyzer: dependency map, cascade alerts, and graph.

All tests are pure unit tests with no database access. The DependencyAnalyzer
is stateless, so each test constructs a fresh instance.

Coverage per 10-TESTING.md:
- Dependency map has correct entries
- Cascade alert generated when upstream is blocked → critical severity
- Cascade alert generated when upstream is at_risk → high severity
- No alerts when all workstreams are healthy
- Multiple cascade paths detected in a single call
- Dependency graph has correct structure
"""

import pytest

from app.services.dependency_analyzer import DependencyAnalyzer


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _analyzer() -> DependencyAnalyzer:
    return DependencyAnalyzer()


def _healthy_workstreams() -> list[dict]:
    """Five Waypoint workstreams all in healthy (green/active) state."""
    return [
        {"name": "Agent Design", "health": "green", "status": "active"},
        {"name": "AgentOps", "health": "green", "status": "active"},
        {"name": "Governance Alignment", "health": "green", "status": "active"},
        {"name": "Platform", "health": "green", "status": "active"},
        {"name": "Change Management", "health": "green", "status": "active"},
    ]


# ---------------------------------------------------------------------------
# define_dependencies: map structure and correctness
# ---------------------------------------------------------------------------


def test_define_dependencies_returns_a_list() -> None:
    """define_dependencies returns a list."""
    deps = _analyzer().define_dependencies()
    assert isinstance(deps, list)


def test_define_dependencies_has_five_entries() -> None:
    """The Waypoint dependency map contains exactly five entries."""
    deps = _analyzer().define_dependencies()
    assert len(deps) == 5


def test_define_dependencies_each_entry_has_required_keys() -> None:
    """Each dependency entry has from, to, type, and description keys."""
    required = {"from", "to", "type", "description"}
    for dep in _analyzer().define_dependencies():
        missing = required - dep.keys()
        assert not missing, f"Dependency entry missing keys: {missing} in {dep}"


def test_define_dependencies_agent_design_to_agentops_present() -> None:
    """Agent Design → AgentOps (spec) dependency is present."""
    deps = _analyzer().define_dependencies()
    match = [
        d for d in deps
        if d["from"] == "Agent Design" and d["to"] == "AgentOps" and d["type"] == "spec"
    ]
    assert len(match) == 1, "Expected exactly one Agent Design → AgentOps spec dependency."


def test_define_dependencies_governance_to_agent_design_present() -> None:
    """Governance Alignment → Agent Design (policy) dependency is present."""
    deps = _analyzer().define_dependencies()
    match = [
        d for d in deps
        if d["from"] == "Governance Alignment" and d["to"] == "Agent Design" and d["type"] == "policy"
    ]
    assert len(match) == 1


def test_define_dependencies_governance_to_platform_present() -> None:
    """Governance Alignment → Platform (policy) dependency is present."""
    deps = _analyzer().define_dependencies()
    match = [
        d for d in deps
        if d["from"] == "Governance Alignment" and d["to"] == "Platform" and d["type"] == "policy"
    ]
    assert len(match) == 1


def test_define_dependencies_agent_design_to_platform_present() -> None:
    """Agent Design → Platform (integration) dependency is present."""
    deps = _analyzer().define_dependencies()
    match = [
        d for d in deps
        if d["from"] == "Agent Design" and d["to"] == "Platform" and d["type"] == "integration"
    ]
    assert len(match) == 1


def test_define_dependencies_change_management_to_agentops_present() -> None:
    """Change Management → AgentOps (readiness) dependency is present."""
    deps = _analyzer().define_dependencies()
    match = [
        d for d in deps
        if d["from"] == "Change Management" and d["to"] == "AgentOps" and d["type"] == "readiness"
    ]
    assert len(match) == 1


def test_define_dependencies_descriptions_are_non_empty() -> None:
    """All dependency descriptions are non-empty strings."""
    for dep in _analyzer().define_dependencies():
        assert isinstance(dep["description"], str)
        assert len(dep["description"]) > 0, f"Empty description in {dep}"


# ---------------------------------------------------------------------------
# analyze_cascade_risks: blocked upstream → critical alert
# ---------------------------------------------------------------------------


def test_cascade_risk_blocked_upstream_yields_critical_alert() -> None:
    """When upstream is blocked (health=red), cascade alert severity is critical."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    # Mark Agent Design as blocked.
    for ws in workstreams:
        if ws["name"] == "Agent Design":
            ws["health"] = "red"
            ws["status"] = "blocked"

    deps = analyzer.define_dependencies()
    alerts = analyzer.analyze_cascade_risks(workstreams, deps)

    critical_alerts = [a for a in alerts if a["severity"] == "critical"]
    # Agent Design → AgentOps and Agent Design → Platform both become critical.
    assert len(critical_alerts) >= 1

    affected_downstreams = {a["to_workstream"] for a in critical_alerts}
    # Both AgentOps and Platform depend on Agent Design.
    assert "AgentOps" in affected_downstreams or "Platform" in affected_downstreams


def test_cascade_risk_blocked_alert_has_from_workstream_field() -> None:
    """Cascade alert for blocked upstream includes correct from_workstream."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    for ws in workstreams:
        if ws["name"] == "Agent Design":
            ws["health"] = "red"

    alerts = analyzer.analyze_cascade_risks(workstreams, analyzer.define_dependencies())
    agent_design_alerts = [a for a in alerts if a["from_workstream"] == "Agent Design"]

    assert len(agent_design_alerts) >= 1


def test_cascade_risk_blocked_alert_message_mentions_both_workstreams() -> None:
    """Alert message references both the upstream and downstream workstream names."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    for ws in workstreams:
        if ws["name"] == "Change Management":
            ws["health"] = "red"

    deps = analyzer.define_dependencies()
    alerts = analyzer.analyze_cascade_risks(workstreams, deps)

    cm_to_agentops = [
        a for a in alerts
        if a["from_workstream"] == "Change Management" and a["to_workstream"] == "AgentOps"
    ]
    assert len(cm_to_agentops) == 1
    alert = cm_to_agentops[0]
    assert "Change Management" in alert["message"]
    assert "AgentOps" in alert["message"]


def test_cascade_risk_blocked_alert_has_recommendation() -> None:
    """Cascade alert for blocked workstream includes a non-empty recommendation."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    for ws in workstreams:
        if ws["name"] == "Governance Alignment":
            ws["health"] = "red"

    alerts = analyzer.analyze_cascade_risks(workstreams, analyzer.define_dependencies())
    governance_alerts = [a for a in alerts if a["from_workstream"] == "Governance Alignment"]

    assert len(governance_alerts) >= 1
    for alert in governance_alerts:
        assert isinstance(alert["recommendation"], str)
        assert len(alert["recommendation"]) > 0


# ---------------------------------------------------------------------------
# analyze_cascade_risks: at_risk upstream → high alert
# ---------------------------------------------------------------------------


def test_cascade_risk_at_risk_upstream_yields_high_alert() -> None:
    """When upstream is at_risk (health=yellow), cascade alert severity is high."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    for ws in workstreams:
        if ws["name"] == "Agent Design":
            ws["health"] = "yellow"
            ws["status"] = "at_risk"

    alerts = analyzer.analyze_cascade_risks(workstreams, analyzer.define_dependencies())
    high_alerts = [a for a in alerts if a["severity"] == "high"]

    assert len(high_alerts) >= 1


def test_cascade_risk_at_risk_alert_is_not_critical() -> None:
    """at_risk upstream must not produce critical alerts."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    for ws in workstreams:
        if ws["name"] == "Governance Alignment":
            ws["health"] = "yellow"

    alerts = analyzer.analyze_cascade_risks(workstreams, analyzer.define_dependencies())
    governance_alerts = [a for a in alerts if a["from_workstream"] == "Governance Alignment"]

    for alert in governance_alerts:
        assert alert["severity"] == "high", (
            f"Expected high severity for at_risk upstream, got: {alert['severity']}"
        )


# ---------------------------------------------------------------------------
# analyze_cascade_risks: all healthy → no alerts
# ---------------------------------------------------------------------------


def test_no_alerts_when_all_workstreams_are_healthy() -> None:
    """analyze_cascade_risks returns an empty list when all workstreams are green."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    alerts = analyzer.analyze_cascade_risks(workstreams, analyzer.define_dependencies())

    assert alerts == [], f"Expected no alerts but got: {alerts}"


def test_no_alerts_returns_empty_list_type() -> None:
    """Return value is always a list, never None."""
    analyzer = _analyzer()
    result = analyzer.analyze_cascade_risks([], analyzer.define_dependencies())
    assert isinstance(result, list)


# ---------------------------------------------------------------------------
# analyze_cascade_risks: multiple cascade paths
# ---------------------------------------------------------------------------


def test_multiple_cascade_paths_detected_when_two_upstreams_degraded() -> None:
    """When two upstream workstreams are degraded, alerts span all affected edges."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    for ws in workstreams:
        if ws["name"] in ("Agent Design", "Governance Alignment"):
            ws["health"] = "red"

    alerts = analyzer.analyze_cascade_risks(workstreams, analyzer.define_dependencies())

    # Agent Design → AgentOps, Agent Design → Platform,
    # Governance → Agent Design, Governance → Platform
    assert len(alerts) >= 3, (
        f"Expected at least 3 cascade alerts, got {len(alerts)}: {alerts}"
    )


def test_multiple_cascade_paths_have_unique_to_workstreams_or_from_workstreams() -> None:
    """Each alert has a distinct (from, to) pair when multiple paths are triggered."""
    analyzer = _analyzer()
    workstreams = _healthy_workstreams()

    for ws in workstreams:
        if ws["name"] in ("Agent Design", "Change Management"):
            ws["health"] = "red"

    alerts = analyzer.analyze_cascade_risks(workstreams, analyzer.define_dependencies())
    pairs = [(a["from_workstream"], a["to_workstream"]) for a in alerts]

    # All (from, to) pairs should be unique (no duplicate alerts for the same edge).
    assert len(pairs) == len(set(pairs)), "Duplicate cascade alert edges detected."


def test_cascade_alert_missing_upstream_workstream_is_skipped() -> None:
    """Dependency edges whose upstream workstream is not in the list are skipped silently."""
    analyzer = _analyzer()

    # Provide only a partial workstream list — "Agent Design" is missing.
    partial_workstreams = [
        {"name": "AgentOps", "health": "green", "status": "active"},
        {"name": "Platform", "health": "green", "status": "active"},
    ]

    alerts = analyzer.analyze_cascade_risks(partial_workstreams, analyzer.define_dependencies())

    # No alert should reference "Agent Design" as from_workstream since it's absent.
    agent_alerts = [a for a in alerts if a["from_workstream"] == "Agent Design"]
    assert agent_alerts == []


# ---------------------------------------------------------------------------
# get_dependency_graph: structure validation
# ---------------------------------------------------------------------------


def test_get_dependency_graph_returns_dict_with_required_keys() -> None:
    """get_dependency_graph returns a dict with nodes, edges, and adjacency."""
    graph = _analyzer().get_dependency_graph()
    assert isinstance(graph, dict)
    assert "nodes" in graph
    assert "edges" in graph
    assert "adjacency" in graph


def test_get_dependency_graph_nodes_is_list_of_strings() -> None:
    """nodes in the dependency graph are a list of workstream name strings."""
    graph = _analyzer().get_dependency_graph()
    nodes = graph["nodes"]
    assert isinstance(nodes, list)
    assert all(isinstance(n, str) for n in nodes)


def test_get_dependency_graph_nodes_contains_all_waypoint_workstreams() -> None:
    """The graph nodes include all five Waypoint workstreams."""
    expected = {
        "Agent Design",
        "AgentOps",
        "Governance Alignment",
        "Platform",
        "Change Management",
    }
    graph = _analyzer().get_dependency_graph()
    actual = set(graph["nodes"])
    assert expected.issubset(actual), f"Missing nodes: {expected - actual}"


def test_get_dependency_graph_edges_count_matches_dependencies() -> None:
    """The edges list has the same number of entries as define_dependencies()."""
    analyzer = _analyzer()
    deps = analyzer.define_dependencies()
    graph = analyzer.get_dependency_graph()
    assert len(graph["edges"]) == len(deps)


def test_get_dependency_graph_each_edge_has_from_to_type_description() -> None:
    """Each edge dict in the graph contains from, to, type, and description."""
    required = {"from", "to", "type", "description"}
    graph = _analyzer().get_dependency_graph()
    for edge in graph["edges"]:
        missing = required - edge.keys()
        assert not missing, f"Edge missing keys {missing}: {edge}"


def test_get_dependency_graph_adjacency_maps_agent_design_to_downstreams() -> None:
    """Adjacency list for Agent Design includes both AgentOps and Platform."""
    graph = _analyzer().get_dependency_graph()
    adjacency = graph["adjacency"]
    agent_design_neighbors = set(adjacency.get("Agent Design", []))
    assert "AgentOps" in agent_design_neighbors
    assert "Platform" in agent_design_neighbors


def test_get_dependency_graph_adjacency_is_dict_of_lists() -> None:
    """Adjacency is a dict where each value is a list of workstream name strings."""
    graph = _analyzer().get_dependency_graph()
    adjacency = graph["adjacency"]
    assert isinstance(adjacency, dict)
    for key, neighbors in adjacency.items():
        assert isinstance(key, str)
        assert isinstance(neighbors, list)
        assert all(isinstance(n, str) for n in neighbors)
