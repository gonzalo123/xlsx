"""Tests for prompt constants — sanity checks on template substitution."""

from modules.xlsx.prompts import SANDBOX_INPUT, SANDBOX_OUTPUT, SYSTEM_PROMPT, USER_PROMPT


def test_sandbox_constants():
    assert SANDBOX_INPUT == "input.xlsx"
    assert SANDBOX_OUTPUT == "enhanced.xlsx"


def test_system_prompt_substitution():
    assert SANDBOX_INPUT in SYSTEM_PROMPT
    assert SANDBOX_OUTPUT in SYSTEM_PROMPT


def test_user_prompt_substitution():
    assert SANDBOX_INPUT in USER_PROMPT
    assert SANDBOX_OUTPUT in USER_PROMPT


def test_system_prompt_has_critical_rules():
    assert "FORBIDDEN" in SYSTEM_PROMPT
    assert "IFERROR" in SYSTEM_PROMPT


def test_user_prompt_has_sheet_structure():
    assert "Dashboard" in USER_PROMPT
    assert "Data" in USER_PROMPT
    assert "Summary" in USER_PROMPT
