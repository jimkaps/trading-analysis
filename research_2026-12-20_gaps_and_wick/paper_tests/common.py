"""Shared helpers for the paper-test loggers. Standard library only (plus tzdata for New York time on Windows).
Public market data only: no keys, no accounts, no order code anywhere in this folder."""
import csv
import json
import math
import os
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


class NotPublished(Exception):
    """HTTP 404: the file does not exist (yet)."""


def get(url, tries=5, timeout=60):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            return urllib.request.urlopen(req, timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise NotPublished(url) from None
            err = e
        except OSError as e:
            err = e
        if k < tries - 1:
            time.sleep(2 * (k + 1))
    raise RuntimeError(f'download failed: {url} ({err})')


def get_json(url, **kw):
    return json.loads(get(url, **kw))


def write_atomic(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    os.replace(path + '.tmp', path)


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save_json(path, obj):
    write_atomic(path, json.dumps(obj, indent=1))


def load_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def save_csv(path, rows, fields):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows({k: r.get(k, '') for k in fields} for r in rows)
    os.replace(path + '.tmp', path)


def mean(x):
    return sum(x) / len(x)


def tstat(x):
    if len(x) < 3:
        return float('nan')
    m = mean(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
    return m / sd * math.sqrt(len(x)) if sd else float('nan')
