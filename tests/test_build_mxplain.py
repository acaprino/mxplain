import json
import os
from unittest.mock import patch
from zipfile import ZipFile

import pytest

from tools import build_mxplain as builder


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "ROOT", tmp_path)
    extension = tmp_path / "gemini-extension.json"
    extension.write_bytes(b'{"name":"mxplain","version":"0.1.9","description":"keep"}\n')
    output = tmp_path / "mxplain.mp"
    output.write_bytes(b"old")
    candidate = tmp_path / "build" / "mxplain.mp"
    candidate.parent.mkdir()
    with ZipFile(candidate, "w") as archive:
        archive.writestr("project.json", '{"version":"0.1.10"}')
    return candidate, output, extension


def test_gemini_takes_the_version_from_the_verified_candidate(store):
    candidate, output, extension = store
    expected = candidate.read_bytes()
    builder.save_candidate(candidate, output, extension.read_bytes())
    assert output.read_bytes() == expected
    assert json.loads(extension.read_bytes()) == {"name": "mxplain", "version": "0.1.10", "description": "keep"}


def test_separate_candidate_leaves_store_unchanged(store):
    candidate, output, extension = store
    before = extension.read_bytes()
    trial = output.with_name("trial.mp")
    builder.save_candidate(candidate, trial, None)
    assert trial.is_file() and output.read_bytes() == b"old"
    assert extension.read_bytes() == before


def test_concurrent_extension_change_is_preserved(store):
    candidate, output, extension = store
    before = extension.read_bytes()
    extension.write_bytes(b"edited")
    with pytest.raises(RuntimeError, match="extension changed"):
        builder.save_candidate(candidate, output, before)
    assert extension.read_bytes() == b"edited"
    assert output.read_bytes() == b"old"


def test_archive_replacement_failure_restores_extension(store):
    candidate, output, extension = store
    before = extension.read_bytes()
    replace = os.replace

    def fail_archive(source, target):
        if target == output:
            raise PermissionError("locked")
        replace(source, target)

    with patch.object(builder.os, "replace", fail_archive), pytest.raises(PermissionError, match="locked"):
        builder.save_candidate(candidate, output, before)
    assert extension.read_bytes() == before
    assert output.read_bytes() == b"old"
