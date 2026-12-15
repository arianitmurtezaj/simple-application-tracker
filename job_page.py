import socket
from ipaddress import ip_address
from urllib.parse import urlsplit

import httpx
from bs4 import BeautifulSoup


def valid_link(link: str) -> bool:
    try:
        url = urlsplit(link)
        if not url.hostname or " " in url.hostname or url.username is not None:
            return False
        return url.scheme in ("https", "http")
    except ValueError:
        return False


def read_page(response: httpx.Response) -> str | None:
    if "text/html" not in response.headers.get("content-type", ""):
        return None

    html = bytearray()
    for chunk in response.iter_bytes():
        html.extend(chunk)
        if len(html) > 3_000_000:
            return None

    page = BeautifulSoup(bytes(html), "html.parser")
    for tag in page.select("nav, footer, script, style, noscript"):
        tag.decompose()
    return page.get_text(" ", strip=True)[:14000]


def get_job_text(link: str) -> str | None:
    try:
        url = httpx.URL(link)
        # Follow up to three redirects and check each new URL.
        for _ in range(4):
            if (
                url.scheme != "https"
                or not url.host
                or url.userinfo
                or url.port is not None
            ):
                return None

            host = url.raw_host.decode()
            address = ip_address(socket.gethostbyname(host))
            if not address.is_global or address.is_multicast:
                return None

            # Connect to the checked IP and verify the HTTPS certificate against the domain.
            with (
                httpx.Client(timeout=10, trust_env=False) as client,
                client.stream(
                    "GET",
                    url.copy_with(host=str(address)),
                    headers={"Host": host, "Accept-Encoding": "identity"},
                    extensions={"sni_hostname": host},
                ) as response,
            ):
                if response.has_redirect_location:
                    url = url.join(response.headers["location"])
                    continue

                response.raise_for_status()
                return read_page(response)

    except (httpx.HTTPError, httpx.InvalidURL, OSError, ValueError):
        return None

    return None
