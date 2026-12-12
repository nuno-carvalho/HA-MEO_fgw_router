"""Constants for the Meo fiberchannel integration."""

DOMAIN = "meo_fiberchannel"

CONF_SCAN_INTERVAL = "scan_interval"  # minutes
CONF_TRACK_NEW_DEVICES = "track_new_devices"

DEFAULT_USERNAME = "meo"
DEFAULT_PORT = 23
DEFAULT_SCAN_INTERVAL = 2  # minutes
DEFAULT_TRACK_NEW_DEVICES = False

KNOWN_DEVICES_FILE = "known_devices.yaml"
DHCP_COMMAND = "lan/dhcp/show"
