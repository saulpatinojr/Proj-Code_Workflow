"""Turns Code Workflow's hooks on or off in Claude Code's user settings, when the user asks.

settings.json belongs to the user, so it is not recorded in generated.json. Only handlers whose command names this
pack's hook script are ever added or removed; every other setting and hook is kept. A file that cannot be read as
JSON is reported and left alone.
"""
from __future__ import annotations

import copy
import json
import os
import shutil
from pathlib import Path

BACKUP_SUFFIX = ".backup-code-workflow"


def _ours(handler, script: str) -> bool:
    return isinstance(handler, dict) and f'"{script}"' in str(handler.get("command", ""))


def _without_ours(groups: list, script: str) -> list:
    kept = []
    for group in groups:
        handlers = group.get("hooks") if isinstance(group, dict) else None
        if not isinstance(handlers, list) or not any(_ours(h, script) for h in handlers):
            kept.append(group)
            continue
        others = [h for h in handlers if not _ours(h, script)]
        if others:
            kept.append(dict(group, hooks=others))
    return kept


def _merge(data: dict, wanted: dict, script: str) -> dict:
    """data with exactly the wanted groups as this pack's hooks; an empty wanted removes them."""
    result = copy.deepcopy(data)
    hooks = result.get("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError('"hooks" is not an object')
    for event in list(hooks) + [e for e in wanted if e not in hooks]:
        groups = hooks.get(event, [])
        if not isinstance(groups, list):
            raise ValueError(f'"hooks.{event}" is not a list')
        ours = wanted.get(event, [])
        if ours and all(group in groups for group in ours):
            continue
        kept = _without_ours(groups, script) + ours
        if kept:
            hooks[event] = kept
        elif groups:
            del hooks[event]
    if hooks:
        result["hooks"] = hooks
    elif data.get("hooks"):
        del result["hooks"]
    return result


def set_hooks(settings: Path, wanted: dict, script: str, dry_run: bool) -> tuple:
    """(ok, message). wanted is the "hooks" object to turn on, or {} to turn this pack's hooks off."""
    target = settings.resolve()  # keep a linked settings.json linked
    try:
        raw = target.read_bytes() if target.exists() else b""
        data = json.loads(raw.decode("utf-8-sig")) if raw.strip() else {}
        if not isinstance(data, dict):
            raise ValueError("the file is not a JSON object")
        merged = _merge(data, wanted, script)
    except (OSError, ValueError) as error:
        return False, f"CONFLICT  {settings.as_posix()}: {error}; hooks were not changed"
    state = "on" if wanted else "off"
    if merged == data:
        return True, f"Hooks: already {state} in {settings.as_posix()}"
    if dry_run:
        return True, f"Hooks: would be turned {state} in {settings.as_posix()}"
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.with_name(target.name + BACKUP_SUFFIX)
    if raw and not backup.exists():
        shutil.copy2(target, backup)
    text = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    if b"\r\n" in raw:
        text = text.replace("\n", "\r\n")
    temporary = target.with_name(target.name + ".tmp-code-workflow")
    temporary.write_bytes(text.encode("utf-8"))
    if raw:
        shutil.copymode(target, temporary)
    os.replace(temporary, target)
    return True, f"Hooks: turned {state} in {settings.as_posix()}"
