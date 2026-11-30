import json

from src.cli import main


def test_version(capsys):
    rc = main(["version"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "aged-care-digital-readiness-assessment" in out


def test_template_roundtrip(tmp_path, capsys):
    tmpl = tmp_path / "t.yaml"
    assert main(["template", "--out", str(tmpl)]) == 0
    assert tmpl.exists()
    # the emitted template should score without error
    rc = main(["run", "--responses", str(tmpl), "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["overall"]["percent"] == 0.0


def test_sample_writes_reports(tmp_path):
    out = tmp_path / "out"
    rc = main(["sample", "--out", str(out)])
    assert rc == 0
    assert (out / "assessment_report.json").exists()
    assert (out / "assessment_report.md").exists()


def test_run_invalid_file_returns_error(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("SYS01: 99\n", encoding="utf-8")
    rc = main(["run", "--responses", str(bad)])
    assert rc == 2
    assert "Error" in capsys.readouterr().err
