"""
#=============================================================================
#  TW Stocks Desktop App test_strategy_compiler.py - strategy compiler tests.
#
#  Purpose
#  -------
#    - Verify rule-tree validation and condition evaluation behavior.
#    - Protect the safe AST compiler used by the backtest UI.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Unit tests for the rule-tree compiler.
#
#  Notes for Future Developers
#  ---------------------------
#    - Favor compact trees that assert one behavior at a time.
#=============================================================================
"""

from __future__ import annotations

import pandas as pd
import pytest

from stocks_app.domain.constants import BUY, HOLD
from stocks_app.domain.exceptions import StrategyValidationError
from stocks_app.infrastructure.strategy import RuleTreeCompiler


def test_strategy_compiler_evaluates_simple_buy_rule() -> None:
    """Ensure a simple literal comparison can trigger a buy signal."""

    compiler = RuleTreeCompiler()
    strategy = compiler.compile(
        {
            "buy": {
                "type": "group",
                "logic": "AND",
                "children": [
                    {"type": "condition", "left": "macd", "operator": ">", "right": {"kind": "literal", "value": 0}},
                ],
            },
            "sell": {"type": "group", "logic": "AND", "children": []},
        }
    )
    frame = pd.DataFrame({"macd": [-1.0, 0.5]})
    assert compiler.evaluate(strategy, frame, 1) == BUY
    assert compiler.evaluate(strategy, frame, 0) == HOLD


def test_strategy_compiler_rejects_invalid_operator() -> None:
    """Ensure invalid comparators are rejected during compilation."""

    compiler = RuleTreeCompiler()
    with pytest.raises(StrategyValidationError):
        compiler.compile(
            {
                "buy": {
                    "type": "group",
                    "logic": "AND",
                    "children": [
                        {"type": "condition", "left": "macd", "operator": "bad_op", "right": {"kind": "literal", "value": 0}},
                    ],
                },
                "sell": {"type": "group", "logic": "AND", "children": []},
            }
        )
