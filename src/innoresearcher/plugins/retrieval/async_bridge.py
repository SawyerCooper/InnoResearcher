"""Async bridge for bounded synchronous adapter work.

Polls a concurrent future from the event-loop thread so synchronous I/O does
not depend on cross-thread selector wakeups in restricted sandboxes.
"""

from __future__ import annotations

import asyncio
import contextvars
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
T = TypeVar("T")

_POLL_INTERVAL_SECONDS = 0.01
_BLOCKING_EXECUTOR = ThreadPoolExecutor(thread_name_prefix="innoresearcher-blocking")


async def wait_concurrent_future(future: Future[T]) -> T:
    """Await a concurrent future without ``asyncio.wrap_future`` wakeups."""
    try:
        while not future.done():
            await asyncio.sleep(_POLL_INTERVAL_SECONDS)
    except asyncio.CancelledError:
        future.cancel()
        raise
    return future.result()


async def run_sync(function: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> T:
    """Run a synchronous callable without blocking the active event loop."""
    context = contextvars.copy_context()
    call = partial(function, *args, **kwargs)
    future = _BLOCKING_EXECUTOR.submit(context.run, call)
    return await wait_concurrent_future(future)


__all__ = ["run_sync", "wait_concurrent_future"]
