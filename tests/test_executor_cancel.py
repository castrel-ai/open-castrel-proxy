"""Command cancellation terminates the whole process group."""

import asyncio
import os
import shlex
import subprocess
import sys

import pytest

from castrel_proxy.core.executor import CommandExecutor


def _delayed_touch(marker):
    """Portable shell command: wait 1s, then create the marker file."""
    code = "import os, pathlib, time; time.sleep(1); pathlib.Path(os.environ['CASTREL_TEST_MARKER']).touch()"
    args = [sys.executable, "-c", code]
    if os.name == "nt":
        return subprocess.list2cmdline(args)
    return shlex.join(args)


@pytest.mark.asyncio
async def test_cancel_kills_a_running_command(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    marker = tmp_path / "survived"
    monkeypatch.setenv("CASTREL_TEST_MARKER", str(marker))
    executor = CommandExecutor(session_id="cancel-test", working_dir=str(tmp_path), timeout=30)

    task = asyncio.create_task(executor.execute(_delayed_touch(marker)))
    await asyncio.sleep(0.2)
    assert executor.cancel() is True

    result = await asyncio.wait_for(task, timeout=5)
    assert result.exit_code != 0
    await asyncio.sleep(1.2)
    assert not marker.exists()


@pytest.mark.asyncio
async def test_cancel_before_start_stops_the_command(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    marker = tmp_path / "survived"
    monkeypatch.setenv("CASTREL_TEST_MARKER", str(marker))
    executor = CommandExecutor(session_id="cancel-early", working_dir=str(tmp_path), timeout=30)
    assert executor.cancel() is False

    result = await asyncio.wait_for(executor.execute(_delayed_touch(marker)), timeout=5)
    assert result.exit_code != 0
    await asyncio.sleep(1.2)
    assert not marker.exists()
