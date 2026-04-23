"""Unit tests for the calculator tool."""

import pytest
from src.tools.calculator import calculator_tool


class TestCalculatorTool:
    @pytest.mark.asyncio
    async def test_basic_arithmetic(self):
        result = await calculator_tool("2 + 3")
        assert result["result"] == 5.0

    @pytest.mark.asyncio
    async def test_complex_expression(self):
        result = await calculator_tool("(10 + 5) * 2")
        assert result["result"] == 30.0

    @pytest.mark.asyncio
    async def test_power(self):
        result = await calculator_tool("2 ** 10")
        assert result["result"] == 1024.0

    @pytest.mark.asyncio
    async def test_invalid_expression(self):
        result = await calculator_tool("import os")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_division(self):
        result = await calculator_tool("100 / 4")
        assert result["result"] == 25.0
