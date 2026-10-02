"""Dataset transport and native formatting ports for authored presentation tests.

The real PresentationCopyCatalogLogic methods run unchanged. This port covers
ordinal substitutions only; MSW grammar and automatic translation are verified
in Maker / released worlds, not emulated here.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

def install_native_localization(h, locale="ko"):
    rows = {}
    for file in (ROOT / "RootDesk/MyDesk/Data/Catalogs").glob("Locale*.csv"):
        with file.open(encoding="utf-8-sig", newline="") as stream:
            rows.update((row["Key"], row) for row in csv.DictReader(stream))
    h.load_class("PresentationCopyCatalogLogic")

    def smart(_, template, *args):
        return re.sub(r"\{(\d+)\}", lambda match: str(args[int(match[1])]), template)

    def translator(_, language):
        return h.lua.table_from({
            "GetText": lambda _, key: rows.get(key, {}).get(language, key),
            "GetTextFormat": lambda _, key, *args: smart(None, rows.get(key, {}).get(language, key), *args),
        })

    service = h.lua.table_from({
        "CurrentLocaleId": locale,
        "SmartFormat": smart,
        "GetTranslatorForLocale": translator,
    })
    service["GetText"] = lambda _, key: rows.get(key, {}).get(service["CurrentLocaleId"], key)
    service["GetTextFormat"] = lambda _, key, *args: smart(None, service["GetText"](None, key), *args)
    h.lua.globals()._LocalizationService = service
    return service
