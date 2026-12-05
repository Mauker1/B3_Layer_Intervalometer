# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The U1 boot script, run for real: started, not started twice, stopped.

Only where a `start-stop-daemon` and `/proc` exist (Linux; the U1 has BusyBox's). A word with
quotes and a dollar sign in it must reach the service as written: the first version of this
script put the command inside a double-quoted string, where such a word breaks the line.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from boot_files import U1_BOOT_TEMPLATE, filled_template

SERVICE_WORDS = [
    sys.executable,
    "-u",
    "-c",
    "import time; print(\"a 'quoted' $WORD\"); time.sleep(30)",
]
SETTLE_SECONDS = 0.5

pytestmark = pytest.mark.skipif(
    shutil.which("start-stop-daemon") is None or not Path("/proc").is_dir(),
    reason="needs start-stop-daemon and /proc, as on the printer",
)


def boot_script(work_dir: Path) -> Path:
    script = work_dir / "S95layer-intervalometer"
    script.write_text(
        filled_template(
            U1_BOOT_TEMPLATE,
            {
                "PID_FILE": str(work_dir / "service.pid"),
                "LOG_FILE": str(work_dir / "service.log"),
                "SERVICE_WORDS": shlex.join(SERVICE_WORDS),
            },
        )
    )
    script.chmod(0o755)
    return script


def running_words(pid_file: Path) -> list[str]:
    command_line = Path(f"/proc/{pid_file.read_text().strip()}/cmdline").read_bytes()
    return command_line.decode().rstrip("\0").split("\0")


def test_the_service_runs_as_written_once_and_stops(tmp_path: Path) -> None:
    script = boot_script(tmp_path)
    pid_file = tmp_path / "service.pid"
    try:
        subprocess.run([str(script), "start"], check=True, timeout=10)
        time.sleep(SETTLE_SECONDS)
        first_pid = pid_file.read_text()
        subprocess.run([str(script), "start"], check=True, timeout=10)

        assert running_words(pid_file) == SERVICE_WORDS
        assert pid_file.read_text() == first_pid
    finally:
        subprocess.run([str(script), "stop"], check=True, timeout=10)

    time.sleep(SETTLE_SECONDS)
    assert not pid_file.exists()
    assert not Path(f"/proc/{first_pid.strip()}").exists()
    assert "a 'quoted' $WORD" in (tmp_path / "service.log").read_text()
