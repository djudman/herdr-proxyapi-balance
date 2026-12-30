#!/usr/bin/env python3
"""Install ProxyAPI Balance into a personal Herdr sidebar layout."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


MOD_NAME = "proxyapi-balance"
SIDEBAR_BLOCK_ID = "proxyapi-balance-sidebar"
FILES_TO_INSTALL = (
    "main.js",
    "mod.json",
    "README.md",
    "topup.svg",
    "chart-column.svg",
    "refresh-cw.svg",
)


class InstallError(Exception):
    pass


def find_node(node, wanted_id):
    if isinstance(node, dict):
        if node.get("id") == wanted_id:
            return node
        for child in node.get("children", []):
            found = find_node(child, wanted_id)
            if found is not None:
                return found
    return None


def remove_mod_blocks(node):
    if not isinstance(node, dict):
        return
    children = node.get("children")
    if not isinstance(children, list):
        return

    kept = []
    for child in children:
        content = child.get("content", {}) if isinstance(child, dict) else {}
        if isinstance(content, dict) and content.get("mod") == MOD_NAME:
            continue
        remove_mod_blocks(child)
        kept.append(child)
    node["children"] = kept


def get_sidebar_parts(layout):
    sidebar = find_node(layout, "sidebar")
    if sidebar is None:
        raise InstallError("The active layout has no sidebar node.")

    children = sidebar.get("children")
    if not isinstance(children, list):
        raise InstallError("The sidebar has no child list.")

    list_index = next(
        (i for i, node in enumerate(children) if node.get("id") == "sidebar-lists"),
        -1,
    )
    footer_index = next(
        (i for i, node in enumerate(children) if node.get("id") == "sidebar-footer"),
        -1,
    )
    balance_indexes = [
        i
        for i, node in enumerate(children)
        if isinstance(node.get("content"), dict)
        and node["content"].get("mod") == MOD_NAME
    ]

    if list_index < 0 or footer_index < 0:
        raise InstallError(
            "This layout does not have sidebar-lists and sidebar-footer nodes."
        )

    return sidebar, children, list_index, footer_index, balance_indexes


def has_correct_slot(layout):
    _sidebar, children, list_index, footer_index, balance_indexes = get_sidebar_parts(
        layout
    )
    if len(balance_indexes) != 1:
        return False

    index = balance_indexes[0]
    slot = children[index]
    return (
        slot.get("id") == SIDEBAR_BLOCK_ID
        and list_index < index < footer_index
        and slot.get("size", {}).get("px") == 42
    )


def get_app_home(value):
    configured = value or os.environ.get("HERDR_APP_HOME")
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path.home() / ".config" / "herdr-app").resolve()


def find_herdr_app(value):
    configured = value or os.environ.get("HERDR_APP_EXECUTABLE")
    if configured:
        executable = Path(configured).expanduser()
        if executable.is_file():
            return str(executable)
        raise InstallError("HERDR_APP_EXECUTABLE does not point to a file.")

    found = shutil.which("herdr-app")
    if found:
        return found

    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            fallback = (
                Path(local_app_data)
                / "Programs"
                / "herdr-app"
                / "herdr-app.exe"
            )
            if fallback.is_file():
                return str(fallback)

    raise InstallError(
        "Could not find herdr-app. Put it on PATH or set HERDR_APP_EXECUTABLE."
    )


def run_app(executable, arguments):
    try:
        return subprocess.run(
            [executable, *arguments],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as error:
        raise InstallError("Could not run herdr-app: " + str(error)) from error


def run_app_json(executable, arguments, action):
    result = run_app(executable, arguments)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise InstallError(
            action + " failed." + ((" " + detail) if detail else "")
        )

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise InstallError(action + " returned invalid JSON.") from error

    if not isinstance(payload, dict) or payload.get("error"):
        detail = (
            payload.get("error", "Unexpected Herdr response.")
            if isinstance(payload, dict)
            else "Unexpected Herdr response."
        )
        raise InstallError(action + " failed: " + str(detail))
    return payload


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 128), b""):
            digest.update(chunk)
    return digest.hexdigest()


def install_mod_files(source, destination, force):
    if destination.exists() and not destination.is_dir():
        raise InstallError("The mod destination exists and is not a directory.")

    matches = destination.is_dir()
    if matches:
        for filename in FILES_TO_INSTALL:
            source_file = source / filename
            installed_file = destination / filename
            if (
                not installed_file.is_file()
                or file_hash(source_file) != file_hash(installed_file)
            ):
                matches = False
                break

    if matches:
        print("Mod files already match; leaving them in place.")
        return

    if destination.exists() and not force:
        raise InstallError(
            "A different mod is already installed. Review it, then rerun with --force to replace its files."
        )

    destination.mkdir(parents=True, exist_ok=True)
    for filename in FILES_TO_INSTALL:
        shutil.copy2(source / filename, destination / filename)


def unique_layout_name(layouts_folder):
    base = MOD_NAME
    candidate = base
    suffix = 2
    while (layouts_folder / (candidate + ".json")).exists():
        candidate = base + "-" + str(suffix)
        suffix += 1
    return candidate


def patch_layout(layout_path):
    try:
        layout = json.loads(layout_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise InstallError("Could not read the cloned layout JSON.") from error

    remove_mod_blocks(layout)
    sidebar, children, _list_index, footer_index, _balance_indexes = get_sidebar_parts(
        layout
    )
    block = {
        "id": SIDEBAR_BLOCK_ID,
        "type": "block",
        "size": {"px": 42},
        "content": {"mod": MOD_NAME},
    }
    children.insert(footer_index, block)

    temporary = layout_path.with_suffix(layout_path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, layout_path)


def install(args):
    source = Path(__file__).resolve().parent
    for filename in FILES_TO_INSTALL:
        if not (source / filename).is_file():
            raise InstallError("Installer is missing " + filename + ".")

    app_home = get_app_home(args.app_home)
    layouts_folder = app_home / "layouts"

    herdr_app = find_herdr_app(args.herdr_app)
    status = run_app_json(herdr_app, ["status"], "Reading Herdr status")
    active_name = status.get("layout")
    if not isinstance(active_name, str) or not active_name:
        raise InstallError("Herdr did not report its active layout.")
    if Path(active_name).name != active_name:
        raise InstallError("Herdr returned an invalid active layout name.")

    active_path = layouts_folder / (active_name + ".json")
    if not active_path.is_file():
        raise InstallError("Could not find the active layout file: " + str(active_path))

    try:
        active_json = json.loads(active_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise InstallError("Could not parse the active layout JSON.") from error

    get_sidebar_parts(active_json)
    already_placed = has_correct_slot(active_json)

    installed_folder = app_home / "mods" / MOD_NAME
    install_mod_files(source, installed_folder, args.force)

    target_name = active_name
    if not already_placed:
        target_name = unique_layout_name(layouts_folder)
        run_app_json(
            herdr_app,
            [
                "do",
                "layout.clone",
                "--name",
                active_name,
                "--as",
                target_name,
            ],
            "Cloning the active layout",
        )

        target_path = layouts_folder / (target_name + ".json")
        for _ in range(30):
            if target_path.is_file():
                break
            time.sleep(0.1)
        if not target_path.is_file():
            raise InstallError(
                "Herdr cloned the layout but its file did not appear: "
                + str(target_path)
            )

        patch_layout(target_path)

    check = run_app(herdr_app, ["check", str(installed_folder)])
    if check.returncode != 0:
        detail = (check.stderr or check.stdout).strip()
        raise InstallError(
            "Herdr mod check failed." + ((" " + detail) if detail else "")
        )

    print("ProxyAPI Balance installed and checked.")
    print("Active layout: " + target_name)
    print("The installer does not read or change PROXYAPI_API_KEY.")


def main():
    parser = argparse.ArgumentParser(
        description="Install ProxyAPI Balance into a personal Herdr sidebar layout."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace existing files of this mod",
    )
    parser.add_argument(
        "--app-home",
        help="override HERDR_APP_HOME for this install",
    )
    parser.add_argument(
        "--herdr-app",
        help="path to the herdr-app executable",
    )
    args = parser.parse_args()

    try:
        install(args)
    except InstallError as error:
        print("Install failed: " + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())