"""The addresses of links: where a person opens an invitation or a reset (decision D-88)."""

from __future__ import annotations

from fastapi import Request

LOOPBACK = frozenset({"localhost", "127.0.0.1", "[::1]", "::1"})


def link_base(request: Request) -> str:
    """The address the admin reaches the application at: the public name if one is set, otherwise
    the address of this very request. For what the logged-in admin asks for."""
    names = sorted(request.app.state.settings.public_host_names)
    if names:
        return f"https://{names[0]}"
    return f"{request.url.scheme}://{request.headers.get('host', 'localhost')}"


def trusted_base(request: Request) -> str | None:
    """The same, for a request nobody vouches for ("Forgot password?"): the Host header of such a
    request could be anything, and the bot would send a link to *that* address to the person whose
    password is being reset. So only a configured public name is believed, or, on this very
    machine, the local address. Otherwise None, and nothing is sent by the bot."""
    names = sorted(request.app.state.settings.public_host_names)
    if names:
        return f"https://{names[0]}"
    host = request.headers.get("host", "")
    if host.rsplit(":", 1)[0].lower() in LOOPBACK or host.lower() in LOOPBACK:
        return f"{request.url.scheme}://{host}"
    return None


def link_url(request: Request, path: str, secret: str) -> str:
    """The address to send. The secret is after `#`, which a browser never sends to a server, so it
    stays out of the logs and out of `Referer` headers (decision D-88)."""
    return f"{link_base(request)}{path}#{secret}"
