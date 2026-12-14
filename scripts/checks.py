#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = [
#   "httpx[http2]",
#   "rich>=15.0.0",
# ]
# [tool.uv]
# exclude-newer = "2026-10-23T00:00:00Z"
# ///

import argparse
import json
import random
import re
import ssl
from datetime import UTC, datetime, timedelta
from functools import cache
from html.parser import HTMLParser
from xml.etree import ElementTree

import httpx
from rich.console import Console

console = Console()
error_console = Console(stderr=True)

CERTIFICATE_MIN_VALIDITY = timedelta(days=14)
SITEMAP_SAMPLE_SIZE = 5


class CheckError(Exception):
    pass


@cache
def fetch(client: httpx.Client, url: httpx.URL) -> httpx.Response:
    """Fetch a URL, at most once per run."""
    return client.get(url)


def check_redirect(client, base_url):
    """Check that HTTP redirects permanently to the canonical HTTPS URL."""
    http_url = base_url.copy_with(scheme="http")
    response = client.get(http_url)

    if response.status_code != 301:
        raise CheckError(
            f"{http_url}: expected HTTP 301, received {response.status_code}"
        )

    location = response.headers.get("Location")
    if location != str(base_url):
        raise CheckError(
            f"{http_url}: expected redirect to {base_url}, received {location!r}"
        )

    console.print(f"PASS {http_url} redirects to {base_url}", style="green")


def check_homepage(client, base_url):
    """Check that the homepage loads successfully as HTML."""
    response = fetch(client, base_url)

    if response.status_code != 200:
        raise CheckError(
            f"{base_url}: expected HTTP 200, received {response.status_code}"
        )

    content_type = response.headers.get("Content-Type", "")
    if not content_type.startswith("text/html"):
        raise CheckError(f"{base_url}: expected text/html, received {content_type!r}")

    console.print(f"PASS {base_url} returns HTML", style="green")


def check_homepage_markdown(client, base_url):
    """Check that the homepage is available as Markdown."""
    response = client.get(base_url, headers={"Accept": "text/markdown"})

    if response.status_code != 200:
        raise CheckError(
            f"{base_url}: expected HTTP 200 for Markdown, "
            f"received {response.status_code}"
        )

    content_type = response.headers.get("Content-Type", "")
    if not content_type.startswith("text/markdown"):
        raise CheckError(
            f"{base_url}: expected text/markdown, received {content_type!r}"
        )

    if not response.text.strip():
        raise CheckError(f"{base_url}: received an empty Markdown response")

    console.print(f"PASS {base_url} returns Markdown if requested", style="green")


def check_certificate(client, base_url):
    """Check that the TLS certificate is not approaching expiry."""
    response = fetch(client, base_url)
    stream = response.extensions.get("network_stream")
    ssl_object = stream.get_extra_info("ssl_object") if stream else None

    if ssl_object is None:
        raise CheckError(f"{base_url}: could not inspect TLS certificate")

    certificate = ssl_object.getpeercert()
    expires_at = datetime.fromtimestamp(
        ssl.cert_time_to_seconds(certificate["notAfter"]),
        tz=UTC,
    )
    remaining = expires_at - datetime.now(UTC)

    if remaining < CERTIFICATE_MIN_VALIDITY:
        raise CheckError(
            f"{base_url}: certificate expires {expires_at:%Y-%m-%d} "
            f"({remaining.days} days remaining)"
        )

    console.print(
        f"PASS {base_url.host} certificate valid until "
        f"{expires_at:%Y-%m-%d} ({remaining.days} days remaining)",
        style="green",
    )


def check_not_found(client, base_url):
    """Check that a missing page returns HTTP 404."""
    url = base_url.join("page-should-not-be-found/")
    response = client.get(url)

    if response.status_code != 404:
        raise CheckError(f"{url}: expected HTTP 404, received {response.status_code}")

    console.print(f"PASS {url} returns HTTP 404", style="green")


def check_link_headers(client, base_url):
    """Check that the homepage advertises its discovery resources."""
    response = fetch(client, base_url)
    links = response.headers.get_list("Link")
    expected_links = {
        "/sitemap.xml": 'rel="sitemap"',
        "/rss/": 'rel="alternate"',
        "/atom/": 'rel="alternate"',
    }
    missing_links = [
        path
        for path, relation in expected_links.items()
        if not any(f"<{path}>" in link and relation in link for link in links)
    ]

    if missing_links:
        raise CheckError(
            f"{base_url}: missing Link headers for {', '.join(missing_links)}"
        )

    console.print(f"PASS {base_url} advertises discovery links", style="green")


class HeadHTMLParser(HTMLParser):
    def __init__(self, *, convert_charrefs=True):
        super().__init__(convert_charrefs=convert_charrefs)
        self.links = []
        self.meta = []
        self.json_ld = []
        self.in_head = False
        self.json_ld_chunks = None

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        elif tag == "body":
            self.in_head = False
        elif tag == "link" and self.in_head:
            self.links.append(dict(attrs))
        elif tag == "meta" and self.in_head:
            self.meta.append(dict(attrs))
        elif tag == "script" and self.in_head:
            attributes = dict(attrs)
            if attributes.get("type", "").lower() == "application/ld+json":
                self.json_ld_chunks = []

    def handle_data(self, data):
        if self.json_ld_chunks is not None:
            self.json_ld_chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        elif tag == "script" and self.json_ld_chunks is not None:
            self.json_ld.append("".join(self.json_ld_chunks))
            self.json_ld_chunks = None


def parse_head_links(html):
    parser = HeadHTMLParser()
    parser.feed(html)
    parser.close()
    return parser.links


def parse_head_meta(html):
    parser = HeadHTMLParser()
    parser.feed(html)
    parser.close()
    return parser.meta


def parse_head_json_ld(html):
    parser = HeadHTMLParser()
    parser.feed(html)
    parser.close()
    return parser.json_ld


def has_rel(link, expected_rel):
    return expected_rel.lower() in (link.get("rel") or "").lower().split()


def check_homepage_canonical(client, base_url):
    """Check that the homepage has exactly one canonical link to itself."""
    response = fetch(client, base_url)
    canonical_urls = [
        link.get("href")
        for link in parse_head_links(response.text)
        if has_rel(link, "canonical")
    ]
    if canonical_urls != [str(base_url)]:
        raise CheckError(
            f"{base_url}: expected one canonical link to {base_url}, "
            f"received {canonical_urls!r}"
        )

    console.print(
        f"PASS {base_url} has a self-referential canonical link", style="green"
    )


def check_homepage_json_ld(client, base_url):
    """Check that valid JSON-LD in the homepage head describes the homepage."""
    response = fetch(client, base_url)
    scripts = parse_head_json_ld(response.text)
    if not scripts:
        raise CheckError(f"{base_url}: missing JSON-LD in <head>")

    for script in scripts:
        try:
            document = json.loads(script)
        except json.JSONDecodeError as error:
            raise CheckError(f"{base_url}: invalid JSON-LD: {error}") from error

        if not isinstance(document, dict):
            continue
        graph = document.get("@graph")
        if not isinstance(graph, list):
            continue
        if document.get("@context") == "https://schema.org" and any(
            isinstance(node, dict)
            and node.get("@type") == "WebPage"
            and node.get("url") == str(base_url)
            for node in graph
        ):
            console.print(
                f"PASS {base_url} has valid JSON-LD describing the homepage",
                style="green",
            )
            return

    raise CheckError(
        f"{base_url}: JSON-LD has no schema.org WebPage node for {base_url}"
    )


def check_link_in_head(client, base_url):
    """Check that the homepage advertises its discovery resources in the <head>."""
    response = fetch(client, base_url)
    links = parse_head_links(response.text)

    for href, rel, media_type in (
        ("/sitemap.xml", "sitemap", "application/xml"),
        ("/rss/", "alternate", "application/rss+xml"),
        ("/atom/", "alternate", "application/atom+xml"),
    ):
        if not any(
            link.get("href") == href
            and has_rel(link, rel)
            and link.get("type") == media_type
            for link in links
        ):
            raise CheckError(
                f"{base_url}: missing {media_type} link to {href} in <head>"
            )
        resource = check_endpoint(client, base_url, href, media_type)
        if rel == "alternate":
            check_feed(resource, media_type)

    console.print(
        f"PASS {base_url} advertises discovery links in <head>", style="green"
    )


def check_feed(response, media_type):
    try:
        root = ElementTree.fromstring(response.content)
    except ElementTree.ParseError as error:
        raise CheckError(f"{response.url}: invalid feed XML: {error}") from error

    if media_type == "application/rss+xml":
        if root.tag != "rss" or root.find("channel") is None:
            raise CheckError(f"{response.url}: expected an RSS channel")
    else:
        atom = "{http://www.w3.org/2005/Atom}"
        if root.tag != f"{atom}feed":
            raise CheckError(f"{response.url}: expected an Atom feed")
        if not root.findtext(f"{atom}author/{atom}name", "").strip():
            raise CheckError(f"{response.url}: missing Atom feed author")
        for entry in root.findall(f"{atom}entry"):
            if not entry.findtext(f"{atom}updated", "").strip():
                title = entry.findtext(f"{atom}title", "(untitled)")
                raise CheckError(f"{response.url}: missing updated date for {title!r}")

    console.print(f"PASS {response.url} contains feed XML", style="green")


def check_color_scheme(client, base_url):
    """Check that the homepage declares its supported colour scheme."""
    response = fetch(client, base_url)
    meta = parse_head_meta(response.text)
    color_scheme = next(
        (
            item.get("content", "")
            for item in meta
            if item.get("name", "").lower() == "color-scheme"
        ),
        None,
    )

    if (color_scheme or "").lower().split() != ["light", "dark"]:
        raise CheckError(
            f"{base_url}: expected color-scheme 'light dark', received {color_scheme!r}"
        )

    console.print(f"PASS {base_url} declares color-scheme 'light dark'", style="green")


def check_endpoint(client, base_url, path, expected_content_type):
    """Check that an endpoint loads with its expected content type."""
    url = base_url.join(path)
    response = fetch(client, url)

    if response.status_code != 200:
        raise CheckError(f"{url}: expected HTTP 200, received {response.status_code}")

    content_type = response.headers.get("Content-Type", "")
    if not content_type.startswith(expected_content_type):
        raise CheckError(
            f"{url}: expected {expected_content_type}, received {content_type!r}"
        )

    console.print(f"PASS {url} returns {expected_content_type}", style="green")
    return response


def check_robots(client, base_url):
    """Check that robots.txt loads as plain text."""
    check_endpoint(client, base_url, "robots.txt", "text/plain")


def check_security_txt(client, base_url):
    """Check the required security.txt fields and expiry at the well-known URL."""
    response = check_endpoint(
        client, base_url, "/.well-known/security.txt", "text/plain"
    )
    fields = {}
    for line in response.text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, separator, value = line.partition(":")
        if separator:
            fields.setdefault(name.strip().lower(), []).append(value.strip())

    contacts = fields.get("contact", [])
    if not contacts or not all(contacts):
        raise CheckError(f"{response.url}: expected a non-empty Contact field")

    expires_values = fields.get("expires", [])
    if len(expires_values) != 1:
        raise CheckError(f"{response.url}: expected exactly one Expires field")

    value = expires_values[0]
    try:
        expires_at = datetime.fromisoformat(value)
    except ValueError as error:
        raise CheckError(
            f"{response.url}: invalid Expires timestamp {value!r}"
        ) from error
    if expires_at.tzinfo is None:
        raise CheckError(
            f"{response.url}: Expires must include a timezone, received {value!r}"
        )

    remaining = expires_at - datetime.now(UTC)
    if remaining <= timedelta(0):
        raise CheckError(f"{response.url}: Expires {value!r} is not in the future")
    if remaining > timedelta(days=365):
        raise CheckError(f"{response.url}: Expires {value!r} is more than a year away")

    console.print(
        f"PASS {response.url} has required fields and expires {value}", style="green"
    )


def check_sitemap(client, base_url):
    """Check the sitemap and a random sample of its indexable HTML pages."""
    response = check_endpoint(client, base_url, "sitemap.xml", "application/xml")
    try:
        root = ElementTree.fromstring(response.content)
    except ElementTree.ParseError as error:
        raise CheckError(f"{response.url}: invalid sitemap XML: {error}") from error

    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    if root.tag != f"{namespace}urlset":
        raise CheckError(f"{response.url}: expected a sitemap urlset")
    locations = list(
        dict.fromkeys(
            (element.text or "").strip()
            for element in root.findall(f"{namespace}url/{namespace}loc")
            if (element.text or "").strip()
        )
    )
    if not locations:
        raise CheckError(f"{response.url}: sitemap contains no URLs")

    failures = []
    for location in random.sample(locations, min(SITEMAP_SAMPLE_SIZE, len(locations))):
        try:
            url = httpx.URL(location)
            if not url.is_absolute_url or url.scheme not in {"http", "https"}:
                raise CheckError(f"{location}: expected an absolute HTTP(S) URL")
            check_sitemap_page(client, url)
        except (CheckError, httpx.HTTPError, httpx.InvalidURL) as error:
            failures.append(f"{location}: {error}")
    if failures:
        raise CheckError("Sitemap page checks failed:\n" + "\n".join(failures))


def check_sitemap_page(client, url):
    """Check that a sitemap URL serves indexable HTML."""
    response = fetch(client, url)
    if response.status_code != 200:
        raise CheckError(f"expected HTTP 200, received {response.status_code}")
    content_type = response.headers.get("Content-Type", "")
    if content_type.split(";", 1)[0].strip().lower() != "text/html":
        raise CheckError(f"expected text/html, received {content_type!r}")

    directives = response.headers.get_list("X-Robots-Tag")
    directives.extend(
        item.get("content") or ""
        for item in parse_head_meta(response.text)
        if (item.get("name") or "").lower()
        in {"robots", "googlebot", "googlebot-news", "bingbot"}
    )
    if any(
        re.search(r"\b(?:noindex|none)\b", value, re.IGNORECASE) for value in directives
    ):
        raise CheckError("page disallows indexing via robots directives")

    console.print(f"PASS {url} serves indexable HTML", style="green")


def check_favicons(client, base_url):
    """Check homepage icon links and their directly served, one-day-cacheable files."""
    links = parse_head_links(fetch(client, base_url).text)
    for path, rel, media_types in (
        ("/favicon.svg", "icon", {"image/svg+xml"}),
        ("/favicon.ico", "icon", {"image/x-icon", "image/vnd.microsoft.icon"}),
        ("/apple-touch-icon.png", "apple-touch-icon", {"image/png"}),
    ):
        if not any(link.get("href") == path and has_rel(link, rel) for link in links):
            raise CheckError(
                f'{base_url}: missing rel="{rel}" link to {path} in <head>'
            )

        url = base_url.join(path)
        response = fetch(client, url)
        if response.status_code != 200:
            raise CheckError(
                f"{url}: expected HTTP 200, received {response.status_code}"
            )
        media_type = (
            response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
        )
        if media_type not in media_types or not response.content:
            raise CheckError(
                f"{url}: expected a non-empty {' or '.join(sorted(media_types))} response"
            )
        directives = {
            token.strip().lower()
            for token in response.headers.get("Cache-Control", "").split(",")
        }
        if "max-age=86400" not in directives or "no-store" in directives:
            raise CheckError(
                f"{url}: expected one-day caching, received {directives!r}"
            )
        console.print(f"PASS {url} is linked and cacheable for one day", style="green")


def check_static_file(client, base_url):
    """Check that static fiels can be loaded - by loading a css file."""
    response = fetch(client, base_url)
    links = parse_head_links(response.text)
    href = next(
        (
            link["href"]
            for link in links
            if link.get("href") and has_rel(link, "stylesheet")
        ),
        None,
    )

    if href is None:
        raise CheckError("Found no CSS File to fetch")

    check_endpoint(client, base_url, href, "text/css")


def main():
    parser = argparse.ArgumentParser(description="Check a website")
    parser.add_argument("url", help="HTTPS base URL to check")
    args = parser.parse_args()

    base_url = httpx.URL(args.url)
    if base_url.scheme != "https":
        parser.error("url must use HTTPS")
    base_url = base_url.copy_with(path="/", query=None, fragment=None)

    failures = []
    with httpx.Client(http2=True, follow_redirects=False, timeout=15) as client:
        for check in (
            check_redirect,
            check_homepage,
            check_homepage_canonical,
            check_homepage_json_ld,
            check_homepage_markdown,
            check_certificate,
            check_not_found,
            check_link_headers,
            check_link_in_head,
            check_color_scheme,
            check_static_file,
            check_favicons,
            check_robots,
            check_security_txt,
            check_sitemap,
        ):
            try:
                check(client, base_url)
            except (CheckError, httpx.HTTPError) as error:
                failures.append(str(error))

    if failures:
        error_console.print(f"{len(failures)} site check(s) failed:", style="bold red")
        for failure in failures:
            error_console.print(f"FAIL {failure}", style="red")
        raise SystemExit(1)

    console.print("All site checks passed", style="bold green")


if __name__ == "__main__":
    main()
