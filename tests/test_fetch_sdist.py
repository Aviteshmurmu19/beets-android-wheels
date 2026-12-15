import hashlib
from pathlib import Path

import httpx
import pytest

from scripts.fetch_sdist import fetch_sdist


def _mock_client(payload: bytes, advertised_sha: str) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/json"):
            return httpx.Response(
                200,
                json={
                    "urls": [
                        {
                            "packagetype": "sdist",
                            "filename": "jellyfish-1.3.0.tar.gz",
                            "url": "https://files.example/jellyfish-1.3.0.tar.gz",
                            "digests": {"sha256": advertised_sha},
                        }
                    ]
                },
            )
        return httpx.Response(200, content=payload)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_fetch_sdist_downloads_and_verifies_sha256(tmp_path: Path):
    data = b"valid-sdist-bytes"
    sha = hashlib.sha256(data).hexdigest()
    out = fetch_sdist(
        "jellyfish", "1.3.0", tmp_path, client=_mock_client(data, sha)
    )
    assert out == tmp_path / "jellyfish-1.3.0.tar.gz"
    assert out.read_bytes() == data


def test_fetch_sdist_rejects_bad_sha256_and_cleans_up(tmp_path: Path):
    client = _mock_client(b"corrupted-bytes", "0" * 64)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        fetch_sdist("jellyfish", "1.3.0", tmp_path, client=client)
    assert list(tmp_path.iterdir()) == []
