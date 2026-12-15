#!/usr/bin/env python3
"""Cross-check two synthetic asset inventories by ID."""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

ID_HEADERS = {"asset_id", "inventory_id"}
FIELDS = ("asset_id", "result", "registry_hostname", "observed_hostname", "registry_rows", "observed_rows", "next_step")
NEXT = {
    "match": "",
    "hostname_difference": "Verify the device name before correcting either inventory.",
    "registry_only": "Check whether the device was omitted from the observed inventory.",
    "observed_only": "Check whether the device is missing from the registry.",
    "duplicate_id": "Resolve duplicate IDs before comparing hostnames.",
}


def load_inventory(path):
    """Return one list per ID so duplicate rows are never overwritten."""
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        raw = next(reader, [])
        headers = [value.strip().lower() for value in raw]
        id_columns = [i for i, header in enumerate(headers) if header in ID_HEADERS]
        if len(id_columns) != 1 or headers.count("hostname") != 1:
            raise ValueError(f"{path}: expected exactly one asset_id or inventory_id column and one hostname column")
        id_col, host_col = id_columns[0], headers.index("hostname")
        rows = {}
        for row in reader:
            if not row:
                continue
            if len(row) != len(headers):
                raise ValueError(f"{path}:{reader.line_num}: unexpected number of columns")
            asset_id, hostname = row[id_col].strip().upper(), row[host_col].strip()
            if not asset_id or not hostname:
                raise ValueError(f"{path}:{reader.line_num}: ID and hostname must not be blank")
            rows.setdefault(asset_id, []).append(hostname)
    return rows


def reconcile(registry, observed):
    """Return exactly one result per distinct ID, in sorted order."""
    findings = []
    for asset_id in sorted(registry.keys() | observed.keys()):
        left, right = registry.get(asset_id, []), observed.get(asset_id, [])
        if len(left) > 1 or len(right) > 1:
            result = "duplicate_id"
        elif not right:
            result = "registry_only"
        elif not left:
            result = "observed_only"
        elif left[0].casefold() != right[0].casefold():
            result = "hostname_difference"
        else:
            result = "match"
        findings.append(dict(zip(FIELDS, (
            asset_id, result, " | ".join(left), " | ".join(right),
            len(left), len(right), NEXT[result],
        ))))
    return findings


def write_report(path, findings):
    with Path(path).open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        for row in findings:
            safe = {
                key: "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value
                for key, value in row.items()
            }
            writer.writerow(safe)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument("observed", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("reporte.csv"))
    args = parser.parse_args(argv)
    try:
        if args.output.resolve() in {args.registry.resolve(), args.observed.resolve()} or (
            args.output.exists() and any(source.exists() and args.output.samefile(source) for source in (args.registry, args.observed))
        ):
            raise ValueError("output must not overwrite either input CSV")
        findings = reconcile(load_inventory(args.registry), load_inventory(args.observed))
        write_report(args.output, findings)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    counts = Counter(row["result"] for row in findings)
    print(f"{counts['match']} coincide(n) · {len(findings) - counts['match']} por revisar")
    print(f"Reporte: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
