"""FR-8: bundled OSI-approved SPDX licence list, and its update script."""

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

from app.licenses import DATA, is_osi_approved, osi_license_ids

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update_spdx.py"
_spec = importlib.util.spec_from_file_location("update_spdx", _SCRIPT)
assert _spec is not None
assert _spec.loader is not None
update_spdx: Any = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(update_spdx)


@pytest.mark.parametrize("spdx", ["MIT", "Apache-2.0", "AGPL-3.0-only", "BSD-3-Clause", "MPL-2.0"])
def test_common_osi_licences_are_approved(spdx: str) -> None:
    assert is_osi_approved(spdx)


@pytest.mark.parametrize("spdx", ["mit", "Proprietary", "CC-BY-NC-4.0", "SSPL-1.0", "BUSL-1.1", ""])
def test_non_osi_or_wrong_case_ids_are_refused(spdx: str) -> None:
    assert not is_osi_approved(spdx)


def test_bundled_file_is_well_formed() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    assert data["source"].startswith("https://spdx.org/")
    assert data["license_list_version"]
    assert len(osi_license_ids()) == len(data["licenses"]) >= 100


def _entry(licence_id: str, osi: bool = True, deprecated: bool = False) -> dict[str, Any]:
    return {
        "licenseId": licence_id,
        "name": f"{licence_id} licence",
        "isOsiApproved": osi,
        "isDeprecatedLicenseId": deprecated,
    }


def test_update_script_keeps_osi_non_deprecated_only() -> None:
    data = {
        "licenseListVersion": "9.9",
        "licenses": [_entry(f"L-{i}") for i in range(60)]
        + [_entry("NotOSI", osi=False), _entry("GPL-2.0", deprecated=True)],
    }
    result = update_spdx.osi_list(data)
    ids = {item["id"] for item in result["licenses"]}
    assert "NotOSI" not in ids
    assert "GPL-2.0" not in ids
    assert len(ids) == 60
    assert result["license_list_version"] == "9.9"


def test_update_script_refuses_a_suspiciously_short_list() -> None:
    with pytest.raises(ValueError, match="refusing"):
        update_spdx.osi_list({"licenseListVersion": "1", "licenses": [_entry("MIT")]})


def test_update_script_requires_https() -> None:
    with pytest.raises(ValueError, match="https"):
        update_spdx.fetch("http://spdx.org/licenses/licenses.json")
