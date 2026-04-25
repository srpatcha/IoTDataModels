#!/usr/bin/env python3
"""Tests for validate_models.py"""

import json
import os
import tempfile
import pytest
from validate_models import (
    ModelValidator,
    ValidationReport,
    ValidationIssue,
    find_model_files,
)


@pytest.fixture
def tmp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield d


def write_json(directory, filename, data):
    path = os.path.join(directory, filename)
    with open(path, "w") as f:
        json.dump(data, f)
    return path


class TestValidationReport:
    def test_add_error(self):
        report = ValidationReport()
        report.add_issue(ValidationIssue("f.json", "/", "error", "test", "msg"))
        assert report.total_errors == 1

    def test_add_warning(self):
        report = ValidationReport()
        report.add_issue(ValidationIssue("f.json", "/", "warning", "test", "msg"))
        assert report.total_warnings == 1


class TestModelValidator:
    def test_invalid_json(self, tmp_dir):
        path = os.path.join(tmp_dir, "bad.json")
        with open(path, "w") as f:
            f.write("{invalid}")
        v = ModelValidator(tmp_dir)
        v.validate_file("bad.json")
        assert v.report.total_errors >= 1

    def test_missing_swagger_fields(self, tmp_dir):
        write_json(tmp_dir, "api.json", {"swagger": "2.0"})
        v = ModelValidator(tmp_dir)
        v.validate_file("api.json")
        errs = [i for i in v.report.issues if i.category == "required_field"]
        assert len(errs) >= 1

    def test_valid_swagger(self, tmp_dir):
        write_json(tmp_dir, "api.json", {
            "swagger": "2.0",
            "info": {"title": "Test", "version": "1.0.0"},
            "paths": {}
        })
        v = ModelValidator(tmp_dir)
        v.validate_file("api.json")
        assert v.report.total_errors == 0

    def test_invalid_type(self, tmp_dir):
        write_json(tmp_dir, "model.json", {
            "type": "object",
            "properties": {
                "name": {"type": "invalid_type"}
            }
        })
        v = ModelValidator(tmp_dir)
        v.validate_file("model.json")
        errs = [i for i in v.report.issues if i.category == "type"]
        assert len(errs) >= 1

    def test_array_missing_items(self, tmp_dir):
        write_json(tmp_dir, "model.json", {
            "type": "object",
            "properties": {
                "tags": {"type": "array"}
            }
        })
        v = ModelValidator(tmp_dir)
        v.validate_file("model.json")
        warns = [i for i in v.report.issues if "items" in i.message]
        assert len(warns) >= 1

    def test_required_prop_not_defined(self, tmp_dir):
        write_json(tmp_dir, "model.json", {
            "type": "object",
            "required": ["name"],
            "properties": {}
        })
        v = ModelValidator(tmp_dir)
        v.validate_file("model.json")
        errs = [i for i in v.report.issues if "Required property" in i.message]
        assert len(errs) >= 1

    def test_naming_convention(self, tmp_dir):
        write_json(tmp_dir, "model.json", {
            "type": "object",
            "properties": {
                "BadName": {"type": "string"}
            }
        })
        v = ModelValidator(tmp_dir, naming_convention="camel")
        v.validate_file("model.json")
        infos = [i for i in v.report.issues if i.category == "naming"]
        assert len(infos) >= 1


class TestFindModelFiles:
    def test_finds_json(self, tmp_dir):
        write_json(tmp_dir, "model.json", {})
        files = find_model_files(tmp_dir)
        assert len(files) == 1

    def test_ignores_hidden(self, tmp_dir):
        write_json(tmp_dir, ".hidden.json", {})
        files = find_model_files(tmp_dir)
        assert len(files) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
