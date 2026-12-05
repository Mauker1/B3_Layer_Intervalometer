# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What a POST must carry before any route sees it: a small JSON object, declared as JSON.

The rule print-scheduler learned the hard way. A page on another site can make a browser post a
form or plain text here without asking anyone first, but it cannot post `application/json`
without the browser asking the printer's permission, which it never gets. So requiring JSON is
what keeps a page elsewhere from firing your camera, and it is checked once, for every POST, in
the dispatcher, rather than by each route remembering to.
"""

from __future__ import annotations

import json
from typing import Any

JSON_CONTENT_TYPE = "application/json"
# Nothing posted here needs more than a few bytes. Anything longer is read no further than this.
MAXIMUM_BODY_BYTES = 4096


class BadRequestError(ValueError):
    """A POST this service will not act on, with the reason the caller is told."""


def json_object_in(declared_content_type: str, declared_length: int, body: bytes) -> dict[str, Any]:
    """The JSON object a POST carries, or BadRequestError saying why it is refused."""
    if declared_content_type.split(";")[0].strip() != JSON_CONTENT_TYPE:
        raise BadRequestError(f"this endpoint takes {JSON_CONTENT_TYPE}")
    if declared_length <= 0 or declared_length > MAXIMUM_BODY_BYTES:
        raise BadRequestError("the request needs a body, and a small one")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as unreadable:
        raise BadRequestError(f"the body is not valid JSON: {unreadable}") from unreadable
    if not isinstance(payload, dict):
        raise BadRequestError("the body must be a JSON object")
    return payload
