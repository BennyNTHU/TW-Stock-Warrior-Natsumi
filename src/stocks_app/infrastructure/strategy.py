"""
#=============================================================================
#  TW Stocks Desktop App strategy.py - visual-rule compiler and evaluator.
#
#  Purpose
#  -------
#    - Validate UI-built rule trees and compile them into safe AST objects.
#    - Provide deterministic buy and sell signal evaluation for backtests.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Strategy builder backend for the desktop refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - Dynamic code execution is intentionally forbidden in this module.
#=============================================================================
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import pandas as pd

from stocks_app.domain.constants import BUY, HOLD, SELL
from stocks_app.domain.contracts import StrategyCompiler
from stocks_app.domain.exceptions import StrategyValidationError
from stocks_app.domain.models import CompiledStrategy, ConditionNode, GroupNode, Operand


class RuleTreeCompiler(StrategyCompiler):
    """Validate and compile visual strategy trees into executable AST nodes."""

    SUPPORTED_OPERATORS = {">", ">=", "<", "<=", "==", "!=", "cross_above", "cross_below"}

    def compile(self, rule_tree: dict) -> CompiledStrategy:
        """Compile a rule tree into a `CompiledStrategy`.

        Args:
            rule_tree: Visual strategy tree from the UI or tests.

        Returns:
            A compiled strategy wrapper.
        """

        if not isinstance(rule_tree, dict) or "buy" not in rule_tree or "sell" not in rule_tree:
            raise StrategyValidationError("A strategy tree must contain both 'buy' and 'sell' roots.")
        buy = self._compile_group(rule_tree["buy"])
        sell = self._compile_group(rule_tree["sell"])
        return CompiledStrategy(buy=buy, sell=sell, source_tree=rule_tree)

    def evaluate(self, strategy: CompiledStrategy, frame: pd.DataFrame, index: int) -> int:
        """Evaluate a compiled strategy at one row position.

        Args:
            strategy: Compiled strategy wrapper.
            frame: Indicator-enriched market-data frame.
            index: Zero-based row position.

        Returns:
            Trading decision integer using the shared BUY, SELL, and HOLD constants.
        """

        if self._evaluate_group(strategy.buy, frame, index):
            return BUY
        if self._evaluate_group(strategy.sell, frame, index):
            return SELL
        return HOLD

    def _compile_group(self, node: dict[str, Any]) -> GroupNode:
        """Compile a group dictionary into a `GroupNode`."""

        if node.get("type") != "group":
            raise StrategyValidationError("Strategy roots and nested groups must have type 'group'.")
        logic = str(node.get("logic", "AND")).upper()
        if logic not in {"AND", "OR"}:
            raise StrategyValidationError("Group logic must be 'AND' or 'OR'.")
        children_payload = node.get("children", [])
        if not isinstance(children_payload, list):
            raise StrategyValidationError("Group children must be a list.")
        children: list[GroupNode | ConditionNode] = []
        for child in children_payload:
            if child.get("type") == "group":
                children.append(self._compile_group(child))
            elif child.get("type") == "condition":
                children.append(self._compile_condition(child))
            else:
                raise StrategyValidationError("Group children must be 'group' or 'condition'.")
        return GroupNode(logic=logic, children=tuple(children))

    def _compile_condition(self, node: dict[str, Any]) -> ConditionNode:
        """Compile a condition dictionary into a `ConditionNode`."""

        operator = node.get("operator")
        if operator not in self.SUPPORTED_OPERATORS:
            raise StrategyValidationError(f"Unsupported operator: {operator}")
        left = node.get("left")
        if not isinstance(left, str) or not left.strip():
            raise StrategyValidationError("Condition 'left' must be a non-empty field name.")
        right_payload = node.get("right", {})
        if not isinstance(right_payload, dict) or right_payload.get("kind") not in {"literal", "field"}:
            raise StrategyValidationError("Condition 'right' must be an operand dictionary.")
        operand = Operand(kind=right_payload["kind"], value=right_payload.get("value"))
        return ConditionNode(left=left, operator=operator, right=operand)

    def _evaluate_group(self, node: GroupNode, frame: pd.DataFrame, index: int) -> bool:
        """Evaluate a group node on a market-data frame."""

        if not node.children:
            return False
        values = [self._evaluate_node(child, frame, index) for child in node.children]
        return all(values) if node.logic == "AND" else any(values)

    def _evaluate_node(self, node: GroupNode | ConditionNode, frame: pd.DataFrame, index: int) -> bool:
        """Evaluate a group or condition node."""

        if isinstance(node, GroupNode):
            return self._evaluate_group(node, frame, index)
        return self._evaluate_condition(node, frame, index)

    def _evaluate_condition(self, node: ConditionNode, frame: pd.DataFrame, index: int) -> bool:
        """Evaluate a single condition against the frame at a row index."""

        if node.left not in frame.columns:
            return False
        current = frame.iloc[index][node.left]
        right_value = self._resolve_operand(node.right, frame, index)
        if pd.isna(current) or pd.isna(right_value):
            return False
        if node.operator == ">":
            return bool(current > right_value)
        if node.operator == ">=":
            return bool(current >= right_value)
        if node.operator == "<":
            return bool(current < right_value)
        if node.operator == "<=":
            return bool(current <= right_value)
        if node.operator == "==":
            return bool(current == right_value)
        if node.operator == "!=":
            return bool(current != right_value)
        if index == 0:
            return False
        previous = frame.iloc[index - 1][node.left]
        previous_right = self._resolve_operand(node.right, frame, index - 1)
        if pd.isna(previous) or pd.isna(previous_right):
            return False
        if node.operator == "cross_above":
            return bool(previous <= previous_right and current > right_value)
        if node.operator == "cross_below":
            return bool(previous >= previous_right and current < right_value)
        raise StrategyValidationError(f"Unsupported operator during evaluation: {node.operator}")

    def _resolve_operand(self, operand: Operand, frame: pd.DataFrame, index: int) -> Any:
        """Resolve an operand value against the frame."""

        if operand.kind == "field":
            if operand.value not in frame.columns:
                return pd.NA
            return frame.iloc[index][str(operand.value)]
        return operand.value

    def serialize(self, strategy: CompiledStrategy) -> dict[str, Any]:
        """Serialize a compiled strategy back into a dictionary.

        Args:
            strategy: Compiled strategy to serialize.

        Returns:
            A dictionary payload suitable for persistence or debugging.
        """

        return {
            "buy": self._serialize_group(strategy.buy),
            "sell": self._serialize_group(strategy.sell),
        }

    def _serialize_group(self, node: GroupNode) -> dict[str, Any]:
        """Serialize a group node into a dictionary."""

        children: list[dict[str, Any]] = []
        for child in node.children:
            if isinstance(child, GroupNode):
                children.append(self._serialize_group(child))
            else:
                children.append(
                    {
                        "type": "condition",
                        "left": child.left,
                        "operator": child.operator,
                        "right": asdict(child.right),
                    }
                )
        return {"type": "group", "logic": node.logic, "children": children}
