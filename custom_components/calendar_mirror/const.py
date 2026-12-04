"""Constants for the Calendar Mirror integration."""
DOMAIN = "calendar_mirror"

# Admin API (token-gated). The user supplies the URL in the config flow.
DEFAULT_ADMIN_URL = ""

CONF_ADMIN_URL = "admin_url"
CONF_TOKEN = "token"
# Optional source name to pin the week sensor to (empty = follow the select).
CONF_WEEK_SOURCE = "week_source"
# Default source for the dedicated, separate week sensor (RJ).
DEFAULT_PINNED_WEEK_SOURCE = "RJ Hawkey"

# Update cadence for the sources/status sensor.
DEFAULT_SCAN_INTERVAL = 1800  # 30 min
SCAN_INTERVAL = "scan_interval"
DEFAULT_SOURCE = "default"

# API paths (relative to admin URL).
API_CALENDARS = "/api/calendars"
API_WEEK = "/api/calendars/{name}/week"

# Services.
SERVICE_UPSERT = "upsert"
SERVICE_UPDATE = "update"
SERVICE_DELETE = "delete"
SERVICE_SET_SOURCE = "set_source"

# Service fields.
ATTR_NAME = "name"
ATTR_URL = "url"
ATTR_CADENCE_HOURS = "cadence_hours"
