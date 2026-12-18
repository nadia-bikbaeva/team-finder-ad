from urllib.parse import urlparse

from django import forms


def validate_github_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in (
        "github.com",
        "www.github.com",
    ):
        raise forms.ValidationError("Ссылка должна вести на github.com.")
    return url
