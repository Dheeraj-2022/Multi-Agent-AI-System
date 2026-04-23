"""Evaluation framework – metrics & benchmarks for the multi-agent system."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List

from src.schemas import QueryResponse, ValidationVerdict


@dataclass
class EvaluationMetrics:
    """Aggregated quality metrics across multiple queries."""

    total_queries: int = 0
    successful_queries: int = 0
    failed_queries: int = 0
    total_latency_ms: float = 0.0
    avg_latency_ms: float = 0.0
    avg_validation_score: float = 0.0
    retry_rate: float = 0.0
    task_success_rate: float = 0.0
    per_query: List[Dict[str, Any]] = field(default_factory=list)


def evaluate_response(response: QueryResponse) -> Dict[str, Any]:
    """Evaluate a single query response and return per-query metrics."""
    validation_scores = [vr.score for vr in response.validation_results]
    avg_score = sum(validation_scores) / len(validation_scores) if validation_scores else 0.0

    total_tasks = len(response.execution_results)
    passed_tasks = sum(
        1
        for vr in response.validation_results
        if vr.verdict == ValidationVerdict.PASS
    )
    retried_tasks = sum(
        1
        for vr in response.validation_results
        if vr.should_retry
    )

    return {
        "session_id": response.session_id,
        "query": response.query,
        "success": response.answer != "" and "error" not in response.answer.lower(),
        "latency_ms": response.total_duration_ms,
        "avg_validation_score": round(avg_score, 3),
        "tasks_total": total_tasks,
        "tasks_passed": passed_tasks,
        "tasks_retried": retried_tasks,
        "answer_length": len(response.answer),
    }


def aggregate_metrics(per_query_results: List[Dict[str, Any]]) -> EvaluationMetrics:
    """Aggregate per-query results into overall metrics."""
    metrics = EvaluationMetrics()
    metrics.total_queries = len(per_query_results)

    if not per_query_results:
        return metrics

    metrics.successful_queries = sum(1 for r in per_query_results if r["success"])
    metrics.failed_queries = metrics.total_queries - metrics.successful_queries
    metrics.total_latency_ms = sum(r["latency_ms"] for r in per_query_results)
    metrics.avg_latency_ms = metrics.total_latency_ms / metrics.total_queries

    scores = [r["avg_validation_score"] for r in per_query_results if r["avg_validation_score"] > 0]
    metrics.avg_validation_score = sum(scores) / len(scores) if scores else 0.0

    total_tasks = sum(r["tasks_total"] for r in per_query_results)
    total_passed = sum(r["tasks_passed"] for r in per_query_results)
    total_retried = sum(r["tasks_retried"] for r in per_query_results)

    metrics.task_success_rate = total_passed / total_tasks if total_tasks else 0.0
    metrics.retry_rate = total_retried / total_tasks if total_tasks else 0.0
    metrics.per_query = per_query_results

    return metrics


def print_report(metrics: EvaluationMetrics) -> str:
    """Pretty-print an evaluation report."""
    lines = [
        "=" * 60,
        "  MULTI-AGENT SYSTEM – EVALUATION REPORT",
        "=" * 60,
        f"  Total queries:          {metrics.total_queries}",
        f"  Successful:             {metrics.successful_queries}",
        f"  Failed:                 {metrics.failed_queries}",
        f"  Avg latency:            {metrics.avg_latency_ms:.0f} ms",
        f"  Avg validation score:   {metrics.avg_validation_score:.3f}",
        f"  Task success rate:      {metrics.task_success_rate:.1%}",
        f"  Retry rate:             {metrics.retry_rate:.1%}",
        "=" * 60,
    ]
    report = "\n".join(lines)
    print(report)
    return report
