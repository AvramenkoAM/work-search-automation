from __future__ import annotations

import hashlib


def generate_vacancy_id(url: str) -> str:
    return hashlib.md5(url.strip().encode("utf-8")).hexdigest()
