#!/usr/bin/env python3
# ---
# title: crawl-forge 통합 레퍼런스 동기화 및 심볼릭 링크 검증 스크립트
# description: >-
#   manifest.json 기준 도서(19종)·오픈소스(16종) 링크 및
#   공식 문서(26건)·상류 오픈소스(10종) 동기화 스크립트
# authors: [coralstay]
# reviewers:
#   - compliance-protocol-auditor
#   - postgres-extraction-auditor
#   - infra-sre-devsecops-auditor
# license: Apache-2.0
# status: published
# created_date: '2026-12-24'
# reviewed_date: '2026-12-24'
# published_date: '2026-12-24'
# updated_date: '2026-12-24'
# ---
# [왜] 표준·도서·오픈소스 정본을 경로 순회·SSRF·gzip 폭탄·.bak 오염 없이 재현한다.
# [동작] Python 3.9+ 표준 라이브러리로 --links, --docs, --clone을 수행한다.
# [확인] Python 3.9/3.14 --links 35개 링크·27 CIDR·다중 gzip·ruff·source-header 확인.
# [한계] --links는 로컬 경로에 의존하며 stdlib urllib은 연결 전 DNS 검증을 수행한다.

"""Synchronize symlinks, official doc snapshots, and OSS clones for crawl-forge."""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import http.client
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import zlib
from collections.abc import Sequence
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

NUMERIC_IPV4_LABEL_RE = re.compile(r"^(?:0[xX][0-9a-fA-F]+|[0-9]+)$")
STRIPPED_REDIRECT_HEADERS = frozenset(
    {"host", "authorization", "cookie", "content-length", "content-type"}
)
MAX_GZIP_MEMBERS = 1024

REFERENCES_ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = REFERENCES_ROOT / "manifest.json"
DOCS_DIR = REFERENCES_ROOT / "docs"
BOOKS_LINKED_DIR = REFERENCES_ROOT / "books" / "linked"
OSS_LINKED_DIR = REFERENCES_ROOT / "oss" / "linked"
OSS_CLONED_DIR = REFERENCES_ROOT / "oss" / "cloned"
SYNC_REPORT_PATH = REFERENCES_ROOT / "sync_report.json"

SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")
MAX_DOC_RESPONSE_BYTES = 5 * 1024 * 1024
DECOMPRESS_CHUNK_BYTES = 65_536
MAX_REDIRECT_HOPS = 5
MAX_SNAPSHOT_CHARS = 450_000
SYNC_USER_AGENT = (
    "crawl-forge-reference-sync/1.0 (+https://github.com/coralstay/crawl-forge)"
)

BLOCKED_NETWORKS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.88.99.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("::/96"),
    ipaddress.ip_network("::ffff:0:0/96"),
    ipaddress.ip_network("::ffff:0:0:0/96"),
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
    ipaddress.ip_network("100::/64"),
    ipaddress.ip_network("2001::/32"),
    ipaddress.ip_network("2001:db8::/32"),
    ipaddress.ip_network("2002::/16"),
    ipaddress.ip_network("3fff::/20"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("fec0::/10"),
    ipaddress.ip_network("ff00::/8"),
    ipaddress.ip_network("fd00:ec2::254/128"),
)


def utc_now_iso() -> str:
    """Return UTC ISO-8601 timestamp compatible with Python 3.9+."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate_safe_segment(raw_value: str, field_name: str) -> str:
    """Validate path segment against traversal and unsafe characters."""
    if (
        not raw_value
        or raw_value in {".", ".."}
        or not SAFE_SEGMENT_RE.match(raw_value)
    ):
        raise ValueError(f"Unsafe path segment for {field_name}: {raw_value!r}")
    return raw_value


def ensure_within_dir(candidate_path: Path, base_dir: Path) -> Path:
    """Verify candidate_path parent resolves strictly inside base_dir."""
    resolved_base = base_dir.resolve()
    resolved_parent = candidate_path.parent.resolve()
    is_inside = (
        resolved_parent == resolved_base or resolved_base in resolved_parent.parents
    )
    if not is_inside:
        raise ValueError(f"Path escapes base directory: {candidate_path}")
    return candidate_path


def contains_bak_component(candidate_path: Path) -> bool:
    """Block any path containing a .bak component (quarantined context guard)."""
    paths_to_check = [candidate_path]
    try:
        paths_to_check.append(candidate_path.resolve())
    except OSError:
        pass
    for inspected_path in paths_to_check:
        for path_part in inspected_path.parts:
            if path_part.lower().endswith(".bak"):
                return True
    return False


def is_public_routable_ip(raw_address: str) -> bool:
    """Return True only when IP is strictly globally routable and non-special."""
    if "%" in raw_address:
        return False
    try:
        parsed_ip = ipaddress.ip_address(raw_address)
    except ValueError:
        return False
    is_site_local = getattr(parsed_ip, "is_site_local", False)
    if (
        not parsed_ip.is_global
        or parsed_ip.is_private
        or parsed_ip.is_loopback
        or parsed_ip.is_link_local
        or parsed_ip.is_multicast
        or parsed_ip.is_reserved
        or parsed_ip.is_unspecified
        or is_site_local
    ):
        return False
    if any(parsed_ip in blocked_net for blocked_net in BLOCKED_NETWORKS):
        return False
    if isinstance(parsed_ip, ipaddress.IPv6Address):
        if parsed_ip.ipv4_mapped is not None:
            return is_public_routable_ip(str(parsed_ip.ipv4_mapped))
        if parsed_ip.sixtofour is not None:
            return is_public_routable_ip(str(parsed_ip.sixtofour))
        if parsed_ip.teredo is not None:
            server_ip, client_ip = parsed_ip.teredo
            return is_public_routable_ip(str(server_ip)) and is_public_routable_ip(
                str(client_ip)
            )
    return True


def _reject_noncanonical_ipv4_hostname(hostname: str) -> None:
    """Reject octal, hex, single-int, or shortened IPv4 literals (cross-OS SSRF)."""
    if ":" in hostname:
        return
    stripped = hostname.rstrip(".")
    labels = stripped.split(".")
    if not (1 <= len(labels) <= 4):
        return
    if not all(NUMERIC_IPV4_LABEL_RE.match(label) for label in labels):
        return
    is_canonical = (
        len(labels) == 4
        and all(
            not label.lower().startswith("0x")
            and not (len(label) > 1 and label.startswith("0"))
            and int(label) <= 255
            for label in labels
        )
    )
    if not is_canonical:
        raise ValueError(f"Non-canonical numeric IPv4 hostname rejected: {hostname!r}")


def _validate_netloc_syntax(netloc: str, hostname: str) -> None:
    """Enforce strict RFC 3986 bracketed IPv6 and literal :443 port syntax."""
    if "[" in netloc or "]" in netloc:
        if (
            not netloc.startswith("[")
            or netloc.count("[") != 1
            or netloc.count("]") != 1
            or ":" not in hostname
        ):
            raise ValueError(f"Malformed bracketed IPv6 netloc: {netloc!r}")
        suffix = netloc.rsplit("]", 1)[1]
        if suffix not in ("", ":443"):
            raise ValueError(f"Malformed bracketed IPv6 netloc suffix: {netloc!r}")
        return
    if ":" in netloc:
        if netloc.count(":") != 1 or netloc.split(":", 1)[1] != "443":
            raise ValueError(f"Only literal :443 port syntax is allowed: {netloc!r}")


def _normalize_and_validate_host(hostname: str, netloc: str) -> str:
    """Validate strict ASCII IPv6 (no zone/trailing dot) or post-IDNA hostname."""
    _validate_netloc_syntax(netloc, hostname)
    if "%" in hostname:
        raise ValueError(f"Zone identifier is not allowed in host: {hostname!r}")
    if ":" in hostname:
        if not hostname.isascii():
            raise ValueError(f"Non-ASCII IPv6 literal is not allowed: {hostname!r}")
        ipv6_address = ipaddress.IPv6Address(hostname)
        if getattr(ipv6_address, "scope_id", None) is not None:
            raise ValueError(f"Zone identifier is not allowed in IPv6: {hostname!r}")
        return ipv6_address.compressed
    try:
        ascii_host = hostname.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError(f"Invalid IDNA hostname: {hostname!r}") from exc
    _reject_noncanonical_ipv4_hostname(ascii_host)
    return ascii_host


def _verify_resolved_public_ips(lookup_host: str) -> None:
    """Resolve host via DNS and reject non-public IPs or non-zero IPv6 scope_id."""
    address_records = socket.getaddrinfo(lookup_host, 443, type=socket.SOCK_STREAM)
    if not address_records:
        raise ValueError(f"Host resolved to zero addresses: {lookup_host!r}")
    for record in address_records:
        sockaddr = record[4]
        resolved_ip = str(sockaddr[0])
        if record[0] == socket.AF_INET6 and len(sockaddr) >= 4 and sockaddr[3] != 0:
            raise ValueError(
                f"Blocked non-zero IPv6 scope_id {sockaddr[3]} for {lookup_host!r}"
            )
        if not is_public_routable_ip(resolved_ip):
            raise ValueError(
                f"Blocked non-public IP {resolved_ip} for host {lookup_host!r}"
            )


def validate_https_url(raw_url: str, *, resolve_dns: bool = False) -> str:
    """Require strict https URL, port 443, no userinfo/controls, and public IPs."""
    cleaned = raw_url.strip()
    if not cleaned or "\\" in cleaned:
        raise ValueError(f"Unsafe characters in URL: {raw_url!r}")
    if any(ord(ch) <= 0x1F or ord(ch) == 0x7F or ch.isspace() for ch in cleaned):
        raise ValueError(f"Control characters or whitespace in URL: {raw_url!r}")
    parsed = urllib.parse.urlsplit(cleaned)
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError(f"Only HTTPS URLs with hostname are allowed: {raw_url!r}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(f"Userinfo is not allowed in URL: {raw_url!r}")
    if parsed.port not in (None, 443):
        raise ValueError(f"Only default HTTPS port 443 is allowed: {raw_url!r}")
    lookup_host = _normalize_and_validate_host(parsed.hostname, parsed.netloc)
    if resolve_dns:
        _verify_resolved_public_ips(lookup_host)
    return cleaned


class SafeHttpsRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Enforce HTTPS-only, bounded redirect bodies, max hops, and public IPs."""

    def __init__(self, max_hops: int = MAX_REDIRECT_HOPS) -> None:
        super().__init__()
        self.max_hops = max_hops
        self.hop_count = 0

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request:
        self.hop_count += 1
        if self.hop_count > self.max_hops:
            raise urllib.error.HTTPError(
                newurl,
                code,
                f"Exceeded max redirect hops ({self.max_hops})",
                headers,
                fp,
            )
        if any(ord(ch) <= 0x1F or ord(ch) == 0x7F for ch in newurl):
            raise ValueError(f"Control characters in redirect Location: {newurl!r}")
        resolved_target = urllib.parse.urljoin(req.full_url, newurl)
        validated_target = validate_https_url(resolved_target, resolve_dns=True)
        safe_headers = {
            key: value
            for key, value in req.header_items()
            if key.lower() not in STRIPPED_REDIRECT_HEADERS
        }
        return urllib.request.Request(  # noqa: S310 - validated HTTPS + public IP
            validated_target,
            headers=safe_headers,
            origin_req_host=req.origin_req_host,
            unverifiable=True,
            method="GET",
        )

    def http_error_302(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
    ) -> Any:
        location = headers.get("location") or headers.get("uri")
        if fp is not None:
            fp.close()
        if not location:
            raise urllib.error.HTTPError(
                req.full_url, code, f"{msg} (missing Location)", headers, None
            )
        new_req = self.redirect_request(req, None, code, msg, headers, location)
        return self.parent.open(new_req, timeout=getattr(req, "timeout", 25))

    http_error_301 = http_error_302
    http_error_303 = http_error_302
    http_error_307 = http_error_302
    http_error_308 = http_error_302


class ReadableHtmlExtractor(HTMLParser):
    """Minimal stdlib HTML-to-Markdown readable text extractor."""

    SKIPPED_TAGS = frozenset(
        {"script", "style", "noscript", "svg", "nav", "footer", "header"}
    )
    BLOCK_TAGS = frozenset(
        {
            "p",
            "div",
            "section",
            "article",
            "li",
            "tr",
            "br",
            "pre",
            "blockquote",
            "dt",
            "dd",
        }
    )
    HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.in_preformatted = False
        self.chunks: list[str] = []

    def handle_starttag(
        self, tag_name: str, attributes: list[tuple[str, str | None]]
    ) -> None:
        del attributes
        lower_tag = tag_name.lower()
        if lower_tag in self.SKIPPED_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth > 0:
            return
        if lower_tag in self.HEADING_TAGS:
            self.chunks.append("\n\n" + ("#" * int(lower_tag[1])) + " ")
        elif lower_tag == "li":
            self.chunks.append("\n- ")
        elif lower_tag == "pre":
            self.in_preformatted = True
            self.chunks.append("\n\n```\n")
        elif lower_tag == "code" and not self.in_preformatted:
            self.chunks.append("`")
        elif lower_tag in self.BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_endtag(self, tag_name: str) -> None:
        lower_tag = tag_name.lower()
        if lower_tag in self.SKIPPED_TAGS:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth > 0:
            return
        if lower_tag == "pre":
            self.in_preformatted = False
            self.chunks.append("\n```\n\n")
        elif lower_tag == "code" and not self.in_preformatted:
            self.chunks.append("`")

    def handle_data(self, raw_text: str) -> None:
        if self.skip_depth > 0:
            return
        if self.in_preformatted:
            self.chunks.append(raw_text)
        else:
            collapsed = re.sub(r"\s+", " ", raw_text)
            if collapsed.strip():
                self.chunks.append(collapsed)

    def render(self) -> str:
        return re.sub(r"\n{3,}", "\n\n", "".join(self.chunks)).strip()


def _resolve_manifest_source(raw_path: str) -> Path:
    """Resolve local manifest path with optional env-var root overrides."""
    doctree_override = os.environ.get("CRAWL_FORGE_DOCTREE_ROOT", "").strip()
    oss_override = os.environ.get("CRAWL_FORGE_OSS_MIRROR_ROOT", "").strip()
    if doctree_override and raw_path.startswith("~/githubs/freeride/"):
        relative_suffix = raw_path[len("~/githubs/freeride/") :]
        return Path(doctree_override).expanduser() / relative_suffix
    if oss_override and raw_path.startswith("~/githubs/opensource/"):
        relative_suffix = raw_path[len("~/githubs/opensource/") :]
        return Path(oss_override).expanduser() / relative_suffix
    return Path(raw_path).expanduser()


def _reconcile_symlinks(
    entries: list[dict[str, str]],
    target_dir: Path,
    name_key: str,
) -> list[dict[str, Any]]:
    target_dir.mkdir(parents=True, exist_ok=True)
    expected_names: set[str] = set()
    results: list[dict[str, Any]] = []

    for entry in entries:
        link_name = validate_safe_segment(entry[name_key], name_key)
        expected_names.add(link_name)
        source_path = _resolve_manifest_source(entry["path"])
        if contains_bak_component(source_path):
            raise ValueError(f"Quarantined .bak path is forbidden: {source_path}")
        link_path = ensure_within_dir(target_dir / link_name, target_dir)
        if not source_path.exists():
            results.append(
                {"name": link_name, "status": "MISSING_SOURCE", "source": entry["path"]}
            )
            continue
        if link_path.is_dir() and not link_path.is_symlink():
            raise IsADirectoryError(
                f"Refusing to overwrite non-symlink directory: {link_path}"
            )
        resolved_source = source_path.resolve()
        if link_path.is_symlink() and link_path.resolve() == resolved_source:
            results.append(
                {"name": link_name, "status": "LINKED", "source": entry["path"]}
            )
            continue
        if link_path.is_symlink() or link_path.exists():
            link_path.unlink()
        os.symlink(str(resolved_source), str(link_path))
        results.append({"name": link_name, "status": "LINKED", "source": entry["path"]})

    for existing_child in list(target_dir.iterdir()):
        if existing_child.name not in expected_names and existing_child.is_symlink():
            existing_child.unlink()
    return results


def _decompress_one_gzip_member(
    view: memoryview,
    cursor: int,
    pending: bytes,
    max_bytes: int,
    current_total: int,
) -> tuple[list[bytes], int, bool, int, bytes, bool]:
    """Decompress one gzip member using <=64 KiB input slices (O(N) unused_data)."""
    decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
    member_parts: list[bytes] = []
    total_output = current_total
    total_len = len(view)

    while not decompressor.eof:
        if not pending:
            if cursor >= total_len:
                break
            next_cursor = min(cursor + DECOMPRESS_CHUNK_BYTES, total_len)
            pending = bytes(view[cursor:next_cursor])
            cursor = next_cursor
        budget = (max_bytes + 1) - total_output
        if budget <= 0:
            return member_parts, total_output, True, cursor, b"", decompressor.eof
        step_limit = min(DECOMPRESS_CHUNK_BYTES, budget)
        chunk = decompressor.decompress(pending, step_limit)
        if chunk:
            member_parts.append(chunk)
            total_output += len(chunk)
            if total_output > max_bytes:
                return member_parts, total_output, True, cursor, b"", decompressor.eof
        if decompressor.eof:
            return (
                member_parts,
                total_output,
                False,
                cursor,
                decompressor.unused_data,
                True,
            )
        pending = decompressor.unconsumed_tail
    return member_parts, total_output, False, cursor, b"", decompressor.eof


def _decompress_gzip_bounded(
    raw_bytes: bytes, max_bytes: int, *, input_truncated: bool = False
) -> tuple[bytes, bool]:
    """Stream-decompress multi-member gzip in O(N) with member and byte caps."""
    if not raw_bytes:
        raise EOFError("Empty gzip stream")

    view = memoryview(raw_bytes)
    total_len = len(view)
    cursor = 0
    pending = b""
    output_parts: list[bytes] = []
    total_output = 0
    member_count = 0
    was_truncated = False

    while (cursor < total_len or pending) and total_output <= max_bytes:
        member_count += 1
        if member_count > MAX_GZIP_MEMBERS:
            raise ValueError(f"Exceeded max gzip members ({MAX_GZIP_MEMBERS})")
        parts, total_output, hit_cap, cursor, pending, reached_eof = (
            _decompress_one_gzip_member(view, cursor, pending, max_bytes, total_output)
        )
        output_parts.extend(parts)
        if hit_cap:
            was_truncated = True
            break
        if not reached_eof:
            if input_truncated:
                was_truncated = True
                break
            raise EOFError("Truncated or incomplete gzip stream")

    combined = b"".join(output_parts)
    if len(combined) > max_bytes:
        return combined[:max_bytes], True
    return combined, was_truncated


def _decode_response_bytes(
    raw_bytes: bytes,
    content_encoding: str | Sequence[str],
    *,
    input_truncated: bool = False,
) -> tuple[bytes, bool]:
    """Decode optional single-layer gzip response within MAX_DOC_RESPONSE_BYTES."""
    raw_values = (
        [content_encoding]
        if isinstance(content_encoding, str)
        else list(content_encoding)
    )
    codings = [
        token.strip().lower()
        for header_value in raw_values
        for token in header_value.split(",")
        if token.strip()
    ]
    if not codings or codings == ["identity"]:
        return raw_bytes, False
    if codings == ["gzip"]:
        return _decompress_gzip_bounded(
            raw_bytes, MAX_DOC_RESPONSE_BYTES, input_truncated=input_truncated
        )
    raise ValueError(f"Unsupported or stacked Content-Encoding: {raw_values!r}")


def _fetch_official_doc(
    doc_entry: dict[str, str], only_missing: bool
) -> dict[str, Any]:
    category = validate_safe_segment(doc_entry["category"], "category")
    slug = validate_safe_segment(doc_entry["slug"], "slug")
    output_path = ensure_within_dir(DOCS_DIR / category / f"{slug}.md", DOCS_DIR)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if only_missing and output_path.is_file():
        existing_bytes = output_path.read_bytes()
        return {
            "category": category,
            "slug": slug,
            "status": "SKIPPED_EXISTING",
            "bytes": len(existing_bytes),
            "sha256": hashlib.sha256(existing_bytes).hexdigest(),
        }

    try:
        source_url = validate_https_url(doc_entry["url"], resolve_dns=True)
        request = urllib.request.Request(  # noqa: S310 - HTTPS + public IP verified
            source_url,
            headers={
                "User-Agent": SYNC_USER_AGENT,
                "Accept-Encoding": "identity",
            },
        )
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            SafeHttpsRedirectHandler(MAX_REDIRECT_HOPS),
        )
        with opener.open(request, timeout=25) as response:
            status_code = getattr(response, "status", 200)
            content_type = response.headers.get("Content-Type", "")
            content_encodings = response.headers.get_all("Content-Encoding") or []
            raw_bytes = response.read(MAX_DOC_RESPONSE_BYTES + 1)
    except (
        urllib.error.URLError,
        http.client.HTTPException,
        TimeoutError,
        OSError,
        ValueError,
    ) as fetch_error:
        return {
            "category": category,
            "slug": slug,
            "status": "FAILED",
            "error": str(fetch_error),
        }

    is_truncated = len(raw_bytes) > MAX_DOC_RESPONSE_BYTES
    if is_truncated:
        raw_bytes = raw_bytes[:MAX_DOC_RESPONSE_BYTES]
    try:
        payload_bytes, decode_truncated = _decode_response_bytes(
            raw_bytes, content_encodings, input_truncated=is_truncated
        )
    except (OSError, EOFError, zlib.error, ValueError) as decode_error:
        return {
            "category": category,
            "slug": slug,
            "status": "FAILED",
            "error": f"Decompression failed: {decode_error}",
        }
    is_truncated = is_truncated or decode_truncated

    decoded = payload_bytes.decode("utf-8", errors="replace")
    if "text/plain" in content_type or source_url.endswith((".txt", ".md")):
        body_markdown = decoded.strip()[:MAX_SNAPSHOT_CHARS]
    else:
        extractor = ReadableHtmlExtractor()
        extractor.feed(decoded)
        body_markdown = extractor.render()[:MAX_SNAPSHOT_CHARS]

    fetched_utc = utc_now_iso()
    digest_hex = hashlib.sha256(payload_bytes).hexdigest()
    snapshot_text = (
        f"# {doc_entry['title']}\n\n"
        f"- **Source URL**: {source_url}\n"
        f"- **HTTP Status**: `{status_code}`\n"
        f"- **Fetched At (UTC)**: `{fetched_utc}`\n"
        f"- **Truncated**: `{str(is_truncated).lower()}`\n"
        f"- **Raw SHA-256**: `{digest_hex}`\n\n"
        f"---\n\n{body_markdown}\n"
    )
    output_path.write_text(snapshot_text, encoding="utf-8")
    return {
        "category": category,
        "slug": slug,
        "status": "SYNCED",
        "http_status": status_code,
        "truncated": is_truncated,
        "bytes": len(snapshot_text.encode("utf-8")),
    }


def _clone_upstream_repos(clone_entries: list[dict[str, str]]) -> list[dict[str, Any]]:
    OSS_CLONED_DIR.mkdir(parents=True, exist_ok=True)
    git_executable = shutil.which("git")
    if not git_executable:
        raise RuntimeError("git executable not found in PATH")

    results: list[dict[str, Any]] = []
    for entry in clone_entries:
        repo_name = validate_safe_segment(entry["name"], "name")
        destination = ensure_within_dir(OSS_CLONED_DIR / repo_name, OSS_CLONED_DIR)
        if destination.exists():
            results.append({"name": repo_name, "status": "EXISTS"})
            continue
        try:
            repo_url = validate_https_url(entry["url"], resolve_dns=True)
        except (OSError, ValueError) as url_error:
            results.append(
                {"name": repo_name, "status": "FAILED", "error": str(url_error)}
            )
            continue
        command = [
            git_executable,
            "-c",
            "protocol.file.allow=never",
            "-c",
            "http.followRedirects=false",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.symlinks=false",
            "clone",
            "--depth",
            "1",
            "--",
            repo_url,
            str(destination),
        ]
        try:
            completed = subprocess.run(  # noqa: S603 - hardened static arg list
                command,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            results.append(
                {"name": repo_name, "status": "FAILED", "error": "git clone timed out"}
            )
            continue
        if completed.returncode != 0:
            results.append(
                {
                    "name": repo_name,
                    "status": "FAILED",
                    "error": completed.stderr.strip()[:300],
                }
            )
        else:
            results.append({"name": repo_name, "status": "CLONED"})
    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="crawl-forge 레퍼런스 심볼릭 링크·공식 문서·오픈소스 동기화"
    )
    parser.add_argument(
        "--links",
        action="store_true",
        help="로컬 doctree 도서 및 오픈소스 미러 심볼릭 링크 생성",
    )
    parser.add_argument(
        "--docs",
        action="store_true",
        help="공식 표준·문서 마크다운 스냅샷 동기화",
    )
    parser.add_argument(
        "--clone",
        action="store_true",
        help="상류 오픈소스 얕은 클론 동기화",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="링크 + 공식 문서 + 상류 클론 전체 동기화",
    )
    parser.add_argument(
        "--only-missing",
        action="store_true",
        help="이미 동기화된 문서는 건너뜀",
    )
    parser.add_argument(
        "--allow-missing-local",
        action="store_true",
        help="CI·외부 환경에서 로컬 도서·미러 누락을 실패로 간주하지 않음",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    run_links = args.all or args.links or not (args.links or args.docs or args.clone)
    run_docs = args.all or args.docs
    run_clone = args.all or args.clone

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    report: dict[str, Any] = {
        "generated_at_utc": utc_now_iso(),
        "books": [],
        "local_oss": [],
        "docs": [],
        "upstream_oss": [],
    }
    failure_count = 0

    if run_links:
        report["books"] = _reconcile_symlinks(
            manifest.get("doctree_books", []), BOOKS_LINKED_DIR, "slug"
        )
        report["local_oss"] = _reconcile_symlinks(
            manifest.get("local_oss_links", []), OSS_LINKED_DIR, "name"
        )
        if not args.allow_missing_local:
            failure_count += sum(
                1
                for item in report["books"] + report["local_oss"]
                if item["status"] != "LINKED"
            )

    if run_docs:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = [
                executor.submit(_fetch_official_doc, doc_entry, args.only_missing)
                for doc_entry in manifest.get("official_docs", [])
            ]
            report["docs"] = [future.result() for future in futures]
        failure_count += sum(1 for item in report["docs"] if item["status"] == "FAILED")

    if run_clone:
        report["upstream_oss"] = _clone_upstream_repos(
            manifest.get("upstream_oss_clones", [])
        )
        failure_count += sum(
            1 for item in report["upstream_oss"] if item["status"] == "FAILED"
        )

    SYNC_REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"books={len(report['books'])} local_oss={len(report['local_oss'])} "
        f"docs={len(report['docs'])} upstream_oss={len(report['upstream_oss'])} "
        f"failures={failure_count}"
    )
    return 1 if failure_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
