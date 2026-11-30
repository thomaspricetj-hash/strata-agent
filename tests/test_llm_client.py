"""Tests for the LLM client plan parsing."""
from strata_agent.llm_client import LLMClient


def test_parse_steps_json_list():
    response = '["Analyze", "Edit", "Test"]'
    assert LLMClient._parse_steps(response) == ["Analyze", "Edit", "Test"]


def test_parse_steps_json_object():
    response = '{"steps": ["Analyze repo", "Apply edits"]}'
    assert LLMClient._parse_steps(response) == ["Analyze repo", "Apply edits"]


def test_parse_steps_numbered_lines():
    response = "Here is the plan:\n1. Analyze\n2. Edit files\n3. Run tests"
    assert LLMClient._parse_steps(response) == ["Analyze", "Edit files", "Run tests"]


def test_parse_steps_bullets():
    response = "- First step\n- Second step"
    assert LLMClient._parse_steps(response) == ["First step", "Second step"]


def test_parse_steps_empty():
    assert LLMClient._parse_steps("") == []


def test_parse_steps_prose_only():
    assert LLMClient._parse_steps("I could not generate a plan.") == []
