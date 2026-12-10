#!/usr/bin/env python3
"""Non-destructive health check and XMLTV derivation for an IPTV M3U."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import socket
import sys
from urllib import error, parse, request
import xml.etree.ElementTree as ET


CREDENTIAL = re.compile(
    r"^(?:username|user|password|pass|pwd|secret|auth|access[_-]?token|refresh[_-]?token|"
    r"token|api[_-]?key|authorization|key|signature|sig|jwt|session|hdnea|hdnts|"
    r"x-amz-.+|x-goog-.+|policy|key-pair-id|expires?|expiration|expire)$", re.I
)
WEB_PLAYERS = {"youtube.com", "youtu.be", "dailymotion.com", "vimeo.com", "disneyplus.com", "netflix.com"}


def checked_url(url, *, redirect=False):
    """Never redistribute credentials or follow known app/web-only pages."""
    p = parse.urlsplit(url)
    if (len(url) > 4096 or not url.isascii() or
            any(ord(c) <= 32 or ord(c) == 127 for c in url)):
        raise ValueError("URL mal formée")
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        raise ValueError("HTTPS public sans identifiants requis")
    host = p.hostname.rstrip(".").lower()
    if p.fragment or p.port not in (None, 443):
        raise ValueError("fragment ou port inattendu")
    if (any(host == site or host.endswith("." + site) for site in WEB_PLAYERS)
            or ".googlevideo.com" in host):
        raise ValueError("page/lecteur web, pas un flux IPTV réutilisable")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if ('.' not in host or not re.fullmatch(r"[a-z0-9.-]+", host) or
                host.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".onion"))):
            raise ValueError("hôte non public")
    else:
        if not ip.is_global:
            raise ValueError("adresse non publique")
    if re.search(r"\b(?:login|signin|oauth|authorize|regarder|watch)\b", p.path, re.I):
        raise ValueError("page de connexion ou de lecture, pas un flux")
    if not redirect:
        if any(CREDENTIAL.fullmatch(k) for k, _ in parse.parse_qsl(p.query, keep_blank_values=True)):
            raise ValueError("URL signée, temporaire ou avec identifiants")
        if re.search(r"/(?:token|secret|api[_-]?key|xtream|password|auth)/", p.path, re.I):
            raise ValueError("jeton ou identifiant possible dans le chemin")
        if re.search(r"/(?:live|movie|series)/[^/]+/[^/]+/\d+(?:\.|/|$)", p.path, re.I):
            raise ValueError("identifiants IPTV possibles dans le chemin")
    return p


def require_public_dns(host, *, proxy_dns=False):
    if proxy_dns and request.getproxies().get("https") and not request.proxy_bypass(host):
        # Explicit opt-in only for externally enforced proxies blocking local targets.
        return
    # DNS check for direct hosts and redirects; local services are never intended targets.
    addresses = {info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    if not addresses or any(not ipaddress.ip_address(ip.split('%')[0]).is_global for ip in addresses):
        raise ValueError("résolution non publique")


class GuardedRedirect(request.HTTPRedirectHandler):
    max_redirections = 4

    def __init__(self, proxy_dns=False):
        super().__init__()
        self.proxy_dns = proxy_dns

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        p = checked_url(newurl, redirect=True)
        require_public_dns(p.hostname, proxy_dns=self.proxy_dns)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, timeout, limit, *, redirect=False, sample=False, proxy_dns=False):
    p = checked_url(url, redirect=redirect)
    require_public_dns(p.hostname, proxy_dns=proxy_dns)
    opener = request.build_opener(GuardedRedirect(proxy_dns))
    headers = {"User-Agent": "B-TV-Health/1.0", "Accept": "*/*"}
    if sample:
        headers["Range"] = f"bytes=0-{limit - 1}"
    with opener.open(request.Request(url, headers=headers), timeout=timeout) as response:
        result = response.read(limit + 1 if not sample else limit)
        if len(result) > limit:
            raise ValueError("fichier trop volumineux")
        return result, response.geturl(), response.headers.get("Content-Type", "")


def split_extinf(text):
    quoted = False
    for i, c in enumerate(text):
        if c == '"':
            quoted = not quoted
        elif c == "," and not quoted:
            return text[:i], text[i + 1:].strip()
    raise ValueError("séparateur de titre absent")


def read_m3u(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if not lines or not lines[0].strip().startswith("#EXTM3U"):
        raise ValueError("en-tête #EXTM3U absent")
    entries, issues = [], []
    pending = None
    seen = set()
    for no, raw in enumerate(lines[1:], 2):
        line = raw.strip()
        if line.startswith("#EXTINF:"):
            if pending:
                issues.append(f"Ligne {pending['line']} : entrée sans URL")
            pending = None
            try:
                pre, title = split_extinf(line[len("#EXTINF:"):])
                attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', pre))
                pending = {"line": no, "title": title, "group": attrs.get("group-title", ""),
                           "tvg_id": attrs.get("tvg-id", ""), "vod":
                           attrs.get("type", "").lower() in {"movie", "episode", "series", "vod"}}
            except ValueError as exc:
                issues.append(f"Ligne {no} : {exc}")
        elif line.startswith(("#EXTVLCOPT:http-user-agent", "#EXTVLCOPT:http-referrer")):
            pass
        elif line.startswith(("#EXTVLCOPT:", "#KODIPROP:", "#EXTHTTP:")):
            issues.append(f"Ligne {no} : option privée ou non analysée")
        elif line and not line.startswith("#"):
            if pending is None:
                issues.append(f"Ligne {no} : URL orpheline")
                continue
            pending["url"] = line
            try:
                checked_url(line)
            except ValueError as exc:
                pending["policy"] = str(exc)
            # Never print the complete URL, even when rejected.
            pending["duplicate"] = line in seen
            seen.add(line)
            entries.append(pending)
            pending = None
    if pending:
        issues.append(f"Ligne {pending['line']} : entrée sans URL")
    if not entries:
        raise ValueError("aucune entrée M3U")
    return entries, issues


def media_magic(b):
    if len(b) >= 8 and b[4:8] in (b"ftyp", b"styp", b"moof", b"sidx", b"moov"):
        return "ISO-BMFF / MP4"
    if len(b) >= 377 and b[0] == b[188] == b[376] == 0x47:
        return "MPEG-TS"
    if b.startswith(bytes.fromhex("1a45dfa3")):
        return "WebM/Matroska"
    return None


def probe_entry(entry, timeout, proxy_dns=False):
    if "policy" in entry:
        return "exclu_du_test", entry["policy"]
    try:
        b, landed, ctype = fetch(entry["url"], timeout, 131072, sample=True, proxy_dns=proxy_dns)
        if media_magic(b):
            return "echantillon_media", media_magic(b)
        if not b.lstrip(b"\xef\xbb\xbf\r\n ").startswith(b"#EXTM3U"):
            return "pas_de_media_identifie", f"en-tête {ctype.split(';', 1)[0]}"
        h = b.decode("utf-8-sig")
        if "#EXT-X-SESSION-KEY" in h:
            return "chiffrement_annonce", "aucune clé n'est recherchée"
        links = re.findall(r"^#EXT-X-STREAM-INF[^\n]*\r?\n([^#\r\n][^\r\n]*)", h, re.M)
        if links:
            media = parse.urljoin(landed, links[0].strip())
            b, landed, _ = fetch(media, timeout, 131072, redirect=True, sample=True, proxy_dns=proxy_dns)
            if not b.lstrip(b"\xef\xbb\xbf\r\n ").startswith(b"#EXTM3U"):
                return "manifeste_fils_non_valide", "première variante illisible"
            h = b.decode("utf-8-sig")
        if re.search(r"^#EXT-X-KEY:.*METHOD=(?!NONE\b)", h, re.M):
            return "chiffrement_annonce", "aucune clé n'est recherchée"
        links = [x.strip() for x in h.splitlines() if x.strip() and not x.lstrip().startswith("#")]
        complete = "#EXT-X-ENDLIST" in h
        if not links or "#EXTINF:" not in h:
            return "manifeste_sans_segment", "aucun segment"
        if entry["vod"] and not complete:
            return "vod_non_confirmee", "pas de fin HLS annoncée"
        b, _, _ = fetch(parse.urljoin(landed, links[0]), timeout, 65536, redirect=True, sample=True, proxy_dns=proxy_dns)
        format_detected = media_magic(b)
        if not format_detected:
            return "segment_non_reconnu", "manifeste HLS présent, octets média non reconnus"
        return "echantillon_media", ("VOD HLS" if complete else "HLS en cours") + " ; " + format_detected
    except error.HTTPError as exc:
        return "restreint_ou_temporaire", f"HTTP {exc.code} ; pas de suppression"
    except (OSError, UnicodeError, ValueError):
        return "echec_a_retester", "réseau, politique, format ou délai ; pas de suppression"


def xmltv_dt(value):
    if not value or not re.fullmatch(r"\d{14}(?: [+-]\d{4})?", value):
        return None
    # XMLTV uses UTC in the absence of timezone information.
    try:
        return datetime.strptime(value if " " in value else value + " +0000", "%Y%m%d%H%M%S %z")
    except ValueError:
        return None


def guide(entries, data, now, horizon_days=7, minimum_coverage=.60):
    if data.startswith(b"\x1f\x8b"):
        from io import BytesIO
        with gzip.GzipFile(fileobj=BytesIO(data)) as i:
            data = i.read(120_000_001)
        if len(data) > 120_000_000:
            raise ValueError("guide décompressé trop volumineux")
    if re.search(rb"<!\s*(?:ENTITY|DOCTYPE)\b", data, re.I):
        raise ValueError("déclarations XML externes non admises")
    source = ET.fromstring(data)
    if source.tag != "tv":
        raise ValueError("racine XMLTV invalide")
    live_ids = {e["tvg_id"] for e in entries if e["tvg_id"] and not e["vod"] and "policy" not in e}
    if not live_ids:
        raise ValueError("aucune chaîne en direct avec tvg-id")
    stop_before = now + timedelta(days=horizon_days)
    channel_ids = {c.get("id") for c in source.findall("channel")}
    programmes = []
    covered = set()
    next_24_hours = False
    for p in source.findall("programme"):
        cid = p.get("channel")
        if cid not in live_ids or cid not in channel_ids:
            continue
        start, stop = xmltv_dt(p.get("start")), xmltv_dt(p.get("stop"))
        if not start or not stop or start >= stop:
            continue
        if stop <= now or start >= stop_before:
            continue
        if start < now + timedelta(hours=24):
            covered.add(cid)
            next_24_hours = True
        programmes.append(p)
    ratio = len(covered) / len(live_ids)
    if not programmes or not next_24_hours or ratio < minimum_coverage:
        raise ValueError(f"guide vide, périmé ou trop incomplet ({len(covered)}/{len(live_ids)} IDs couverts dans les 24 h)")
    offered_ids = {p.get("channel") for p in programmes}
    root = ET.Element("tv", {"generator-info-name": "B-TV ULTIMATE — filtrage XMLTV"})
    emitted = set()
    for c in source.findall("channel"):
        cid = c.get("id")
        if cid in offered_ids and cid not in emitted:
            root.append(c)
            emitted.add(cid)
    for p in programmes:
        root.append(p)
    raw = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return gzip.compress(raw, compresslevel=6, mtime=0), {
        "channels_with_programmes": len(offered_ids),
        "channels_with_next_24h": len(covered),
        "live_ids_declared": len(live_ids),
        "programmes": len(programmes),
        "horizon_days": horizon_days,
    }


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(data)
            handle.flush()
            temp.replace(path)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise


def refresh_file(target, data):
    if target.exists() and target.read_bytes() == data:
        return False
    if target.exists():
        old = target.read_bytes()
        digest = hashlib.sha256(old).hexdigest()[:12]
        backup = target.parent / ".versions" / (target.name + "." + digest + ".bak")
        if not backup.exists():
            atomic_write(backup, old)
    atomic_write(target, data)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("playlist", type=Path)
    ap.add_argument("--report", type=Path, default=Path("maintenance-report.json"))
    ap.add_argument("--probe", action="store_true", help="petit échantillon réseau par entrée, aucune suppression")
    ap.add_argument("--timeout", type=float, default=7)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--proxy-dns", action="store_true", help="laisser un proxy HTTPS de confiance et filtrant résoudre les hôtes")
    ap.add_argument("--epg-source", help="source XMLTV .gz locale ou URL HTTPS publique")
    ap.add_argument("--epg-out", type=Path)
    ap.add_argument("--min-coverage", type=float, default=.60)
    ap.add_argument("--horizon-days", type=int, default=7)
    args = ap.parse_args()
    if bool(args.epg_out) != bool(args.epg_source):
        ap.error("--epg-source et --epg-out sont associés")
    if not 1 <= args.jobs <= 12 or not 1 <= args.timeout <= 60:
        ap.error("jobs 1–12 et timeout 1–60")
    if not 0 < args.min_coverage <= 1 or not 1 <= args.horizon_days <= 14:
        ap.error("couverture (0,1] et horizon 1–14 jours")
    paths = [args.playlist.resolve(), args.report.resolve()]
    if args.epg_out:
        paths.append(args.epg_out.resolve())
    if len(set(paths)) != len(paths):
        ap.error("playlist, rapport et guide doivent avoir des chemins distincts")
    if args.epg_source and "://" not in args.epg_source:
        local_epg = Path(args.epg_source).resolve()
        if local_epg in paths:
            ap.error("la source EPG locale ne doit pas être écrasée")
    now = datetime.now(timezone.utc)
    previous = {}
    if args.probe and args.report.exists() and args.report.stat().st_size < 5_000_000:
        try:
            old = json.loads(args.report.read_text(encoding="utf-8"))
            previous = {e.get("reference"): e for e in old.get("results", []) if e.get("last_test_at")}
        except (ValueError, OSError, AttributeError, TypeError):
            pass
    entries, issues = read_m3u(args.playlist)
    report = {"checked_at": now.isoformat(), "playlist_sha256": hashlib.sha256(args.playlist.read_bytes()).hexdigest(),
              "entries": len(entries), "groups": dict(Counter(e["group"] for e in entries)),
              "not_checked": ["TiviMate réel", "langue des pistes", "exhaustivité de la vidéo et disponibilité locale", "droits de redistribution"],
              "issues": issues, "results": []}
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        results = ex.map(lambda e: probe_entry(e, args.timeout, args.proxy_dns) if args.probe else
                         ("exclu_du_test", e["policy"]) if "policy" in e else
                         ("syntaxe_url_ok", "pas de requête réseau"), entries)
        for entry, (status, reason) in zip(entries, results):
            result = {k: entry[k] for k in ("line", "title", "group", "tvg_id", "vod", "duplicate")} | {
                "status": status, "detail": reason,
            }
            if "policy" not in entry:
                ref = hashlib.sha256(entry["url"].encode("utf-8")).hexdigest()[:20]
                result["reference"] = ref
                if args.probe:
                    old = previous.get(ref, {})
                    result["last_test_at"] = now.isoformat()
                    if status == "echantillon_media":
                        result["consecutive_failures"] = 0
                    else:
                        streak = old.get("consecutive_failures", 0)
                        result["consecutive_failures"] = 1 + (streak if type(streak) is int and streak >= 0 else 0)
            report["results"].append(result)
    report["status_counts"] = dict(Counter(e["status"] for e in report["results"]))
    if args.probe:
        report["entries_to_review_after_three_checks"] = [e["reference"] for e in report["results"] if
                                                          e.get("consecutive_failures", 0) >= 3]
    code = 0
    if args.epg_source:
        try:
            if "://" in args.epg_source:
                payload, _, _ = fetch(args.epg_source, args.timeout, 32_000_000, proxy_dns=args.proxy_dns)
            else:
                src = Path(args.epg_source)
                if src.stat().st_size > 32_000_000:
                    raise ValueError("guide source trop volumineux")
                payload = src.read_bytes()
            filtered, stats = guide(entries, payload, now, args.horizon_days, args.min_coverage)
            stats["changed"] = refresh_file(args.epg_out, filtered)
            report["epg"] = {"status": "valide", **stats}
        except Exception as exc:
            # Network exceptions can contain private/temporary URLs; never copy them into the report.
            detail = str(exc) if type(exc) is ValueError else type(exc).__name__
            report["epg"] = {"status": "refuse", "detail": detail, "fichier_existant_conserve": args.epg_out.exists()}
            code = 2
    refresh_file(args.report, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({"entries": report["entries"], "status_counts": report["status_counts"], "epg": report.get("epg")}, ensure_ascii=False))
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(type(exc).__name__ + ": " + str(exc), file=sys.stderr)
        sys.exit(2)
