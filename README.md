<p align="center">
  <img src="custom_components/meo_fiberchannel/brand/icon@2x.png" alt="Meo fiberchannel" width="160">
</p>

<h1 align="center">Meo fiberchannel</h1>

<p align="center">
  Presence detection for Home Assistant using the DHCP table of a MEO / Altice fiber gateway.
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=nuno-carvalho&repository=HA-MEO_fgw_router&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS"></a>
</p>

> **Status: beta – testers wanted.** This integration is new and has had limited testing. If something breaks, or you have an idea, please [open an issue](https://github.com/nuno-carvalho/HA-MEO_fgw_router/issues). See [Reporting problems](#reporting-problems) for what to include.

## What it does

Meo fiberchannel logs in to your router over **telnet**, runs the `lan/dhcp/show` command and reads the DHCP lease table. Every device the router knows about is listed in Home Assistant's `known_devices.yaml`; the ones you mark with `track: true` become `device_tracker` entities that show **home** while the router reports the lease as active and **not_home** otherwise.

- Set up entirely from the Home Assistant UI – no `configuration.yaml` editing.
- Update interval configurable (default 2 minutes).
- New devices are discovered automatically and added to `known_devices.yaml`.
- Entities appear and disappear when you change `track:` – no restart needed.
- Entity attributes: IP address, MAC address and host name.
- Asks you to re-authenticate if the router password changes.
- English and Portuguese translations.

## Source code and credits

This project is a fork of **[queimadus/fgw_router](https://github.com/queimadus/fgw_router)** by Bruno Maia (MIT licence), which tracks devices on the MEO/Altice Fiber Gateway GR241AG through a YAML-configured `device_tracker`. This fork reworks it as a UI-configured integration:

| | Original `fgw_router` | Meo fiberchannel |
|---|---|---|
| Setup | `configuration.yaml` + `secrets.yaml` | Config flow in the UI |
| Router command | `wireless/show-stationinfo` | `lan/dhcp/show` |
| Telnet | `telnetlib` (removed in Python 3.13) | Built-in async client, no extra dependencies |
| Polling | Home Assistant scanner | `DataUpdateCoordinator` |

The code lives in [`custom_components/meo_fiberchannel`](custom_components/meo_fiberchannel):

| File | Purpose |
|---|---|
| `router.py` | Telnet client, login handling and DHCP table parser |
| `known_devices.py` | Reads and updates `known_devices.yaml` |
| `coordinator.py` | Polls the router on the configured interval |
| `device_tracker.py` | Creates the tracker entities |
| `config_flow.py` | Setup, options and re-authentication screens |
| `brand/` | Icon shown in Home Assistant |

## Requirements

- Home Assistant **2024.12** or newer (**2026.3** or newer to see the integration icon – see [Icon](#icon)).
- A MEO / Altice fiber gateway with **telnet enabled** (port 23) that supports the `lan/dhcp/show` command.
- The router's telnet login and password. The original project mentions `meo` / `meo` as the factory defaults; yours may differ.

## Installation

### HACS (recommended)

1. In Home Assistant open **HACS → ⋮ (top right) → Custom repositories**.
2. Add `https://github.com/nuno-carvalho/HA-MEO_fgw_router` with category **Integration**.
3. Search for **Meo fiberchannel**, open it and press **Download**.
4. **Restart Home Assistant.**

Or use the button at the top of this page.

### Manual

1. Download this repository (**Code → Download ZIP**).
2. Copy the folder `custom_components/meo_fiberchannel` into the `custom_components` folder of your Home Assistant configuration (create it if it doesn't exist), so you end up with `config/custom_components/meo_fiberchannel/manifest.json`.
3. **Restart Home Assistant.**

## Configuration

1. Go to **Settings → Devices & services → Add integration** and search for **Meo fiberchannel**.
2. Fill in the form:

   | Field | Description |
   |---|---|
   | Router IP | Address of the gateway, e.g. `192.168.1.254` |
   | Login | Telnet user |
   | Password | Telnet password |
   | Update interval | Minutes between polls (default **2**) |

   <!-- Screenshot: ![Setup form](docs/images/config-flow.png) -->

3. Home Assistant tests the connection. If it fails you will see one of:
   *Cannot connect to the router*, *Invalid login or password* or *The router answered, but the DHCP table could not be read*.

### Choosing the devices to track

Right after setup the integration adds every device the router lists to `known_devices.yaml` (in your Home Assistant configuration folder), all with `track: false`:

```yaml
50_91_e3_dd_9f_9d:
  name: 50_91_e3_dd_9f_9d   # the router's host name is used when it reports one
  mac: 50:91:E3:DD:9F:9D
  icon:
  picture:
  track: false
```

Edit the file and set `track: true` for the devices you care about, optionally changing `name`. Within one update interval a `device_tracker` entity appears for each of them. Setting it back to `false` removes the entity again. Existing entries and any other content in the file are never modified.

<!-- Screenshot: ![known_devices.yaml](docs/images/known-devices.png) -->
<!-- Screenshot: ![Device tracker entities](docs/images/entities.png) -->

### Options

Press **Configure** on the integration card to change:

- **Update interval** (minutes, 1–60).
- **Track new devices by default** – when on, newly discovered devices are written with `track: true` instead of `false`.

## Icon

Home Assistant **2026.3** and later load an integration's icon from its own `brand/` folder, so the Meo fiberchannel icon appears in *Add integration*, on the *Devices & services* page and in the integration card without any extra step. On older versions Home Assistant shows a placeholder icon; the integration works the same.

<!-- Screenshot: ![Integration card](docs/images/integration-card.png) -->

## Troubleshooting

- **Cannot connect** – check the IP, and that telnet is enabled on the router and reachable from the Home Assistant host.
- **Invalid login or password** – use the telnet credentials, not your Wi-Fi password.
- **No devices appear** – make sure `track: true` is set in `known_devices.yaml` and wait one update interval.
- **Long host names look cut off** – the router truncates host names to 20 characters.
- Turn on debug logging to see what the router returns:

  ```yaml
  logger:
    logs:
      custom_components.meo_fiberchannel: debug
  ```

## Reporting problems

Please [open an issue](https://github.com/nuno-carvalho/HA-MEO_fgw_router/issues) with:

- your router model and firmware version,
- your Home Assistant version and install type,
- the debug log around the error (**remove passwords and any MAC addresses you don't want to share**),
- the output of `lan/dhcp/show` if parsing failed (same redaction advice).

Ideas and feature requests are welcome in the same place.

## Security note

Telnet is unencrypted. Use this integration only on a trusted local network and never expose the router's telnet port to the internet. Your router credentials are stored in Home Assistant's configuration entry storage.

## Licence

MIT – see [LICENSE](LICENSE). Original work © 2023 Bruno Maia.
