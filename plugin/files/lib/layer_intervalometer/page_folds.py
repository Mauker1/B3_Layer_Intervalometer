# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The page's folded cards: on a wide screen they are opened and kept open, on a phone they start
folded (`details.fold`; the guides are not one of them and stay folded on both).

Placed inside the page script's own scope.
"""

from __future__ import annotations

from string import Template

WIDE_SCREEN_QUERY = "(min-width: 760px)"

FOLDS_SCRIPT = Template("""  var wideScreen = window.matchMedia("$wide_screen_query");
  function settleFolds() {
    document.querySelectorAll("details.fold").forEach(function (fold) {
      fold.open = wideScreen.matches;
    });
  }
  document.querySelectorAll("details.fold > summary").forEach(function (summary) {
    summary.addEventListener("click", function (event) {
      if (wideScreen.matches) { event.preventDefault(); }
    });
  });
  wideScreen.addEventListener("change", settleFolds);
  settleFolds();
""")


def folds_script() -> str:
    return FOLDS_SCRIPT.substitute(wide_screen_query=WIDE_SCREEN_QUERY)
