"""Refresh app/data/spdx_osi.json from the official SPDX licence list (FR-8).

Run from backend/:  uv run python scripts/update_spdx.py
Review the diff before committing it. Only OSI-approved, non-deprecated licences are kept.
"""

import json
import sys
import urllib.request
from pathlib import Path
from typing import Any

SOURCE = "https://spdx.org/licenses/licenses.json"
TARGET = Path(__file__).resolve().parents[1] / "app" / "data" / "spdx_osi.json"
MAX_BYTES = 5 * 1024 * 1024


def fetch(url: str = SOURCE) -> dict[str, Any]:
    if not url.startswith("https://"):
        raise ValueError("SPDX source must be https")
    request = urllib.request.Request(  # noqa: S310  # https only, checked above
        url, headers={"User-Agent": "devbox-spdx-updater"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310  # https only
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("SPDX licence list is unexpectedly large")
    data: dict[str, Any] = json.loads(body)
    return data


def osi_list(data: dict[str, Any]) -> dict[str, Any]:
    licences = []
    for item in data["licenses"]:
        if item.get("isOsiApproved") is True and item.get("isDeprecatedLicenseId") is not True:
            licence_id, name = item["licenseId"], item["name"]
            if not isinstance(licence_id, str) or not isinstance(name, str):
                raise ValueError(f"unexpected entry: {item!r}")
            licences.append({"id": licence_id, "name": name})
    if len(licences) < 50:
        raise ValueError(f"only {len(licences)} OSI licences found; refusing to write")
    return {
        "source": SOURCE,
        "license_list_version": str(data["licenseListVersion"]),
        "release_date": str(data.get("releaseDate", "")),
        "licenses": sorted(licences, key=lambda x: x["id"].lower()),
    }


def main() -> int:
    result = osi_list(fetch())
    TARGET.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(result['licenses'])} licences, list {result['license_list_version']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
