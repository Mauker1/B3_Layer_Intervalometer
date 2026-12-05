# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The layer intervalometer service.

Everything public is re-exported here so the suite can take the package as one namespace and ask it
for names rather than importing files. That is what lets these modules be split, renamed or moved
later without a single test changing.
"""

from layer_intervalometer.cli import (
    DEFAULT_PORT,
    build_argument_parser,
    main,
    start_logging,
)
from layer_intervalometer.page import PAGE_TITLE, WHAT_IT_DOES, render_status_page
from layer_intervalometer.server import (
    GET_ROUTES,
    POST_ROUTES,
    IntervalometerRequestHandler,
    build_server,
)
from layer_intervalometer.service_identity import (
    MANIFEST_PATH,
    SERVICE_NAME,
    SERVICE_VERSION,
    version_in,
)

__all__ = [
    "DEFAULT_PORT",
    "GET_ROUTES",
    "MANIFEST_PATH",
    "PAGE_TITLE",
    "POST_ROUTES",
    "SERVICE_NAME",
    "SERVICE_VERSION",
    "WHAT_IT_DOES",
    "IntervalometerRequestHandler",
    "build_argument_parser",
    "build_server",
    "main",
    "render_status_page",
    "start_logging",
    "version_in",
]
