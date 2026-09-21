"""Content-addressed persistence for frozen battle-kernel banks."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from .battle_kernel import BattleKernelBank, KernelInputError, canonical, sha256_json
except ImportError:  # standalone test import compatibility
    from battle_kernel import BattleKernelBank, KernelInputError, canonical, sha256_json


STORE_SCHEMA_VERSION = 1
MAX_BANK_BYTES = 128 * 1024 * 1024


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise KernelInputError(f"duplicate kernel-bank JSON member: {key}")
        result[key] = value
    return result


def _read_json(path: Path, *, max_bytes: int = MAX_BANK_BYTES) -> Any:
    if type(max_bytes) is not int or max_bytes < 1 or max_bytes > MAX_BANK_BYTES:
        raise ValueError(f"max_bytes must be an integer in 1..{MAX_BANK_BYTES}")
    def reject_constant(value: str) -> None:
        raise KernelInputError(f"non-finite kernel-bank JSON value: {value}")

    try:
        size = path.stat().st_size
        if size > max_bytes:
            raise KernelInputError(
                f"kernel bank exceeds load limit: {size} bytes > {max_bytes} bytes")
        return json.loads(
            path.read_text(encoding="utf-8-sig"),
            parse_constant=reject_constant,
            object_pairs_hook=_unique_object,
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise KernelInputError(f"cannot read kernel bank {path}: {exc}") from exc


def bank_id_for_payload(payload: Any) -> str:
    return sha256_json({"store_schema_version": STORE_SCHEMA_VERSION, "payload": payload})


class KernelStore:
    """Write-once content-addressed bank files; loading always revalidates content."""

    @staticmethod
    def freeze(bank: BattleKernelBank, directory: str | Path,
               *, prefix: str = "acceleration_kernel") -> Path:
        if not isinstance(bank, BattleKernelBank):
            raise TypeError("bank must be a BattleKernelBank")
        if not isinstance(prefix, str) or not prefix or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for ch in prefix):
            raise ValueError("kernel bank prefix contains unsupported characters")
        destination = Path(directory)
        destination.mkdir(parents=True, exist_ok=True)
        payload = bank.to_payload()
        bank_id = bank_id_for_payload(payload)
        envelope = {
            "schema_version": STORE_SCHEMA_VERSION,
            "bank_id": bank_id,
            "payload": payload,
        }
        path = destination / f"{prefix}_{bank_id}.json"
        encoded = json.dumps(
            envelope, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
        ) + "\n"
        encoded_bytes = len(encoded.encode("utf-8"))
        if encoded_bytes > MAX_BANK_BYTES:
            raise KernelInputError(
                f"kernel bank exceeds freeze limit: {encoded_bytes} bytes > {MAX_BANK_BYTES} bytes")
        if path.exists():
            existing = _read_json(path)
            if existing != envelope:
                raise RuntimeError("content-addressed kernel path already contains different bytes")
            return path
        temporary = destination / f".{path.name}.tmp"
        if temporary.exists():
            raise RuntimeError("kernel store temporary path already exists")
        temporary.write_text(encoded, encoding="utf-8")
        temporary.replace(path)
        return path

    @staticmethod
    def load(path: str | Path, *, expected_bank_id: str | None = None,
             expected_source_fingerprint: str | None = None,
             max_bytes: int = MAX_BANK_BYTES) -> tuple[BattleKernelBank, str]:
        source = Path(path)
        envelope = _read_json(source, max_bytes=max_bytes)
        if not isinstance(envelope, dict) or type(envelope.get("schema_version")) is not int:
            raise KernelInputError("unsupported kernel store schema")
        if envelope.get("schema_version") != STORE_SCHEMA_VERSION:
            raise KernelInputError("unsupported kernel store schema")
        payload = envelope.get("payload")
        if not isinstance(payload, dict):
            raise KernelInputError("kernel store payload must be an object")
        computed = bank_id_for_payload(payload)
        recorded = envelope.get("bank_id")
        if not isinstance(recorded, str) or recorded != computed:
            raise KernelInputError("kernel bank content hash mismatch")
        if expected_bank_id is not None and expected_bank_id != recorded:
            raise KernelInputError("kernel bank id differs from the requested frozen revision")
        bank = BattleKernelBank.from_payload(payload)
        if expected_source_fingerprint is not None and bank.source_fingerprint != expected_source_fingerprint:
            raise KernelInputError("kernel bank source fingerprint does not match runtime snapshot")
        return bank, recorded


def write_manifest(path: str | Path, *, bank_path: str | Path, bank_id: str,
                   evidence: dict[str, Any]) -> Path:
    """Write a small immutable lineage manifest next to a precomputed bank."""
    target = Path(path)
    if target.exists():
        raise FileExistsError(target)
    value = {
        "schema_version": 1,
        "bank_path": str(Path(bank_path)),
        "bank_id": str(bank_id),
        "evidence": json.loads(canonical(evidence)),
    }
    value["manifest_id"] = sha256_json(value)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8")
    return target
