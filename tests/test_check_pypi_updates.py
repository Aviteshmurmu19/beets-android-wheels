from pathlib import Path

import httpx

from scripts.check_pypi_updates import check_updates, main


def _pypi_client(responses: dict[str, dict]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        pkg = request.url.path.split("/")[2]
        return httpx.Response(200, json=responses[pkg])

    return httpx.Client(transport=httpx.MockTransport(handler))


def _write_manifest(m: Path) -> None:
    m.write_text(
        '[packages.jellyfish]\nversion = "1.3.0"\ntargets = ["android-app"]\nimport_test = "import jellyfish"\n'
        '[packages.lap]\nversion = "0.5.14"\ntargets = ["android-app"]\nimport_test = "import lap"\n'
    )


def _responses() -> dict[str, dict]:
    return {
        "jellyfish": {
            "info": {"version": "1.4.0"},
            "urls": [{"packagetype": "sdist", "filename": "jellyfish-1.4.0.tar.gz"}],
        },
        "lap": {
            "info": {"version": "0.6.0"},
            "urls": [
                {
                    "packagetype": "bdist_wheel",
                    "filename": "lap-0.6.0-cp314-cp314-android_24_arm64_v8a.whl",
                }
            ],
        },
    }


def test_check_updates_detects_new_version_and_upstream_android_wheels(tmp_path: Path):
    m = tmp_path / "packages.toml"
    _write_manifest(m)
    client = _pypi_client(_responses())
    updates = check_updates(m, client=client)
    by_name = {u.name: u for u in updates}
    assert by_name["jellyfish"].latest_version == "1.4.0"
    assert by_name["jellyfish"].upstream_android_available is False
    assert by_name["lap"].latest_version == "0.6.0"
    assert by_name["lap"].upstream_android_available is True


def test_check_updates_omits_up_to_date_packages(tmp_path: Path):
    m = tmp_path / "packages.toml"
    _write_manifest(m)
    responses = _responses()
    responses["jellyfish"]["info"]["version"] = "1.3.0"
    responses["lap"]["info"]["version"] = "0.5.14"
    client = _pypi_client(responses)
    assert check_updates(m, client=client) == []


def test_main_apply_updates_only_candidates_without_upstream_android_wheels(
    tmp_path: Path,
):
    m = tmp_path / "packages.toml"
    _write_manifest(m)
    client = _pypi_client(_responses())
    exit_code = main(["--manifest", str(m), "--apply"], client=client)
    assert exit_code == 0
    text = m.read_text()
    assert 'version = "1.4.0"' in text
    assert 'version = "0.5.14"' in text
    assert 'version = "0.6.0"' not in text


def test_main_without_apply_leaves_manifest_unchanged(tmp_path: Path):
    m = tmp_path / "packages.toml"
    _write_manifest(m)
    before = m.read_text()
    client = _pypi_client(_responses())
    exit_code = main(["--manifest", str(m)], client=client)
    assert exit_code == 0
    assert m.read_text() == before
