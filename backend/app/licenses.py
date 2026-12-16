"""OSI-approved SPDX licence ids, bundled in app/data/spdx_osi.json (FR-8).

Refreshed by ``scripts/update_spdx.py``. Provider input is checked against this in step 8.
"""

import json
from functools import cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "spdx_osi.json"


@cache
def osi_license_ids() -> frozenset[str]:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    return frozenset(item["id"] for item in data["licenses"])


def is_osi_approved(spdx_id: str) -> bool:
    """Exact, case-sensitive match on the SPDX id (``MIT``, ``Apache-2.0``)."""
    return spdx_id in osi_license_ids()
