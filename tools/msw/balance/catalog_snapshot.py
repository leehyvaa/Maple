"""Content-addressed inputs and safe CSV overlays for offline balance analysis.

A snapshot is a separate project-shaped tree. The source tree is read twice;
concurrent changes invalidate the capture. No hardlinks, game writes, git changes,
database calls, credentials or recordings are involved.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Iterable

CATALOG_REL = Path("RootDesk/MyDesk/Data/Catalogs")
MANIFEST_NAME = "balance_manifest.json"
SCHEMA_VERSION = 1


class InputError(ValueError):
    """Invalid, stale, ambiguous or unsupported analysis input."""


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path) -> Any:
    def reject_constant(value: str) -> None:
        raise InputError(f"Non-finite JSON value: {value}")

    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise InputError(f"Duplicate JSON member: {key}")
            result[key] = value
        return result

    try:
        return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=reject_constant,
                          object_pairs_hook=unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InputError(f"Cannot read JSON {path.name}: {exc}") from exc


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _source_paths(root: Path) -> list[Path]:
    specifications = (
        ("RootDesk", {".mlua", ".csv"}),
        ("Environment", {".mlua"}),
        ("master", {".json"}),
        ("tools/msw", {".py", ".cjs", ".lua", ".json", ".csv", ".txt"}),
    )
    paths: list[Path] = []
    for folder, suffixes in specifications:
        base = root / folder
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            relative = path.relative_to(root)
            if "__pycache__" in relative.parts or relative.parts[:3] == ("tools", "msw", "balance"):
                continue
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise InputError(f"Source link outside the captured tree: {relative.as_posix()}")
            paths.append(path)
    return sorted(set(paths), key=lambda p: p.relative_to(root).as_posix())


def _manifest_hash(files: dict[str, dict[str, Any]]) -> str:
    return digest(canonical(files).encode("utf-8"))


def _safe_relative(value: str) -> Path:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise InputError("Expected a portable project-relative path")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or "." in path.parts:
        raise InputError("Path escapes the input tree")
    return path


def _csv_read(path: Path) -> tuple[list[str], list[dict[str, str]], list[tuple[int, int]]]:
    text = path.read_text(encoding="utf-8-sig")
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        headers = next(reader)
    except StopIteration as exc:
        raise InputError(f"Empty CSV: {path.name}") from exc
    if not headers or len(headers) != len(set(headers)) or any(not key for key in headers):
        raise InputError(f"Empty/duplicate CSV header: {path.name}")
    rows, lines = [], []
    previous = reader.line_num
    for values in reader:
        begin, end = previous + 1, reader.line_num
        previous = end
        if not values:
            continue
        if len(values) != len(headers):
            raise InputError(f"CSV width mismatch: {path.name}:{begin} ({len(values)} != {len(headers)})")
        rows.append(dict(zip(headers, values)))
        lines.append((begin, end))
    return headers, rows, lines


class CatalogSnapshot:
    def __init__(self, root: Path | str, *, verify: bool = True) -> None:
        self.root = Path(root).resolve()
        self.manifest = read_json(self.root / MANIFEST_NAME)
        if type(self.manifest.get("schema_version")) is not int or self.manifest["schema_version"] != SCHEMA_VERSION:
            raise InputError("Unsupported snapshot schema")
        self._cache: dict[str, tuple[list[str], list[dict[str, str]], list[tuple[int, int]]]] = {}
        if verify:
            self.verify()

    @classmethod
    def capture(cls, source_root: Path | str, destination: Path | str) -> "CatalogSnapshot":
        source, target = Path(source_root).resolve(), Path(destination).resolve()
        if target == source or source.is_relative_to(target):
            raise InputError("Snapshot destination cannot contain the source project")
        if target.is_relative_to(source) and not target.is_relative_to(source / "tools/msw/balance"):
            raise InputError("In-project snapshots belong under tools/msw/balance only")
        if target.exists() and any(target.iterdir()):
            raise InputError("Snapshot destination must be new or empty")
        target.mkdir(parents=True, exist_ok=True)
        before = _source_paths(source)
        if not any(p.name == "PlayerResourceRuleData.csv" for p in before):
            raise InputError("DungeonExplorers catalog not found at source root")
        files: dict[str, dict[str, Any]] = {}
        for path in before:
            relative = path.relative_to(source)
            raw = path.read_bytes()
            files[relative.as_posix()] = {"sha256": digest(raw), "bytes": len(raw)}
            output = target / relative
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(raw)
        after = _source_paths(source)
        if [p.relative_to(source) for p in before] != [p.relative_to(source) for p in after]:
            raise InputError("Source file list changed during capture; discard this incomplete snapshot")
        for path in after:
            relative = path.relative_to(source).as_posix()
            if digest(path.read_bytes()) != files[relative]["sha256"]:
                raise InputError(f"Source changed during capture: {relative}; capture again")
        manifest = {"schema_version": SCHEMA_VERSION, "snapshot_id": _manifest_hash(files),
                    "files": files, "kind": "BASELINE", "parent_snapshot_id": None,
                    "changes": [], "evidence": "IMMUTABLE_SOURCE_COPY_NOT_PUBLISHED_RUNTIME"}
        write_json(target / MANIFEST_NAME, manifest)
        return cls(target)

    @property
    def snapshot_id(self) -> str:
        return self.manifest["snapshot_id"]

    def verify(self) -> None:
        files = self.manifest.get("files")
        if not isinstance(files, dict) or _manifest_hash(files) != self.manifest.get("snapshot_id"):
            raise InputError("Snapshot manifest hash mismatch")
        for relative, info in files.items():
            path = self.root / _safe_relative(relative)
            if not path.resolve().is_relative_to(self.root) or path.is_symlink():
                raise InputError(f"Unsafe snapshot path: {relative}")
            try:
                raw = path.read_bytes()
            except OSError as exc:
                raise InputError(f"Missing snapshot input: {relative}") from exc
            if len(raw) != info["bytes"] or digest(raw) != info["sha256"]:
                raise InputError(f"Snapshot input modified: {relative}")

    def tables(self) -> list[str]:
        prefix = CATALOG_REL.as_posix() + "/"
        return sorted(Path(p).stem for p in self.manifest["files"]
                      if p.startswith(prefix) and p.endswith(".csv"))

    def _table(self, name: str) -> tuple[list[str], list[dict[str, str]], list[tuple[int, int]]]:
        name = name.removesuffix(".csv")
        if not re.fullmatch(r"[A-Za-z0-9_]+", name):
            raise InputError(f"Invalid catalog name: {name}")
        relative = (CATALOG_REL / f"{name}.csv").as_posix()
        if relative not in self.manifest["files"]:
            raise InputError(f"Catalog absent from snapshot: {name}")
        if name not in self._cache:
            self._cache[name] = _csv_read(self.root / relative)
        return self._cache[name]

    def rows(self, name: str) -> list[dict[str, str]]:
        return copy.deepcopy(self._table(name)[1])

    def headers(self, name: str) -> list[str]:
        return list(self._table(name)[0])

    def find_row(self, table: str, selector: dict[str, Any]) -> tuple[int, dict[str, str]]:
        if not isinstance(selector, dict) or not selector:
            raise InputError("A nonempty exact row selector is required")
        headers, rows, _ = self._table(table)
        if any(key not in headers for key in selector):
            raise InputError(f"Unknown selector column in {table}")
        selected = [(i, row) for i, row in enumerate(rows)
                    if all(row[key] == str(value) for key, value in selector.items())]
        if len(selected) != 1:
            raise InputError(f"Expected one row in {table}, found {len(selected)}")
        return selected[0][0], copy.deepcopy(selected[0][1])

    def value(self, table: str, row_key: str, key_value: Any, column: str) -> str:
        _, row = self.find_row(table, {row_key: key_value})
        if column not in row:
            raise InputError(f"Unknown column {table}.{column}")
        return row[column]

    def source(self, table: str, row_index: int, column: str | None = None) -> dict[str, Any]:
        _, rows, ranges = self._table(table)
        if row_index < 0 or row_index >= len(rows):
            raise InputError("Catalog row outside range")
        relative = (CATALOG_REL / f"{table.removesuffix('.csv')}.csv").as_posix()
        return {"path": relative, "line_start": ranges[row_index][0], "line_end": ranges[row_index][1],
                "column": column, "sha256": self.manifest["files"][relative]["sha256"],
                "snapshot_id": self.snapshot_id}

    def apply_overlay(self, overlay: dict[str, Any], destination: Path | str) -> "CatalogSnapshot":
        """Apply exact, numeric cell edits to a NEW snapshot, never the live catalogs."""
        if set(overlay) - {"schema_version", "base_snapshot_id", "intent", "changes"}:
            raise InputError("Unknown overlay field")
        if type(overlay.get("schema_version")) is not int or overlay["schema_version"] != 1 or overlay.get("base_snapshot_id") != self.snapshot_id:
            raise InputError("Overlay must name this exact baseline snapshot")
        changes = overlay.get("changes")
        if not isinstance(changes, list) or not changes or len(changes) > 200:
            raise InputError("Overlay needs 1..200 explicit changes")
        self.verify()
        edited: dict[str, tuple[list[str], list[dict[str, str]]]] = {}
        touched: set[tuple[str, int, str, str]] = set()
        change_log: list[dict[str, Any]] = []
        for change in changes:
            allowed = {"table", "selector", "column", "old_value", "new_value", "json_pointer", "rationale"}
            if not isinstance(change, dict) or set(change) - allowed:
                raise InputError("Unknown overlay change field")
            table, column = change.get("table", ""), change.get("column", "")
            if column.lower() in {"enabled", "sortorder", "gradeorder", "tierorder", "worldproductid", "makertestminimum"}:
                raise InputError("Activation/identity/test-balance changes are not balance numeric overlays")
            index, row = self.find_row(table, change.get("selector"))
            if column not in row or column in change["selector"]:
                raise InputError("Cannot change an absent column or row identity")
            if ("LOCKED" in row.get("ruleKind", "") or "SCHEMA" in row.get("ruleId", "")
                    or row.get("ruleId", "").endswith("_VERSION")):
                raise InputError("Schema and compatibility constants are not balance edits")
            if row.get("enabled") == "false" or row.get("dropEnabled") == "false":
                raise InputError("Disabled catalog rows need separate feature/compatibility review")
            if table == "BalanceTargetData":
                raise InputError("Changing an acceptance target cannot substitute for a balance change")
            pointer = change.get("json_pointer", "")
            key = (table, index, column, pointer)
            if key in touched:
                raise InputError("Duplicate overlay target")
            touched.add(key)
            if not change.get("rationale", "").strip():
                raise InputError("Each change requires a design rationale")
            if table not in edited:
                headers, original_rows, _ = self._table(table)
                edited[table] = (list(headers), copy.deepcopy(original_rows))
            work = edited[table][1][index]
            if pointer:
                try:
                    document = json.loads(work[column])
                except (TypeError, json.JSONDecodeError) as exc:
                    raise InputError("JSON pointer requires a valid JSON cell") from exc
                parent, leaf = _pointer_parent(document, pointer)
                old = parent[leaf]
            else:
                document, parent, leaf, old = None, None, None, work[column]
            if str(old) != str(change.get("old_value")):
                raise InputError(f"Stale old_value at {table}.{column}")
            new = change.get("new_value")
            _validate_numeric_edit(old, new, column, pointer)
            if column == "numberValue":
                for bound, comparator in (("minValue", lambda a, b: a < b), ("maxValue", lambda a, b: a > b)):
                    if row.get(bound) and comparator(new, float(row[bound])):
                        raise InputError(f"Numeric edit violates authored {bound}")
                if row.get("ruleId") in {"ENERGY_MAX", "ENERGY_RECHARGE_INTERVAL_MS", "ENERGY_COST_PER_EXPEDITION", "EXPEDITION_LEVEL_XP_STEP"} and new <= 0:
                    raise InputError("Energy and XP divisors must stay positive")
            if pointer:
                parent[leaf] = new
                work[column] = canonical(document)
            else:
                work[column] = str(new)
            change_log.append({**change, "source": self.source(table, index, column)})
        _validate_edited_tables(edited)
        target = Path(destination).resolve()
        if target == self.root or self.root.is_relative_to(target) or target.is_relative_to(self.root):
            raise InputError("Overlay output must be a separate snapshot")
        if target.exists() and any(target.iterdir()):
            raise InputError("Overlay destination must be new or empty")
        target.mkdir(parents=True, exist_ok=True)
        files: dict[str, dict[str, Any]] = {}
        for relative in self.manifest["files"]:
            path = Path(relative)
            table = path.stem
            if path.parent == CATALOG_REL and table in edited:
                headers, rows = edited[table]
                stream = io.StringIO(newline="")
                writer = csv.DictWriter(stream, fieldnames=headers, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
                raw = stream.getvalue().encode("utf-8-sig")
            else:
                raw = (self.root / path).read_bytes()
            output = target / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(raw)
            files[relative] = {"sha256": digest(raw), "bytes": len(raw)}
        manifest = {"schema_version": 1, "snapshot_id": _manifest_hash(files), "files": files,
                    "kind": "WHAT_IF_OVERLAY", "parent_snapshot_id": self.snapshot_id,
                    "intent": overlay.get("intent", ""), "changes": change_log,
                    "evidence": "ANALYSIS_ONLY_NOT_APPLIED_TO_GAME"}
        write_json(target / MANIFEST_NAME, manifest)
        result = CatalogSnapshot(target)
        self.verify()
        return result


def _pointer_parent(document: Any, pointer: str) -> tuple[Any, str | int]:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise InputError("JSON pointer must start with /")
    parts = [p.replace("~1", "/").replace("~0", "~") for p in pointer[1:].split("/")]
    parent = document
    for offset, token in enumerate(parts):
        if isinstance(parent, list):
            if not token.isdigit() or str(int(token)) != token or int(token) >= len(parent):
                raise InputError("JSON pointer array index is invalid")
            key: str | int = int(token)
        elif isinstance(parent, dict) and token in parent:
            key = token
        else:
            raise InputError("JSON pointer does not address an existing numeric member")
        if offset == len(parts) - 1:
            return parent, key
        parent = parent[key]
    raise InputError("JSON pointer is empty")


def _validate_numeric_edit(old: Any, new: Any, column: str, pointer: str) -> None:
    if isinstance(old, bool) or isinstance(new, bool) or not isinstance(new, (int, float)):
        raise InputError("Only explicit numeric balance values may change")
    try:
        old_number = float(old)
    except (ValueError, TypeError) as exc:
        raise InputError("Existing target is not numeric") from exc
    if not math.isfinite(old_number) or not math.isfinite(new) or abs(new) > 9007199254740991:
        raise InputError("Non-finite or unsafe numeric edit")
    continuous = any(word in (column + pointer).lower() for word in
                     ("multiplier", "ratio", "scale", "sec", "rate", "range", "cooldown"))
    if old_number.is_integer() and not continuous and not float(new).is_integer():
        raise InputError("An integer catalog value requires an integer replacement")
    semantic = (column + pointer).lower()
    if any(t in semantic for t in ("chancebp", "probabilitybp")) and not 0 <= new <= 10000:
        raise InputError("Probability in basis points must be 0..10000")
    if any(t in semantic for t in ("cost", "duration", "requiredexp", "quantity", "weight", "price")) and new < 0:
        raise InputError("Costs, durations, requirements and weights cannot be negative")


def _validate_edited_tables(edited: dict) -> None:
    for name, (_, rows) in edited.items():
        if name == "EngravingRuleData":
            total = sum(int(r["probabilityBp"]) for r in rows if r.get("enabled") != "false")
            if total != 10000:
                raise InputError("Engraving tier probabilities must still sum to 10000")
        if name == "SkillGradeRollData":
            totals: dict[str, int] = {}
            for row in rows:
                if row.get("enabled") != "false":
                    totals[row["promotion"]] = totals.get(row["promotion"], 0) + int(row["weight"])
            if any(total != 100 for total in totals.values()):
                raise InputError("Skill grade weights must sum to 100 in every promotion group")
        if name == "MonsterDropData":
            if any(int(r["minQuantity"]) > int(r["maxQuantity"]) for r in rows):
                raise InputError("Monster drop minQuantity cannot exceed maxQuantity")
        if name == "PlayerResourceRuleData":
            values = {r["ruleId"]: float(r["numberValue"]) for r in rows}
            if values.get("ENERGY_COST_PER_EXPEDITION", 1) > values.get("ENERGY_MAX", 1):
                raise InputError("Entry cost exceeds natural capacity; separate explicit design review required")
