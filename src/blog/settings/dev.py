from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-3=_$m44l@^+c_!$4o@*moeurqpqyb@bmv#v+_6(bi9vdlur%^w"

# SECURITY WARNING: define the correct hosts in production!
ALLOWED_HOSTS = ["*"]

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}

INSTALLED_APPS += [
    # Django Browser Reload
    "django_browser_reload",
    # Django Debug Toolbar
    "debug_toolbar",
    # Wagtail Styleguide
    "wagtail.contrib.styleguide",
]

# Debug Toolbar should be as early as possible in the middleware list
# However, it must come after middleware which encodes responses.
# In our case - that is one by default
MIDDLEWARE = (
    MIDDLEWARE[:1]
    + [
        "debug_toolbar.middleware.DebugToolbarMiddleware",
    ]
    + MIDDLEWARE[1:]
)

MIDDLEWARE += [
    "django_browser_reload.middleware.BrowserReloadMiddleware",
]

INTERNAL_IPS = [
    "127.0.0.1",
]

DJANGO_VITE_SERVER_URL = "http://localhost:5173"

try:
    from .local import *
except ImportError:
    pass
