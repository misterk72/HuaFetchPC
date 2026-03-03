"""Runtime constants for HuaFetchPC."""

DEFAULT_TIMEOUT = 15
DEFAULT_PORT = 8765
DEFAULT_COUNTRY_CODE = "US"
DEFAULT_CACHE_PATH = "~/.config/huafetchpc/session.json"
DEFAULT_AUTH_METHOD = "zepp"

AUTHORIZE_HOST = "account.xiaomi.com"
AUTHORIZE_PATH = "/oauth2/authorize"
AUTHORIZE_CLIENT_ID = "2882303761517383915"
AUTHORIZE_SCOPE = "1+6000+16001+20000"
AUTHORIZE_LOCALE = "en_US"
AUTHORIZE_REDIRECT_URI = "https://hm.xiaomi.com/watch.do"

LOGIN_AUTHORITIES = [
    "account-us2.huami.com",
    "account.huami.com",
    "account-eu.huami.com",
]
LOGIN_PATH = "/v2/client/login"

WEARABLES_AUTHORITY = "api-mifit.zepp.com"
WEARABLES_ENABLE_MULTI_DEVICE = "true"

ZEPP_TOKENS_URL = "https://api-user-us2.zepp.com/v2/registrations/tokens"
ZEPP_LOGIN_URL = "https://api-mifit-us2.zepp.com/v2/client/login"
ZEPP_ENCRYPTION_KEY = b"xeNtBVqzDc6tuNTh"
ZEPP_ENCRYPTION_IV = b"MAAAYAAAAAAAAABg"

USER_AGENT = "Mozilla/5.0 (Android)"
