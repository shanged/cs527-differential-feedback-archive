"""Resolve a local SWE-bench pytest image tag to one immutable image ID."""

from __future__ import annotations

import json
import re
import subprocess

from .container_plan import inspect_local_image


_INSTANCE = re.compile(r"pytest-dev__pytest-[1-9][0-9]{0,9}\Z")
_IMAGE = re.compile(r"sha256:[0-9a-f]{64}\Z")


def discover_local_swt_image(instance_id: str) -> str:
    """Find one local pytest SWE-bench image; never authorize a tag itself."""
    if not isinstance(instance_id, str) or not _INSTANCE.fullmatch(instance_id):
        raise ValueError("unsupported pytest SWT instance for image discovery")
    number = instance_id.rsplit("-", 1)[1]
    repository = f"swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-{number}"
    result = subprocess.run(
        ["docker", "image", "ls", "--all", "--no-trunc", "--format", "{{json .}}"],
        capture_output=True, text=True, timeout=20, check=False)
    if result.returncode or len(result.stdout) > 2_000_000:
        raise ValueError("local Docker image inventory is unavailable or oversized")
    matches = set()
    for line in result.stdout.splitlines():
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("Docker image inventory is malformed")
        if row.get("Repository") == repository:
            image_id = row.get("ID")
            if not isinstance(image_id, str) or not _IMAGE.fullmatch(image_id):
                raise ValueError("matching Docker image has no complete sha256 ID")
            matches.add(image_id)
    if len(matches) != 1:
        raise ValueError(f"expected one local pinned image for {instance_id}; found {len(matches)}")
    image_id = matches.pop()
    if inspect_local_image(image_id).get("ok") is not True:
        raise ValueError("discovered image failed immutable ID or Linux inspection")
    return image_id
