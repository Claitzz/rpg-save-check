#!/usr/bin/env python3
"""Validate a generic RPG save and its ordered delta chain without editing it."""
import argparse
import json
from pathlib import Path
import sys


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def load(path):
    document = json.loads(path.read_text(encoding="utf-8"),
                          object_pairs_hook=unique_object,
                          parse_constant=invalid_constant)
    if not isinstance(document, dict):
        raise ValueError("document must be an object")
    version = document.get("version")
    if type(version) is not int or version != 1:
        raise ValueError("version must be 1")
    campaign = document.get("campaign")
    if not isinstance(campaign, str) or not campaign.strip():
        raise ValueError("campaign must be a non-empty string")
    return document


def number(record, key, minimum):
    value = record.get(key)
    if type(value) is not int or value < minimum:
        raise ValueError(f"{key} must be an integer >= {minimum}")
    return value


def expected(field, actual, target):
    if actual != target:
        raise ValueError(f"expected {field} {target}, got {actual}")


def point(record):
    if not isinstance(record, dict):
        raise ValueError("scene record must be an object")
    return number(record, "scene", 1), number(record, "revision", 0)


def check_paths(save, deltas):
    path = save
    try:
        base = load(path)
        history = base.get("history")
        if not isinstance(history, list) or not history:
            raise ValueError("history must be a non-empty list")
        seen_scenes, seen_revisions = set(), set()
        previous = None

        def advance(record, parent=None, is_delta=False):
            nonlocal previous
            scene, rev = point(record)
            if scene in seen_scenes:
                raise ValueError(f"duplicate scene {scene}")
            if rev in seen_revisions:
                raise ValueError(f"duplicate revision {rev}")
            if previous is not None:
                if is_delta:
                    expected("base_revision", parent, previous[1])
                expected("scene", scene, previous[0] + 1)
                expected("revision", rev, previous[1] + 1)
            seen_scenes.add(scene)
            seen_revisions.add(rev)
            previous = (scene, rev)

        for index, record in enumerate(history, 1):
            try:
                advance(record)
            except ValueError as exc:
                raise ValueError(f"history[{index - 1}]: {exc}") from exc
        for path in deltas:
            doc = load(path)
            if doc["campaign"] != base["campaign"]:
                raise ValueError("campaign mismatch")
            parent = number(doc, "base_revision", 0)
            advance(doc, parent=parent, is_delta=True)
        return base["campaign"], *previous, len(history)
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path, help="base JSON save")
    parser.add_argument("deltas", type=Path, nargs="*", help="JSON deltas, oldest first")
    args = parser.parse_args(argv)
    try:
        campaign, scene, revision, count = check_paths(args.save, args.deltas)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"OK: {campaign!r}, scene {scene} / REV {revision} "
          f"({count} base record(s), {len(args.deltas)} delta(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
