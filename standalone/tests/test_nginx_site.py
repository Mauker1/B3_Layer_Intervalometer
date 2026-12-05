# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one line in the web interface's nginx site: where it goes, once, and that it comes out."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import pytest
from printer_stand_ins import (
    MOONRAKER_SITE,
    UPSTREAMS,
    RecordingRunner,
    pretend_klipper_host,
    pretend_u1,
    write_file,
)

from nginx_include import add_include
from nginx_site import INCLUDE_MARK, moonraker_site, with_include, without_include
from refusal import InstallRefusedError
from system_commands import CommandOutcome

LOCATION_FILE = PurePosixPath("/userdata/layer-intervalometer/files/etc/nginx/locations/x.conf")


def test_the_line_goes_last_inside_the_server_block_and_only_once() -> None:
    changed = with_include(MOONRAKER_SITE, LOCATION_FILE)

    assert changed.count(INCLUDE_MARK) == 1
    assert changed.rstrip().endswith(f"include {LOCATION_FILE};  {INCLUDE_MARK}\n}}")
    assert with_include(changed, LOCATION_FILE) == changed


def test_an_upstream_after_the_server_block_does_not_take_the_line(tmp_path: Path) -> None:
    changed = with_include(MOONRAKER_SITE + UPSTREAMS, LOCATION_FILE)

    server_block_end = changed.index("}\nupstream")
    assert changed.index(INCLUDE_MARK) < server_block_end


def test_a_commented_server_block_is_not_counted() -> None:
    commented = "# server { an old block, kept as a note }\n" + MOONRAKER_SITE

    assert INCLUDE_MARK in with_include(commented, LOCATION_FILE)


def test_a_site_with_two_server_blocks_is_refused() -> None:
    with pytest.raises(InstallRefusedError, match="2 server blocks"):
        with_include(MOONRAKER_SITE + MOONRAKER_SITE, LOCATION_FILE)


def test_taking_the_line_out_gives_back_the_site_as_it_was() -> None:
    assert without_include(with_include(MOONRAKER_SITE, LOCATION_FILE)) == MOONRAKER_SITE


def test_an_absolute_link_is_followed_inside_the_printer(tmp_path: Path) -> None:
    pretend_klipper_host(tmp_path)

    assert moonraker_site(tmp_path) == tmp_path / "etc/nginx/sites-available/mainsail"


def test_two_sites_proxying_moonraker_are_refused(tmp_path: Path) -> None:
    pretend_u1(tmp_path, write_layer_on=True, screen_wifi=False)
    write_file(tmp_path, "/etc/nginx/sites-available/mainsail", MOONRAKER_SITE)
    second_link = tmp_path / "etc/nginx/sites-enabled/mainsail"
    second_link.symlink_to("/etc/nginx/sites-available/mainsail")

    with pytest.raises(InstallRefusedError, match="found 2"):
        moonraker_site(tmp_path)


def test_a_site_nginx_refuses_is_put_back(tmp_path: Path) -> None:
    pretend_u1(tmp_path, write_layer_on=True, screen_wifi=False)
    runner = RecordingRunner(answers={"nginx -t": CommandOutcome(1, "emerg: duplicate location")})

    with pytest.raises(InstallRefusedError, match="duplicate location"):
        add_include(tmp_path, LOCATION_FILE, runner)

    assert (tmp_path / "etc/nginx/sites-available/fluidd").read_text() == MOONRAKER_SITE
    assert (tmp_path / "etc/nginx/sites-enabled/fluidd").is_symlink()
    assert "nginx -s reload" not in runner.commands
