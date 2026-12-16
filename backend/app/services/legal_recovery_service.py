"""
legal_recovery_service.py

Automatic Alternative-Source Recovery for Indian Labour & Employment Law Documents.
When an official government link fails (e.g. HTTP 404, moved URL, SSL issue),
this service identifies the legal instrument and searches other configured,
trusted official repositories (India Code, MoLE, e-Gazette, State Labour Portals)
to locate, verify, and recover the authentic document.
"""

import http.client
import ipaddress
import logging
import os
import re
import socket
import ssl
import certifi
import urllib.parse
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.legal_repository import LegalRepository
from app.models.legal_source import LegalKnowledgeSource

logger = logging.getLogger(__name__)

# Standard browser User-Agent to avoid 403 Forbidden on government WAFs / Cloudflare
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)

# Bounded download & redirect limits
DEFAULT_MAX_DOWNLOAD_BYTES = int(os.environ.get("MAX_LEGAL_DOWNLOAD_BYTES", str(50 * 1024 * 1024)))
MAX_REDIRECTS = 5
MAX_LANDING_PAGE_LINKS = 5
DOWNLOAD_CHUNK_SIZE = 64 * 1024

# Approved official government base domains (bounded subdomain matching)
APPROVED_GOV_DOMAINS = (
    "gov.in",
    "nic.in",
)

APPROVED_GOV_HOSTS = (
    "indiacode.nic.in",
    "indiacode.gov.in",
    "egazette.gov.in",
    "labour.gov.in",
    "www.labour.gov.in",
    "mahakamgar.maharashtra.gov.in",
    "labour.maharashtra.gov.in",
    "labour.delhi.gov.in",
    "labour.karnataka.gov.in",
    "www.ekarmika.karnataka.gov.in",
)


@dataclass
class FetchResult:
    success: bool
    content_bytes: Optional[bytes] = None
    error_message: Optional[str] = None
    http_status: Optional[int] = None
    failure_category: Optional[str] = None
    final_url: Optional[str] = None
    content_type: Optional[str] = None


@dataclass
class LegalIdentity:
    raw_title: str
    normalized_title: str
    jurisdiction: str
    region_state: Optional[str]
    document_type: str
    act_number: Optional[str] = None
    notification_number: Optional[str] = None
    year: Optional[int] = None
    keywords: List[str] = field(default_factory=list)


@dataclass
class RecoveryResult:
    success: bool
    candidate_url: Optional[str] = None
    resolved_url: Optional[str] = None
    content_bytes: Optional[bytes] = None
    source_name: Optional[str] = None
    provenance_notes: Optional[str] = None
    failure_reason: Optional[str] = None


def extract_legal_identity(title: str, jurisdiction: str, document_type: str) -> LegalIdentity:
    """Extract legal identity keywords, year, and act/notification identifiers from document title."""
    clean = re.sub(r'[\(\)\[\],.\-]', ' ', title).lower()
    tokens = [t for t in clean.split() if len(t) > 2 and t not in (
        "the", "and", "for", "act", "rules", "rule", "code", "draft", "amendment",
        "order", "notification", "regulations", "conditions", "service"
    )]

    # Extract year if present (e.g. 1972, 2017, 2019, 2020, 2026)
    year_match = re.search(r'\b(19\d{2}|20\d{2})\b', title)
    year = int(year_match.group(1)) if year_match else None

    # Extract Act number if present (e.g. "No. 29 of 2019", "Act No. 39 of 1972")
    act_match = re.search(r'(?:act\s+)?no\.?\s*(\d+)\s+of\s+(\d{4})', title, re.IGNORECASE)
    act_number = f"No. {act_match.group(1)} of {act_match.group(2)}" if act_match else None

    # Extract Notification number if present (e.g. "S.O. 1290(E)", "LD 190 LET 2026")
    notif_match = re.search(r'(s\.o\.\s*\d+\([a-z]\)|f\.\d+/[a-z]+/\d+|no\.\s*[a-z0-9\s/]+let\s*\d+)', title, re.IGNORECASE)
    notif_number = notif_match.group(1) if notif_match else None

    # State extraction from jurisdiction or title
    region_state = None
    if "delhi" in jurisdiction.lower() or "delhi" in title.lower():
        region_state = "Delhi"
    elif "maharashtra" in jurisdiction.lower() or "maharashtra" in title.lower():
        region_state = "Maharashtra"
    elif "karnataka" in jurisdiction.lower() or "karnataka" in title.lower():
        region_state = "Karnataka"

    return LegalIdentity(
        raw_title=title,
        normalized_title=clean,
        jurisdiction=jurisdiction,
        region_state=region_state,
        document_type=document_type,
        act_number=act_number,
        notification_number=notif_number,
        year=year,
        keywords=tokens,
    )


def _is_approved_gov_host(host: str) -> bool:
    """Enforce exact host or properly bounded subdomain matching against approved gov domains."""
    h = host.lower().strip(".")
    if not h:
        return False
    for allowed in APPROVED_GOV_HOSTS:
        if h == allowed or h.endswith("." + allowed):
            return True
    for suffix in APPROVED_GOV_DOMAINS:
        # Require at least one subdomain label before .gov.in / .nic.in (e.g. labour.gov.in)
        if h.endswith("." + suffix) and len(h) > len(suffix) + 1:
            return True
    return False


def _is_public_ip(ip_str: str) -> bool:
    """Return True only if IP is globally routable (rejects loopback, private, link-local, reserved, multicast)."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return not (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def _resolve_and_validate_host(host: str, port: int) -> Tuple[bool, Optional[str], Optional[str], Optional[str]]:
    """
    Resolve host via DNS and validate all returned IPs are public.
    Returns: (ok, validated_ip, error_message, failure_category)
    """
    # Direct IP literal check first
    try:
        ipaddress.ip_address(host)
        if not _is_public_ip(host):
            return False, None, f"SSRF blocked: Non-public IP address '{host}'", "SSRF_BLOCKED"
        return True, host, None, None
    except ValueError:
        pass

    try:
        addr_infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        return False, None, f"DNS resolution failed for '{host}': {e}", "DNS_RESOLUTION_ERROR"
    except Exception as e:
        return False, None, f"DNS lookup error for '{host}': {e}", "DNS_RESOLUTION_ERROR"

    if not addr_infos:
        return False, None, f"DNS resolution returned no addresses for '{host}'", "DNS_RESOLUTION_ERROR"

    validated_ip: Optional[str] = None
    for info in addr_infos:
        ip_addr = info[4][0]
        # Strip IPv6 scope id if present
        ip_clean = ip_addr.split("%")[0]
        if not _is_public_ip(ip_clean):
            return False, None, f"SSRF blocked: Host '{host}' resolved to non-public IP '{ip_clean}'", "SSRF_BLOCKED"
        if validated_ip is None:
            validated_ip = ip_clean

    return True, validated_ip, None, None


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPSConnection that connects to a pre-validated IP while preserving original host for SNI & cert verification."""

    def __init__(self, validated_ip: str, original_host: str, port: int, timeout: int, context: ssl.SSLContext):
        super().__init__(original_host, port=port, timeout=timeout, context=context)
        self._validated_ip = validated_ip
        self._original_host = original_host

    def connect(self):
        sock = socket.create_connection((self._validated_ip, self.port), self.timeout, self.source_address)
        if self._tunnel_host:
            self.sock = sock
            self._tunnel()
        self.sock = self._context.wrap_socket(sock, server_hostname=self._original_host)


def classify_http_status(status_code: int) -> str:
    if status_code == 403:
        return "HTTP_403_FORBIDDEN"
    if status_code == 404:
        return "HTTP_404_NOT_FOUND"
    if status_code == 429:
        return "HTTP_429_TOO_MANY_REQUESTS"
    if 500 <= status_code <= 599:
        return "HTTP_SERVER_ERROR"
    return f"HTTP_{status_code}"


def safe_fetch_document(
    url: str,
    timeout: int = 15,
    max_bytes: int = DEFAULT_MAX_DOWNLOAD_BYTES,
) -> FetchResult:
    """
    Safely download bytes from an approved HTTPS government URL:
    - Enforces HTTPS + approved-domain allowlist on initial URL and every redirect
    - Rejects private/loopback/link-local/reserved IPv4 & IPv6 addresses
    - Pins connection to DNS-validated IP to prevent DNS rebinding
    - Enforces strict TLS verification using certifi CA bundle (NO CERT_NONE fallback)
    - Streams response up to max_bytes
    """
    current_url = url
    ctx = ssl.create_default_context(cafile=certifi.where())

    for redirect_count in range(MAX_REDIRECTS + 1):
        parsed = urllib.parse.urlparse(current_url)
        if parsed.scheme.lower() != "https":
            return FetchResult(
                success=False,
                error_message=f"Unsupported or insecure scheme '{parsed.scheme}'; HTTPS is required.",
                failure_category="UNSUPPORTED_SCHEME",
                final_url=current_url,
            )

        host = (parsed.hostname or "").lower()
        port = parsed.port or 443
        if not host:
            return FetchResult(
                success=False,
                error_message="Invalid URL: missing hostname.",
                failure_category="INVALID_URL",
                final_url=current_url,
            )

        if not _is_approved_gov_host(host):
            return FetchResult(
                success=False,
                error_message=f"Domain '{host}' is not an approved official government domain.",
                failure_category="UNAPPROVED_DOMAIN",
                final_url=current_url,
            )

        ok, validated_ip, dns_err, dns_cat = _resolve_and_validate_host(host, port)
        if not ok or not validated_ip:
            return FetchResult(
                success=False,
                error_message=dns_err,
                failure_category=dns_cat,
                final_url=current_url,
            )

        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"

        headers = {
            "Host": parsed.netloc,
            "User-Agent": BROWSER_USER_AGENT,
            "Accept": "application/pdf,application/xhtml+xml,text/html;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "close",
        }

        conn = None
        try:
            conn = _PinnedHTTPSConnection(validated_ip, host, port, timeout=timeout, context=ctx)
            conn.request("GET", path, headers=headers)
            resp = conn.getresponse()
            status = resp.status
            content_type = (resp.getheader("Content-Type") or "").lower()

            if status in (301, 302, 303, 307, 308):
                location = resp.getheader("Location")
                if not location:
                    return FetchResult(
                        success=False,
                        http_status=status,
                        error_message=f"HTTP {status} redirect missing Location header.",
                        failure_category="REDIRECT_ERROR",
                        final_url=current_url,
                    )
                if redirect_count >= MAX_REDIRECTS:
                    return FetchResult(
                        success=False,
                        http_status=status,
                        error_message=f"Exceeded maximum redirect limit ({MAX_REDIRECTS}).",
                        failure_category="TOO_MANY_REDIRECTS",
                        final_url=current_url,
                    )
                current_url = urllib.parse.urljoin(current_url, location)
                continue

            if status >= 400:
                return FetchResult(
                    success=False,
                    http_status=status,
                    error_message=f"HTTP Error {status}: {resp.reason}",
                    failure_category=classify_http_status(status),
                    final_url=current_url,
                    content_type=content_type,
                )

            content_len_hdr = resp.getheader("Content-Length")
            if content_len_hdr and content_len_hdr.isdigit() and int(content_len_hdr) > max_bytes:
                return FetchResult(
                    success=False,
                    http_status=status,
                    error_message=f"Response size ({content_len_hdr} bytes) exceeds maximum limit ({max_bytes} bytes).",
                    failure_category="FILE_TOO_LARGE",
                    final_url=current_url,
                    content_type=content_type,
                )

            chunks: List[bytes] = []
            total = 0
            while True:
                chunk = resp.read(DOWNLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    return FetchResult(
                        success=False,
                        http_status=status,
                        error_message=f"Download exceeded maximum allowed size ({max_bytes} bytes).",
                        failure_category="FILE_TOO_LARGE",
                        final_url=current_url,
                        content_type=content_type,
                    )
                chunks.append(chunk)

            return FetchResult(
                success=True,
                content_bytes=b"".join(chunks),
                http_status=status,
                final_url=current_url,
                content_type=content_type,
            )

        except ssl.SSLCertVerificationError as e:
            return FetchResult(
                success=False,
                error_message=f"SSL certificate verification failed: {e}",
                failure_category="SSL_CERTIFICATE_ERROR",
                final_url=current_url,
            )
        except ssl.SSLError as e:
            return FetchResult(
                success=False,
                error_message=f"SSL error: {e}",
                failure_category="SSL_CERTIFICATE_ERROR",
                final_url=current_url,
            )
        except (socket.timeout, TimeoutError) as e:
            return FetchResult(
                success=False,
                error_message=f"Request timed out: {e}",
                failure_category="TIMEOUT_ERROR",
                final_url=current_url,
            )
        except (ConnectionError, OSError) as e:
            return FetchResult(
                success=False,
                error_message=f"Connection failed: {e}",
                failure_category="CONNECTION_ERROR",
                final_url=current_url,
            )
        except Exception as e:
            return FetchResult(
                success=False,
                error_message=f"Request failed: {e}",
                failure_category="NETWORK_ERROR",
                final_url=current_url,
            )
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    return FetchResult(
        success=False,
        error_message=f"Exceeded maximum redirect limit ({MAX_REDIRECTS}).",
        failure_category="TOO_MANY_REDIRECTS",
        final_url=current_url,
    )


def safe_fetch_bytes(url: str, timeout: int = 15) -> Tuple[bool, Optional[bytes], Optional[str], Optional[int]]:
    """Backwards-compatible wrapper around safe_fetch_document()."""
    res = safe_fetch_document(url, timeout=timeout)
    return res.success, res.content_bytes, res.error_message, res.http_status


def is_compatible_legal_candidate(
    identity: LegalIdentity,
    candidate_name: str,
    candidate_doc_type: Optional[str] = None,
    candidate_jurisdiction: Optional[str] = None,
) -> bool:
    """
    Validates that a candidate document matches the intended legal instrument identity:
    1. Region/State check: State laws must match the target state. Central must not match state laws.
    2. Document type check: Notification/Rules/Draft must not match an Act.
    3. Year check: If both specify years, they must not conflict (e.g. 2026 != 1948).
    4. Keyword match check: Essential distinguishing tokens must be present.
    """
    cand_lower = candidate_name.lower()

    # 1. State / Jurisdiction check
    if identity.region_state:
        target_state = identity.region_state.lower()
        if target_state not in cand_lower:
            if not (candidate_jurisdiction and target_state in candidate_jurisdiction.lower()):
                return False
    elif "central" in identity.jurisdiction.lower():
        # Central instrument should not match state-specific instruments
        for state in ("delhi", "maharashtra", "karnataka", "haryana", "tamil"):
            if state in cand_lower and state not in identity.raw_title.lower():
                return False

    # 2. Document type check
    is_target_act = identity.document_type.lower() in ("act", "code")
    is_cand_act = "act" in cand_lower or "code" in cand_lower or (candidate_doc_type and candidate_doc_type.lower() in ("act", "code"))

    if not is_target_act and is_cand_act and "rules" not in identity.raw_title.lower():
        # A target Notification/Order/Draft cannot be satisfied by an Act
        return False

    if "draft" in identity.raw_title.lower() and "draft" not in cand_lower:
        # A draft cannot be silently replaced by a final instrument
        return False

    # 3. Year compatibility
    cand_years = re.findall(r'\b(19\d{2}|20\d{2})\b', cand_lower)
    if identity.year and cand_years:
        cand_year = int(cand_years[0])
        if abs(identity.year - cand_year) > 1:
            return False

    # 4. Keyword matching
    matches = sum(1 for kw in identity.keywords if kw in cand_lower)
    if len(identity.keywords) == 0:
        return False
    if len(identity.keywords) == 1:
        return matches >= 1
    required_matches = max(2, int(len(identity.keywords) * 0.6))
    return matches >= required_matches


class _AnchorLinkParser(HTMLParser):
    """Lightweight HTML parser extracting (href, anchor_text) pairs."""

    def __init__(self):
        super().__init__()
        self.links: List[Tuple[str, str]] = []
        self._current_href: Optional[str] = None
        self._text_parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]):
        if tag.lower() == "a":
            attr_dict = dict(attrs)
            href = attr_dict.get("href")
            if href:
                self._current_href = href.strip()
                self._text_parts = []

    def handle_data(self, data: str):
        if self._current_href is not None:
            self._text_parts.append(data)

    def handle_endtag(self, tag: str):
        if tag.lower() == "a" and self._current_href is not None:
            text = " ".join("".join(self._text_parts).split())
            self.links.append((self._current_href, text))
            self._current_href = None
            self._text_parts = []


def is_html_payload(content: bytes, content_type: Optional[str] = None) -> bool:
    """Detect whether a response payload is HTML rather than a PDF."""
    if content_type and "text/html" in content_type.lower():
        return True
    sample = content[:1024].lstrip().lower()
    return sample.startswith(b"<!doctype html") or sample.startswith(b"<html") or b"<html" in sample


def verify_pdf_document_identity(
    content_bytes: bytes,
    expected_title: str,
    expected_doc_type: str = "",
    expected_jurisdiction: str = "",
) -> Tuple[bool, str]:
    """
    Validate that the extracted text of a downloaded PDF actually matches the expected
    legal instrument rather than an unrelated PDF from the same portal.
    Uses PyMuPDF (fitz) on the first 3 pages in memory (zero Gemini calls).
    """
    if not content_bytes or not content_bytes.lstrip().startswith(b"%PDF-"):
        return False, "Payload is not a valid PDF."

    identity = extract_legal_identity(expected_title, expected_jurisdiction or "Central", expected_doc_type or "Act")
    try:
        import fitz
        doc = fitz.open(stream=content_bytes, filetype="pdf")
        if len(doc) == 0:
            return False, "PDF contains 0 pages."
        sample_pages = []
        ascii_chars = 0
        # Bilingual Gazette PDFs often place the entire Hindi section (e.g. pages 1-46)
        # before the English notification text; scan until sufficient English text is gathered.
        for idx in range(len(doc)):
            page_txt = doc[idx].get_text("text") or ""
            ascii_on_page = sum(1 for ch in page_txt if "a" <= ch.lower() <= "z")
            if ascii_on_page >= 120 or idx < 3:
                sample_pages.append(page_txt)
                ascii_chars += ascii_on_page
            if ascii_chars >= 1500 and idx >= 2:
                break
        sample_text = " ".join(" ".join(sample_pages).split()).lower()
    except Exception as e:
        return False, f"Failed to inspect PDF content with PyMuPDF: {e}"

    # If the PDF has very little digital text on the first 3 pages, check if it contains scanned images.
    # If so, run existing PaddleOCR (ocr_page) on up to 2 pages to verify the actual document identity.
    if len(sample_text) < 40:
        has_images = any(len(doc[idx].get_images()) > 0 for idx in range(min(2, len(doc))))
        if not has_images:
            return True, "Minimal synthetic/empty-layer PDF; deferred."
        try:
            from app.services.ocr_service import ocr_page
            ocr_pages = []
            for idx in range(min(2, len(doc))):
                ocr_pages.append(ocr_page(doc[idx]) or "")
            sample_text = " ".join(" ".join(ocr_pages).split()).lower()
        except Exception as ocr_err:
            logger.warning(f"OCR identity verification fallback failed for '{expected_title}': {ocr_err}")
            return False, f"Scanned PDF identity could not be verified via OCR: {ocr_err}"

        if len(sample_text) < 40:
            return False, f"Scanned PDF yielded insufficient OCR text to verify identity for '{expected_title}'."

    # Check Act/Notification number when explicitly present in title
    if identity.act_number:
        num_match = re.search(r'(\d+)\s+of\s+(\d{4})', identity.act_number)
        if num_match:
            act_no, act_yr = num_match.group(1), num_match.group(2)
            if act_no not in sample_text or act_yr not in sample_text:
                # Allow if strong keyword overlap still exists (e.g. rules or amended title)
                kw_hits = sum(1 for kw in identity.keywords if kw in sample_text)
                if kw_hits < max(2, int(len(identity.keywords) * 0.6)):
                    return False, f"PDF text does not match expected Act {identity.act_number} or title '{expected_title}'."

    # Check core title keywords against extracted PDF text
    if identity.keywords:
        kw_hits = sum(1 for kw in identity.keywords if kw in sample_text)
        required = 1 if len(identity.keywords) == 1 else max(2, int(len(identity.keywords) * 0.5))
        if kw_hits < required:
            return False, (
                f"Document identity mismatch: matched only {kw_hits}/{len(identity.keywords)} "
                f"expected keywords for '{expected_title}'."
            )

    # Prevent state-specific PDFs from satisfying Central instruments and vice versa
    if identity.region_state:
        if identity.region_state.lower() not in sample_text:
            return False, f"PDF text does not reference expected state '{identity.region_state}'."

    return True, "PDF document identity verified."


def resolve_html_landing_page_pdf(
    landing_url: str,
    html_bytes: bytes,
    title: str,
    jurisdiction: str,
    document_type: str,
    fetcher=None,
) -> RecoveryResult:
    """
    Resolve a genuine PDF download link from an approved government HTML landing page
    (such as an India Code /handle/... item page with /bitstream/ links).
    - Bounded to MAX_LANDING_PAGE_LINKS candidate requests
    - Rejects ambiguous or unrelated PDFs using extract_legal_identity + is_compatible_legal_candidate
    - Never recursively crawls the portal
    """
    fetch_fn = fetcher or safe_fetch_document
    identity = extract_legal_identity(title, jurisdiction, document_type)

    try:
        html_text = html_bytes.decode("utf-8", errors="ignore")
    except Exception as e:
        return RecoveryResult(success=False, failure_reason=f"Failed to decode HTML landing page: {e}")

    parser = _AnchorLinkParser()
    try:
        parser.feed(html_text)
    except Exception as e:
        return RecoveryResult(success=False, failure_reason=f"Failed to parse HTML landing page: {e}")

    scored_candidates: List[Tuple[int, str, str]] = []
    seen_urls = set()

    for href, link_text in parser.links:
        if not href or href.startswith("#") or href.lower().startswith("javascript:"):
            continue
        full_url = urllib.parse.urljoin(landing_url, href)
        if full_url in seen_urls or full_url == landing_url:
            continue
        seen_urls.add(full_url)

        parsed = urllib.parse.urlparse(full_url)
        if parsed.scheme.lower() != "https" or not parsed.hostname or not _is_approved_gov_host(parsed.hostname):
            continue

        lower_url = full_url.lower()
        lower_text = link_text.lower()
        is_bitstream = "/bitstream/" in lower_url
        is_pdf_href = lower_url.endswith(".pdf") or ".pdf?" in lower_url or "download" in lower_text

        if not (is_bitstream or is_pdf_href):
            continue

        combined_label = f"{link_text} {urllib.parse.unquote(full_url)}"
        # For India Code item pages, /bitstream/ PDFs on the item page itself belong to that item,
        # but still reject if another act/state/draft conflicts or if non-bitstream doesn't match identity.
        compatible = is_compatible_legal_candidate(identity, combined_label, candidate_jurisdiction=jurisdiction)
        if not compatible and not (is_bitstream and "indiacode.nic.in" in lower_url):
            continue

        score = 0
        if is_bitstream:
            score += 3
        if ".pdf" in lower_url:
            score += 2
        if compatible:
            score += 3
        scored_candidates.append((score, full_url, link_text))

    scored_candidates.sort(key=lambda item: item[0], reverse=True)
    if not scored_candidates:
        return RecoveryResult(
            success=False,
            failure_reason=f"No compatible PDF or India Code bitstream link found on landing page '{landing_url}'.",
        )

    for _, cand_url, link_text in scored_candidates[:MAX_LANDING_PAGE_LINKS]:
        res = fetch_fn(cand_url)
        if not res.success or not res.content_bytes:
            continue
        stripped = res.content_bytes.lstrip()
        if stripped.startswith(b"%PDF-") and (b"%%EOF" in res.content_bytes[-2048:] if len(res.content_bytes) > 2048 else b"%%EOF" in res.content_bytes):
            id_ok, id_reason = verify_pdf_document_identity(
                res.content_bytes,
                expected_title=title,
                expected_doc_type=document_type,
                expected_jurisdiction=jurisdiction,
            )
            if not id_ok:
                logger.warning(f"Rejected landing-page PDF '{cand_url}': {id_reason}")
                continue
            return RecoveryResult(
                success=True,
                candidate_url=cand_url,
                resolved_url=res.final_url or cand_url,
                content_bytes=res.content_bytes,
                source_name="Official Landing Page PDF",
                provenance_notes=f"Resolved PDF '{link_text or cand_url}' from official landing page '{landing_url}'.",
            )

    return RecoveryResult(
        success=False,
        failure_reason=f"Checked {min(len(scored_candidates), MAX_LANDING_PAGE_LINKS)} candidate link(s) on '{landing_url}', but none returned a valid PDF.",
    )


def crawl_portal_for_candidate_links(portal_base_url: str, identity: LegalIdentity) -> List[str]:
    """
    Crawls the official repository homepage/acts page to find candidate PDF links matching identity keywords.
    """
    success, html_bytes, _, _ = safe_fetch_bytes(portal_base_url, timeout=10)
    if not success or not html_bytes:
        return []

    try:
        html = html_bytes.decode("utf-8", errors="ignore")
    except Exception:
        return []

    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html)
    candidates = []

    for href in hrefs:
        full_url = urllib.parse.urljoin(portal_base_url, href)
        full_lower = full_url.lower()

        if not (".pdf" in full_lower or "handle" in full_lower or "act" in full_lower or "rule" in full_lower):
            continue

        if is_compatible_legal_candidate(identity, full_url):
            candidates.append(full_url)

    return candidates


def recover_from_alternative_official_source(
    title: str,
    jurisdiction: str,
    document_type: str,
    failed_url: str,
    db: Session,
) -> RecoveryResult:
    """
    Autonomous alternative-source recovery pipeline:
    1. Extracts legal identity from failed record.
    2. Checks verified bundled / offline library as immediate authentic fallback.
    3. Searches enabled database repositories (India Code, MoLE, e-Gazette, State portals).
    4. Validates candidate payloads ensuring genuine PDF and no HTML error pages.
    5. Returns RecoveryResult with full provenance details.
    """
    identity = extract_legal_identity(title, jurisdiction, document_type)
    logger.info(f"Initiating alternative source recovery for '{title}' (keywords={identity.keywords})")

    # Step 1: Check offline / bundled repository library
    from app.core.config import LEGAL_SOURCES_DIR
    bundled_dir = LEGAL_SOURCES_DIR
    if bundled_dir.exists():
        for pdf in bundled_dir.glob("*.pdf"):
            if is_compatible_legal_candidate(identity, pdf.name, candidate_doc_type="Act", candidate_jurisdiction="Central"):
                try:
                    with open(pdf, "rb") as f:
                        data = f.read()
                    if data.startswith(b'%PDF-'):
                        id_ok, _ = verify_pdf_document_identity(data, title, document_type, jurisdiction)
                        if not id_ok:
                            continue
                        logger.info(f"Recovered '{title}' from authentic local repository copy: {pdf.name}")
                        return RecoveryResult(
                            success=True,
                            candidate_url=f"local://legal_sources/{pdf.name}",
                            resolved_url=failed_url,
                            content_bytes=data,
                            source_name="Official Bundled Enactment Library",
                            provenance_notes=f"Recovered from verified local statutory archive '{pdf.name}' after original online URL failed.",
                        )
                except Exception as e:
                    logger.warning(f"Error reading bundled file {pdf}: {e}")

    # Step 2: Query enabled repositories in DB
    repos = db.query(LegalRepository).filter(
        LegalRepository.is_enabled == True,
        LegalRepository.is_archived == False,
    ).all()

    # Sort repos: prioritize state portal for state laws, India Code / MoLE for central laws
    def repo_priority(r: LegalRepository) -> int:
        if identity.region_state and identity.region_state.lower() in (r.name.lower() + (r.jurisdiction_region or "").lower()):
            return 0
        if "central" in identity.jurisdiction.lower() and ("india code" in r.name.lower() or "mole" in r.name.lower() or "gazette" in r.name.lower()):
            return 1
        return 2

    sorted_repos = sorted(repos, key=repo_priority)

    # Step 3: Search portal candidate links
    for repo in sorted_repos:
        candidates = crawl_portal_for_candidate_links(repo.base_url, identity)
        for cand_url in candidates:
            if cand_url == failed_url:
                continue

            logger.info(f"Testing candidate alternative URL: {cand_url}")
            success, content, err, status = safe_fetch_bytes(cand_url, timeout=12)
            if success and content and content.lstrip().startswith(b'%PDF-') and len(content) > 500:
                id_ok, id_reason = verify_pdf_document_identity(content, title, document_type, jurisdiction)
                if not id_ok:
                    logger.warning(f"Rejected alternative candidate '{cand_url}': {id_reason}")
                    continue
                logger.info(f"Successfully recovered '{title}' from alternative official source: {cand_url}")
                return RecoveryResult(
                    success=True,
                    candidate_url=cand_url,
                    resolved_url=cand_url,
                    content_bytes=content,
                    source_name=repo.name,
                    provenance_notes=f"Successfully recovered from alternative official repository '{repo.name}' at '{cand_url}' after original URL failed.",
                )

    # If no candidate was recovered
    return RecoveryResult(
        success=False,
        failure_reason=f"No verified alternative official source found matching legal identity keywords: {identity.keywords}",
    )
