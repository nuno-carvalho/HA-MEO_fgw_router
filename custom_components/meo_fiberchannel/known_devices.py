"""Read and maintain known_devices.yaml (blocking; run in an executor)."""

from __future__ import annotations

from dataclasses import dataclass
import logging
import os

import yaml

from .router import RouterDevice, normalize_mac

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class KnownDevice:
    """A device entry from known_devices.yaml."""

    dev_id: str
    name: str
    track: bool


def sync_known_devices(
    path: str, devices: dict[str, RouterDevice], track_new: bool
) -> dict[str, KnownDevice]:
    """Return known devices keyed by MAC, adding any new router devices.

    New devices are appended to the file with ``track`` set to ``track_new``
    (False by default) so the user can switch the ones they care about to
    ``track: true``. Existing entries and unrelated keys are left untouched.
    """
    raw: dict = {}
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as file:
                loaded = yaml.safe_load(file)
        except (OSError, yaml.YAMLError) as err:
            _LOGGER.warning("Cannot read %s, leaving it untouched: %s", path, err)
            return {}
        if isinstance(loaded, dict):
            raw = loaded

    known: dict[str, KnownDevice] = {}
    for dev_id, cfg in raw.items():
        if not isinstance(cfg, dict):
            continue
        mac = normalize_mac(str(cfg.get("mac") or "")) or normalize_mac(str(dev_id))
        if mac is None:
            continue
        known[mac] = KnownDevice(
            dev_id=str(dev_id),
            name=str(cfg.get("name") or dev_id),
            track=bool(cfg.get("track", False)),
        )

    added = False
    for mac, device in devices.items():
        dev_id = mac.replace(":", "_")
        if mac in known or dev_id in raw:
            continue
        name = device.hostname or dev_id
        raw[dev_id] = {
            "name": name,
            "mac": mac.upper(),
            "icon": None,
            "picture": None,
            "track": track_new,
        }
        known[mac] = KnownDevice(dev_id=dev_id, name=name, track=track_new)
        added = True

    if added:
        tmp_path = f"{path}.tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as file:
                yaml.safe_dump(
                    raw,
                    file,
                    default_flow_style=False,
                    allow_unicode=True,
                    sort_keys=False,
                )
            os.replace(tmp_path, path)
        except OSError as err:
            _LOGGER.error("Cannot write %s: %s", path, err)

    return known
