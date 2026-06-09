"""Auth subcommand — token validation and OAuth2 Device Flow."""
from __future__ import annotations
import os
import time
import urllib.request
import urllib.parse
import json
from typing import Optional

import typer
try:
    import keyring
    _KEYRING_AVAILABLE = True
except ImportError:
    _KEYRING_AVAILABLE = False

from skill_gen.cli.app import app

KEYRING_SERVICE = "skill-gen"
KEYRING_KEY = "github"
GITHUB_DEVICE_CODE_URL = "https://github.com/login/device/code"
GITHUB_OAUTH_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_MODELS_CLIENT_ID = "Iv1.b507a08c87ecfe98"  # public GitHub CLI client ID

auth_app = typer.Typer(help="Manage GitHub authentication.")
app.add_typer(auth_app, name="auth")


@auth_app.callback(invoke_without_command=True)
def auth_check(
    ctx: typer.Context,
    check: bool = typer.Option(True, "--check", help="Validate token and print rate tier."),
    token: Optional[str] = typer.Option(None, "--token", help="Override token to validate."),
) -> None:
    """Validate GitHub Models API token and print rate tier."""
    if ctx.invoked_subcommand is not None:
        return

    api_key = token or _resolve_token()
    if not api_key:
        typer.echo("No token found. Run 'skill-gen auth login' to authenticate.", err=True)
        raise typer.Exit(1)

    try:
        req = urllib.request.Request(
            "https://models.github.ai/catalog",
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            typer.echo("GitHub Models: authenticated ✅")
            typer.echo(f"Token source: {_token_source(token)}")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            typer.echo(f"Token invalid or missing permissions (HTTP {e.code})", err=True)
            raise typer.Exit(1)
        typer.echo(f"GitHub Models API error: HTTP {e.code}", err=True)
        raise typer.Exit(2)
    except urllib.error.URLError:
        typer.echo("GitHub Models API unreachable.", err=True)
        raise typer.Exit(2)


@auth_app.command("login")
def auth_login(
    scope: str = typer.Option("models:read", "--scope", help="OAuth scope to request."),
    use_keyring: bool = typer.Option(True, "--keyring/--no-keyring", help="Store token in OS keyring."),
) -> None:
    """Obtain a GitHub token via OAuth2 Device Flow."""
    data = urllib.parse.urlencode({
        "client_id": GITHUB_MODELS_CLIENT_ID,
        "scope": scope,
    }).encode()

    try:
        req = urllib.request.Request(
            GITHUB_DEVICE_CODE_URL,
            data=data,
            headers={"Accept": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            device_data = json.loads(resp.read())
    except urllib.error.URLError:
        typer.echo("GitHub OAuth endpoint unreachable.", err=True)
        raise typer.Exit(2)

    device_code = device_data.get("device_code")
    user_code = device_data.get("user_code")
    verification_uri = device_data.get("verification_uri", "https://github.com/login/device")
    interval = device_data.get("interval", 5)
    expires_in = device_data.get("expires_in", 900)

    typer.echo(f"\n! First, copy your one-time code: {user_code}")
    typer.echo(f"Then open:  {verification_uri}")
    typer.echo("Waiting for authorization...\n")

    max_polls = expires_in // interval
    for _ in range(max_polls):
        try:
            time.sleep(interval)
        except KeyboardInterrupt:
            typer.echo("\nCancelled.", err=True)
            raise typer.Exit(130)

        poll_data = urllib.parse.urlencode({
            "client_id": GITHUB_MODELS_CLIENT_ID,
            "device_code": device_code,
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        }).encode()

        try:
            poll_req = urllib.request.Request(
                GITHUB_OAUTH_TOKEN_URL,
                data=poll_data,
                headers={"Accept": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(poll_req, timeout=15) as resp:
                token_data = json.loads(resp.read())
        except urllib.error.URLError:
            continue

        error = token_data.get("error")
        if error == "authorization_pending":
            continue
        elif error == "slow_down":
            interval = token_data.get("interval", interval + 5)
            continue
        elif error == "access_denied":
            typer.echo("Authorization denied.", err=True)
            raise typer.Exit(1)
        elif "access_token" in token_data:
            resolved_token = token_data["access_token"]
            if use_keyring and _KEYRING_AVAILABLE:
                keyring.set_password(KEYRING_SERVICE, KEYRING_KEY, resolved_token)
                typer.echo(f"✅ Authorized — token stored in OS keyring (key: {KEYRING_SERVICE}/{KEYRING_KEY})")
            else:
                typer.echo(f"✅ Authorized — token: {resolved_token[:8]}...")
                typer.echo("Set GITHUB_API_KEY env var to use this token.")
            return

    typer.echo("Device code expired. Run 'skill-gen auth login' to try again.", err=True)
    raise typer.Exit(1)


def _resolve_token() -> str:
    """Resolve token from env var, then keyring."""
    token = os.environ.get("GITHUB_API_KEY", "")
    if token:
        return token
    if _KEYRING_AVAILABLE:
        stored = keyring.get_password(KEYRING_SERVICE, KEYRING_KEY)
        return stored or ""
    return ""


def _token_source(override: Optional[str]) -> str:
    if override:
        return "--token flag"
    if os.environ.get("GITHUB_API_KEY"):
        return "GITHUB_API_KEY env var"
    return "OS keyring"
