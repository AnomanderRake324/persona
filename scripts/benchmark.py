"""Repeatable in-process ASGI and database workload for a disposable database."""

import argparse
import json
import platform
import tracemalloc
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from time import perf_counter
from uuid import uuid4

import numpy as np
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.config import Settings
from app.main import create_app
from app.psychometrics.instrument import registry
from app.psychometrics.scoring import score


def summarize(values):
    return {
        "n": len(values),
        "p50_ms": round(float(np.median(values)), 3),
        "p95_ms": round(float(np.quantile(values, 0.95)), 3),
        "max_ms": round(max(values), 3),
    }


def measure(fn, n):
    times = []
    for _ in range(n):
        start = perf_counter()
        fn()
        times.append((perf_counter() - start) * 1000)
    return summarize(times)


def run(workers, workload, count):
    settings = Settings.from_env()
    command.upgrade(Config("alembic.ini"), "head")
    app = create_app(settings)
    prefix = "/api/v1"
    bank = registry()[("ipip-neo-120", "1.0.0")][0]
    values = [(item.id, 3) for item in bank.items]
    answers = [{"item_id": key, "value": value} for key, value in values]
    scoring = measure(lambda: score(bank, values), count)
    queries = Counter()
    query_lock = Lock()
    engine = app.state.engine

    @event.listens_for(engine, "before_cursor_execute")
    def record(_, __, statement, *args):
        with query_lock:
            queries[statement.split(maxsplit=1)[0].upper()] += 1

    def request(client, verb, route, expected, **kwargs):
        res = client.request(verb, prefix + route, **kwargs)
        if res.status_code != expected:
            raise RuntimeError(
                f"{verb} {route.rsplit('/', 1)[-1]}: expected {expected}, got {res.status_code}"
            )
        return res

    def create(client):
        key = str(uuid4())
        request(
            client,
            "POST",
            "/assessments",
            201,
            json={"id": key, "instrument": bank.instrument, "version": bank.version},
        )
        return "/assessments/" + key

    def finish(client, path):
        request(
            client,
            "PUT",
            path + "/answers",
            200,
            json={"revision": 0, "answers": answers},
        )
        request(client, "POST", path + "/finalize", 200)

    client = TestClient(app, headers={"Origin": settings.origin})
    request(client, "POST", "/session", 200)
    record_path = create(client)
    finish(client, record_path)
    reads = {}
    for name, route in [
        ("health", "/health"),
        ("result", record_path + "/result"),
        ("history", "/assessments"),
    ]:
        queries.clear()
        reads[name] = measure(lambda path=route: request(client, "GET", path, 200), count)
        reads[name]["statements_per_request"] = {k: v / count for k, v in queries.items()}

    def lifecycle(_):
        with TestClient(app, headers={"Origin": settings.origin}) as current:
            start = perf_counter()
            request(current, "POST", "/session", 200)
            path = create(current)
            finish(current, path)
            request(current, "GET", path + "/result", 200)
            request(current, "DELETE", "/profile", 204)
            return 1000 * (perf_counter() - start)

    queries.clear()
    started = perf_counter()
    with ThreadPoolExecutor(workers) as pool:
        latency = list(pool.map(lifecycle, range(workload)))
    elapsed = perf_counter() - started
    concurrent = {
        "workers": workers,
        "lifecycle_latency": summarize(latency),
        "lifecycles_per_second": round(workload / elapsed, 3),
        "statement_counts": dict(queries),
    }
    tracemalloc.start()
    try:
        finish_count = min(5, workload)
        for i in range(finish_count):
            lifecycle(i)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    request(client, "DELETE", "/profile", 204)
    engine.dispose()
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "database": engine.dialect.name,
        "score_120": scoring,
        "api_reads": reads,
        "concurrent": concurrent,
        "python_traced_peak_bytes": peak,
        "memory_lifecycles": finish_count,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workers", type=int, default=4)
    cli.add_argument("--workload", type=int, default=15)
    cli.add_argument("--iterations", type=int, default=80)
    options = cli.parse_args()
    if not 1 <= options.workers <= 10 or not 1 <= options.workload <= 30 or options.iterations < 1:
        cli.error("Choose workers 1..10, workload 1..30 and iterations >=1")
    print(json.dumps(run(options.workers, options.workload, options.iterations), indent=2))
