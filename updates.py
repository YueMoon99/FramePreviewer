"""FramePreviewer release checks. Adapted from ZZBox's update module (MIT)."""
from dataclasses import dataclass
from http.client import HTTPException
import json
import re
from html import unescape
from urllib.error import HTTPError
from urllib.parse import quote, unquote
from urllib.request import Request, urlopen

VERSION = 'v3.0'
OWNER_REPO = 'YueMoon99/FramePreviewer'
PROJECT_URL = f'https://github.com/{OWNER_REPO}'
RELEASES_URL = f'{PROJECT_URL}/releases/latest'
API_URL = f'https://api.github.com/repos/{OWNER_REPO}/releases/latest'
TIMEOUT = 3.0
_VERSION = re.compile(r'(?<![0-9.])[vV]?(\d{1,8}(?:\.\d{1,8}){1,3})(?![0-9.])')


def parse_version(text):
    match = _VERSION.search(str(text or ''))
    return tuple(map(int, match[1].split('.'))) if match else ()


def is_newer(latest, current):
    if not latest or not current:
        return False
    length = max(len(latest), len(current))
    return latest + (0,) * (length - len(latest)) > current + (0,) * (length - len(current))


@dataclass(frozen=True)
class Release:
    tag: str
    url: str
    notes: str

    @property
    def newer(self):
        return is_newer(parse_version(self.tag), parse_version(VERSION))


def parse_release(data):
    if not isinstance(data, dict) or data.get('draft') or data.get('prerelease'):
        return None
    # Earlier FramePreviewer releases use the tag 'FramePreviewer' and a versioned title.
    tag = data.get('tag_name')
    if not isinstance(tag, str):
        return None
    parts = parse_version(tag) or parse_version(data.get('name'))
    if not parts:
        return None
    version = 'v' + '.'.join(map(str, parts))
    url = f'{PROJECT_URL}/releases/tag/{quote(tag, safe="")}' if tag else RELEASES_URL
    return Release(version, url, str(data.get('body') or ''))


def parse_release_page(url, title):
    prefix = PROJECT_URL + '/releases/tag/'
    if not url.startswith(prefix) or not url[len(prefix):]:
        return None
    return parse_release({'tag_name': unquote(url[len(prefix):]), 'name': unescape(title)})


def _official_page(timeout):
    # An anonymous API quota may be shared across an entire office. Only use the
    # same project's official latest-release redirect and title, never a mirror.
    req = Request(RELEASES_URL, headers={'User-Agent': 'FramePreviewer-UpdateCheck/' + VERSION})
    with urlopen(req, timeout=timeout) as response:
        title = re.search(r'<title>([^<]+)</title>', response.read(96 * 1024).decode('utf-8', 'replace'))
        return parse_release_page(response.geturl(), title[1] if title else '')


def fetch_latest(timeout=TIMEOUT):
    req = Request(API_URL, headers={'User-Agent': 'FramePreviewer-UpdateCheck/' + VERSION,
                                    'Accept': 'application/vnd.github+json'})
    try:
        try:
            with urlopen(req, timeout=timeout) as response:
                return parse_release(json.loads(response.read(2 * 1024 * 1024)))
        except HTTPError as exc:
            exc.close()
            if exc.code in (403, 429):
                return _official_page(timeout)
            return None
    except (OSError, ValueError, HTTPException):
        return None
