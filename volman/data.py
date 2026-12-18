"""Download and parse factor returns from Kenneth French's data library."""
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

import pandas as pd
import requests

from .design import DATA_END, REGIONS

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{}_CSV.zip"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.json"

US_FILES = [
    "F-F_Research_Data_Factors", "F-F_Research_Data_Factors_daily",
    "F-F_Momentum_Factor", "F-F_Momentum_Factor_daily",
    "F-F_Research_Data_5_Factors_2x3", "F-F_Research_Data_5_Factors_2x3_daily",
]
REGION_FILES = [f"{r}_{s}" for r in REGIONS for s in
                ("5_Factors", "5_Factors_Daily", "Mom_Factor", "Mom_Factor_Daily")]
RENAME = {"Mkt-RF": "Mkt", "WML": "Mom", "MOM": "Mom"}


def download(force=False):
    """Fetch every file, and record its hash and the library's own vintage note."""
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name in US_FILES + REGION_FILES:
        path = RAW / f"{name}.zip"
        if force or not path.exists():
            r = requests.get(BASE.format(name), timeout=120)
            r.raise_for_status()
            zipfile.ZipFile(io.BytesIO(r.content)).testzip()
            path.write_bytes(r.content)
        text = _text(path)
        vintage = re.search(r"(\d{6}) (CRSP|Bloomberg)", text)
        manifest[name] = {"csv_sha256": hashlib.sha256(text.encode()).hexdigest(),
                          "vintage": " ".join(vintage.groups()) if vintage else None}
    return manifest


def check_manifest(manifest):
    """Names of files that differ from the vintage behind the saved results."""
    if not MANIFEST.exists():
        MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n")
        return []
    saved = json.loads(MANIFEST.read_text())
    return [k for k, v in manifest.items() if saved.get(k, {}).get("csv_sha256") != v["csv_sha256"]]


def _text(path):
    with zipfile.ZipFile(path) as z:
        return z.read(z.namelist()[0]).decode("latin-1").replace("\r", "")


def parse(text, digits):
    """First table whose row labels have `digits` digits (8 = daily, 6 = monthly), in decimals."""
    header, rows = None, []
    for line in text.split("\n"):
        cells = [c.strip() for c in line.split(",")]
        if re.fullmatch(rf"\d{{{digits}}}", cells[0]):
            rows.append(cells)
        elif rows:
            break                     # the annual table follows the monthly one
        elif cells[0] == "" and len(cells) > 1 and any(cells[1:]):
            header = cells[1:]
    df = pd.DataFrame(rows, columns=["date"] + header).set_index("date").astype(float)
    df = df.mask(df <= -99.0) / 100.0
    fmt = "%Y%m%d" if digits == 8 else "%Y%m"
    df.index = pd.to_datetime(df.index, format=fmt)
    if digits == 6:
        df.index = df.index.to_period("M")
    if not df.index.is_unique or not df.index.is_monotonic_increasing:
        raise ValueError("dates are repeated or out of order")
    return df.rename(columns=RENAME)


def _pair(monthly, daily, cols):
    m, d = parse(_text(RAW / f"{monthly}.zip"), 6)[cols], parse(_text(RAW / f"{daily}.zip"), 8)[cols]
    return m[:DATA_END], d[:pd.Period(DATA_END, "M").end_time]


def load_us():
    """Market, SMB, HML and momentum from 1926; RMW and CMA from 1963."""
    parts = [
        _pair("F-F_Research_Data_Factors", "F-F_Research_Data_Factors_daily", ["Mkt", "SMB", "HML"]),
        _pair("F-F_Momentum_Factor", "F-F_Momentum_Factor_daily", ["Mom"]),
        _pair("F-F_Research_Data_5_Factors_2x3", "F-F_Research_Data_5_Factors_2x3_daily", ["RMW", "CMA"]),
    ]
    return tuple(pd.concat([p[i] for p in parts], axis=1).sort_index() for i in (0, 1))


def load_region(region):
    parts = [
        _pair(f"{region}_5_Factors", f"{region}_5_Factors_Daily", ["Mkt", "SMB", "HML", "RMW", "CMA"]),
        _pair(f"{region}_Mom_Factor", f"{region}_Mom_Factor_Daily", ["Mom"]),
    ]
    return tuple(pd.concat([p[i] for p in parts], axis=1).sort_index().add_prefix(f"{region}:")
                 for i in (0, 1))


def load_regions():
    parts = [load_region(r) for r in REGIONS]
    return tuple(pd.concat([p[i] for p in parts], axis=1).sort_index() for i in (0, 1))
