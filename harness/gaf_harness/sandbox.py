"""Runs a script in a locked-down Docker container."""

import subprocess
import uuid

IMAGE = "python:3.13-slim"


class SandboxNotAvailable(Exception):
    """Docker cannot be used here, so the drill cannot be run."""


def _docker(args, **options):
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, encoding="utf-8",
        errors="replace", **options,
    )


def run_in_docker(script):
    """Returns what the script printed. The script goes in through stdin,
    so no folder from this computer is shared with the container."""
    try:
        if _docker(["info"], timeout=30).returncode != 0:
            raise SandboxNotAvailable("Docker is not running")
        if _docker(["image", "inspect", IMAGE], timeout=30).returncode != 0:
            raise SandboxNotAvailable(f"image missing, run: docker pull {IMAGE}")
    except FileNotFoundError:
        raise SandboxNotAvailable("Docker is not installed here") from None
    except subprocess.TimeoutExpired:
        raise SandboxNotAvailable("Docker did not answer") from None

    name = f"gaf-sandbox-{uuid.uuid4().hex[:12]}"
    command = [
        "run", "--rm", "-i", "--name", name,
        "--network", "none",  # no network
        "--read-only",  # cannot write to the disk
        "--user", "65534:65534",  # not an administrator
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "256m", "--pids-limit", "64",
        IMAGE, "python", "-",
    ]
    try:
        done = _docker(command, input=script, timeout=60)
    except subprocess.TimeoutExpired:
        _docker(["kill", name], timeout=30)
        raise SandboxNotAvailable("the container took too long") from None
    if done.returncode == 125:  # Docker itself failed, not the script
        raise SandboxNotAvailable(f"Docker could not start the container: {done.stderr.strip()[:200]}")
    return done.stdout
