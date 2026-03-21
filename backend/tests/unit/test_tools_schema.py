"""
Unit tests for the TOOLS list in app.agent.tools.
Verifies structure, uniqueness, and required parameters.
"""
from app.agent.tools import TOOLS


def test_tool_count():
    """There should be exactly 7 tools defined."""
    assert len(TOOLS) == 7


def test_all_have_required_fields():
    """Every tool must have 'type' and 'function', and the function must have
    'name', 'description', and 'parameters'."""
    for tool in TOOLS:
        assert "type" in tool, f"Missing 'type' in tool: {tool}"
        assert "function" in tool, f"Missing 'function' in tool: {tool}"
        fn = tool["function"]
        assert "name" in fn, f"Missing 'name' in tool function: {fn}"
        assert "description" in fn, f"Missing 'description' in tool function: {fn}"
        assert "parameters" in fn, f"Missing 'parameters' in tool function: {fn}"


def test_tool_names_unique():
    """Each tool must have a unique name."""
    names = [tool["function"]["name"] for tool in TOOLS]
    assert len(names) == len(set(names)), f"Duplicate tool names found: {names}"


def test_log_entry_requires_log_type():
    """The 'log_entry' tool must require the 'log_type' parameter."""
    tool = next(t for t in TOOLS if t["function"]["name"] == "log_entry")
    required = tool["function"]["parameters"].get("required", [])
    assert "log_type" in required


def test_generate_plan_requires_plan_type_and_description():
    """The 'generate_plan' tool must require both 'plan_type' and 'description'."""
    tool = next(t for t in TOOLS if t["function"]["name"] == "generate_plan")
    required = tool["function"]["parameters"].get("required", [])
    assert "plan_type" in required
    assert "description" in required


def test_search_knowledge_base_requires_query():
    """The 'search_knowledge_base' tool must require 'query'."""
    tool = next(t for t in TOOLS if t["function"]["name"] == "search_knowledge_base")
    required = tool["function"]["parameters"].get("required", [])
    assert "query" in required
