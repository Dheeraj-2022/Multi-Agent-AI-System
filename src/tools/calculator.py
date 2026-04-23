"""Calculator tool – safe math expression evaluator for the Executor."""

from __future__ import annotations

import ast
import math
import operator
from typing import Any, Dict

from src.logging_config import get_logger

logger = get_logger(__name__)

# Allowed binary / unary operators for safe eval.
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
    ast.USub: operator.neg,
}


def _safe_eval(node: ast.AST) -> float:
    """Recursively evaluate an AST node using only safe operations."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError(f"Unsupported expression node: {ast.dump(node)}")


async def calculator_tool(expression: str) -> Dict[str, Any]:
    """Safely evaluate a math expression and return the result.

    Parameters
    ----------
    expression : str
        A mathematical expression like ``"2 * (3 + 4) ** 2"``.

    Returns
    -------
    dict with keys ``result`` (float) and ``expression`` (str).
    """
    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval(tree.body)
        logger.info("calculator_ok", expression=expression, result=result)
        return {"result": result, "expression": expression}
    except Exception as exc:
        logger.error("calculator_error", expression=expression, error=str(exc))
        return {"error": str(exc), "expression": expression}
