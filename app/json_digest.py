#!/usr/bin/env python3
"""Bounded, read-only JSON diagnostic summariser for ForzaPort."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

def short(value, limit=100):
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    value = str(value).replace("\n", " ")
    return value if len(value) <= limit else value[:limit - 3] + "..."

def summarise(data):
    lines = []

    if isinstance(data, dict):
        # ModelProbe geometry verification reports
        if "checkedCorners" in data and "meshes" in data:
            lines.append("TYPE: Geometry verification")
            for key in ("status", "checkedCorners",
                        "maximumPositionErrorMetres"):
                lines.append(f"{key}: {data.get(key)}")

            meshes = data.get("meshes", [])
            lines.append(f"meshCount: {len(meshes)}")

            failed = [
                m for m in meshes
                if m.get("indexMismatches", 0)
                or m.get("maximumPositionErrorMetres", 0)
            ]
            lines.append(f"problemMeshes: {len(failed)}")
            for m in failed[:8]:
                lines.append(
                    f"  mesh {m.get('mesh')}: "
                    f"{short(m.get('name'))}, "
                    f"error={m.get('maximumPositionErrorMetres')}"
                )
            return lines

        # Conversion feature coverage reports
        if "features" in data and "complete" in data:
            lines.append("TYPE: Conversion coverage")
            lines.append(f"overall: {data.get('status')}")
            lines.append(f"complete: {data.get('complete')}")

            features = data.get("features", {})
            counts = Counter(
                str(v.get("status", "UNKNOWN"))
                for v in features.values()
                if isinstance(v, dict)
            )
            lines.append("statusCounts: " + short(dict(counts)))

            for name, info in features.items():
                if isinstance(info, dict):
                    lines.append(
                        f"{name}: {info.get('status', 'UNKNOWN')}"
                    )
            return lines

        # ForzaPort port planning reports
        if "conversions" in data and "source" in data:
            lines.append("TYPE: Port plan")
            source = data.get("source", {})
            lines.append(
                "source: " + str(source.get("mediaName", "?"))
            )
            lines.append(f"status: {data.get('status')}")
            lines.append(
                f"sourceParts: {data.get('parts', {}).get('count', '?')}"
            )

            for name, info in data.get("features", {}).items():
                if isinstance(info, dict):
                    lines.append(
                        f"{name}: {info.get('status', 'UNKNOWN')}"
                    )

            conversions = data.get("conversions", {})
            for name, rows in conversions.items():
                lines.append(
                    f"conversion.{name}: "
                    f"{len(rows) if isinstance(rows, list) else '?'} rows"
                )

            upgrades = data.get("upgrades", [])
            statuses = Counter(
                str(u.get("status", "UNKNOWN"))
                for u in upgrades if isinstance(u, dict)
            )
            lines.append("upgradeStatuses: " + short(dict(statuses)))

            # Small, relevant subset of assembly details
            for key, value in data.items():
                if "rigid" in key.lower() and isinstance(value, dict):
                    for field in (
                        "removedDonorExteriorModels",
                        "limitations",
                        "status",
                    ):
                        if field in value:
                            lines.append(
                                f"{key}.{field}: {short(value[field])}"
                            )
            return lines

        # Generic JSON summaries
        lines.append("TYPE: Generic JSON object")
        lines.append(f"topLevelKeys: {len(data)}")

        for key, value in data.items():
            if isinstance(value, list):
                lines.append(f"{key}: list[{len(value)}]")
            elif isinstance(value, dict):
                lines.append(f"{key}: object[{len(value)} keys]")
            else:
                lines.append(f"{key}: {short(value)}")

        return lines

    if isinstance(data, list):
        return [
            "TYPE: Generic JSON array",
            f"items: {len(data)}",
            "itemTypes: " +
            short(dict(Counter(type(x).__name__ for x in data)))
        ]

    return ["TYPE: Scalar", f"value: {short(data)}"]

def main():
    parser = argparse.ArgumentParser(
        description="Print compact summaries of JSON reports."
    )
    parser.add_argument("paths", nargs="+", help="JSON report paths")
    parser.add_argument(
        "--max-lines", type=int, default=40,
        help="Maximum lines per report (default: 40)"
    )
    args = parser.parse_args()

    if not 1 <= args.max_lines <= 500:
        parser.error("--max-lines must be between 1 and 500")

    failed = False

    for filename in args.paths:
        path = Path(filename)
        print(f"\n=== {path.name} ===")
        try:
            with path.open("r", encoding="utf-8-sig") as file:
                data = json.load(file)

            lines = summarise(data)
            for line in lines[:args.max_lines]:
                print(line)

            omitted = len(lines) - args.max_lines
            if omitted > 0:
                print(f"... {omitted} summary lines omitted")

        except (OSError, ValueError, TypeError) as exc:
            print(f"ERROR: {short(exc)}")
            failed = True

    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())