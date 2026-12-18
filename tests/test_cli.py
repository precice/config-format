import sys
from xml.etree import ElementTree

import pytest

from preciceconfigformat.cli import main


def run_formatter(monkeypatch, *paths):
    monkeypatch.setattr(sys, "argv", ["precice-config-format", *map(str, paths)])
    return main()


def test_format_and_check_again(tmp_path, monkeypatch):
    path = tmp_path / "config.xml"
    path.write_bytes(
        b'<precice-configuration><!-- Temperature --><data:scalar name="T"/>'
        b'<mesh name="Fluid"><use-data name="T"/></mesh></precice-configuration>'
    )
    assert run_formatter(monkeypatch, path) == 2
    assert (
        path.read_text()
        == """\
<?xml version="1.0" encoding="UTF-8" ?>
<precice-configuration>
  <!-- Temperature -->
  <data:scalar name="T" />

  <mesh name="Fluid">
    <use-data name="T" />
  </mesh>
</precice-configuration>
"""
    )
    assert run_formatter(monkeypatch, path) == 0


@pytest.mark.parametrize("padding", ["", "x" * 100])
def test_attribute_values_survive_formatting(tmp_path, monkeypatch, padding):
    # Exercise both the inline and the wrapped attribute layouts.
    path = tmp_path / "config.xml"
    path.write_text(
        '<precice-configuration><log><sink filter="a &lt; b &amp; &quot;c&quot;" '
        f'format="{padding}&#9;&#10;&#13;"/></log></precice-configuration>'
    )
    expected = ElementTree.parse(path).find("log/sink").attrib
    assert run_formatter(monkeypatch, path) == 2
    assert ElementTree.parse(path).find("log/sink").attrib == expected
    assert run_formatter(monkeypatch, path) == 0


@pytest.mark.parametrize(
    "content",
    [b"", b"not XML", b"<precice-configuration><mesh></precice-configuration>"],
)
def test_parse_error_leaves_input_untouched(tmp_path, monkeypatch, content):
    path = tmp_path / "config.xml"
    path.write_bytes(content)
    assert run_formatter(monkeypatch, path) == 1
    assert path.read_bytes() == content


def test_error_takes_precedence_over_changes(tmp_path, monkeypatch):
    missing = tmp_path / "missing.xml"
    valid = tmp_path / "valid.xml"
    valid.write_bytes(b"<precice-configuration/>")
    assert run_formatter(monkeypatch, missing, valid) == 1
    assert not missing.exists()
    assert run_formatter(monkeypatch, valid) == 0
