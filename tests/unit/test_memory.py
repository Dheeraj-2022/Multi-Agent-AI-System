"""Unit tests for the Memory Module."""

import pytest
from src.memory.memory_module import MemoryModule


class TestShortTermMemory:
    def test_add_and_retrieve(self, memory: MemoryModule):
        memory.add("s1", "user", "Hello")
        memory.add("s1", "agent", "Hi there")
        entries = memory.get_context("s1")
        assert len(entries) == 2
        assert entries[0].content == "Hello"
        assert entries[1].role == "agent"

    def test_last_n(self, memory: MemoryModule):
        for i in range(10):
            memory.add("s1", "user", f"msg-{i}")
        recent = memory.get_context("s1", last_n=3)
        assert len(recent) == 3
        assert recent[0].content == "msg-7"

    def test_eviction(self):
        mem = MemoryModule(max_short_term=5)
        for i in range(10):
            mem.add("s1", "user", f"msg-{i}")
        ctx = mem.get_context("s1")
        assert len(ctx) == 5
        assert ctx[0].content == "msg-5"

    def test_clear(self, memory: MemoryModule):
        memory.add("s1", "user", "data")
        memory.clear_session("s1")
        assert memory.get_context("s1") == []

    def test_as_messages(self, memory: MemoryModule):
        memory.add("s1", "user", "Q")
        memory.add("s1", "assistant", "A")
        msgs = memory.get_context_as_messages("s1")
        assert msgs == [
            {"role": "user", "content": "Q"},
            {"role": "assistant", "content": "A"},
        ]

    def test_summarise(self, memory: MemoryModule):
        memory.add("s1", "user", "Hello world")
        summary = memory.summarise_context("s1", max_chars=5000)
        assert "Hello world" in summary

    def test_isolation(self, memory: MemoryModule):
        memory.add("s1", "user", "s1 message")
        memory.add("s2", "user", "s2 message")
        assert len(memory.get_context("s1")) == 1
        assert len(memory.get_context("s2")) == 1
