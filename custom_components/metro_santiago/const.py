"""Constants for Metro de Santiago."""

DOMAIN = "metro_santiago"

API_URL = "https://www.metro.cl/api/estadoRedDetalle.php"
USER_AGENT = "ha-metro-santiago/0.1 (+https://github.com/vicholp/home-assistant-metro)"

DEFAULT_SCAN_INTERVAL = 120  # seconds
MIN_SCAN_INTERVAL = 60
CONF_SCAN_INTERVAL = "scan_interval"
REQUEST_TIMEOUT = 15
