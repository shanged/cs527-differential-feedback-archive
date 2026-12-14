"""Bounded, non-authoritative XML root observations from candidate call sites."""

from __future__ import annotations

import json


XML_MARKER = '\n[bounded XML getroot observations; context, not an oracle verdict]\n'


def validate_xml_observations(value: object) -> list[dict]:
    if not isinstance(value, list) or len(value) > 4:
        raise ValueError('invalid XML observations')
    fields = {'source_line', 'root_tag', 'root_attribute_names', 'child_tags',
              'root_tag_truncated', 'attributes_truncated', 'children_truncated'}
    def text(item):
        return (isinstance(item, str) and 0 < len(item.encode('utf-8')) <= 80
                and all(ord(char) >= 32 and ord(char) != 127 for char in item))
    for event in value:
        if not isinstance(event, dict) or set(event) != fields \
                or type(event['source_line']) is not int or not 1 <= event['source_line'] <= 20001 \
                or not text(event['root_tag']):
            raise ValueError('invalid XML observation fields')
        for field, limit in (('root_attribute_names', 6), ('child_tags', 4)):
            if not isinstance(event[field], list) or len(event[field]) > limit \
                    or any(not text(item) for item in event[field]):
                raise ValueError('invalid XML observation names')
        if any(type(event[field]) is not bool for field in
               ('root_tag_truncated', 'attributes_truncated', 'children_truncated')):
            raise ValueError('invalid XML observation truncation flags')
    if len(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')) > 5000:
        raise ValueError('XML observations exceed byte budget')
    return value


def append_xml_observations(output: str, observations: list[dict]) -> str:
    validate_xml_observations(observations)
    # Keep complete structured observations after the bounded original output.
    original = output.encode('utf-8')[-4000:].decode('utf-8', 'replace')
    return original + XML_MARKER + json.dumps(observations, ensure_ascii=False, separators=(',', ':'))


def split_xml_observations(output: str) -> tuple[str, list[dict]]:
    if XML_MARKER not in output:
        return output, []  # Missing instrumentation is not absence of XML use.
    original, raw = output.rsplit(XML_MARKER, 1)
    if len(raw.encode('utf-8')) > 6000:
        raise ValueError('XML observation block too large')
    return original, validate_xml_observations(json.loads(raw))


# Appended only to the existing trusted v5 plugin. XML tag/attribute values are
# never returned: metadata is observed at direct candidate getroot call sites.
XML_PLUGIN_EXTENSION = r'''
import itertools as _xml_itertools
import sys as _xml_sys
import xml.etree.ElementTree as _xml_ET

_xml_tree_type = _xml_ET.ElementTree
_xml_element_type = _xml_ET.Element
_xml_original_getroot = _xml_tree_type.getroot
_xml_observations = []
_xml_configure = pytest_configure
_xml_unconfigure = pytest_unconfigure

def _xml_text(value):
    if type(value) is not str or not value:
        raise ValueError("unsupported XML name")
    prefix = value[:80]
    if any(ord(c) < 32 or ord(c) == 127 for c in prefix):
        raise ValueError("unsupported XML name")
    encoded = prefix.encode("utf-8")
    return encoded[:80].decode("utf-8", "ignore"), len(value) > 80 or len(encoded) > 80

def _xml_observed_getroot(self, *args, **kwargs):
    root = _xml_original_getroot(self, *args, **kwargs)
    try:
        frame = _xml_sys._getframe(1)
        if (len(_xml_observations) < 4 and type(root) is _xml_element_type
                and frame.f_code.co_filename == os.environ.get("DIFF_FEEDBACK_CANDIDATE_PATH")):
            if type(root.attrib) is not dict:
                raise ValueError("unsupported XML attribute mapping")
            tag, tag_cut = _xml_text(root.tag)
            attributes = [_xml_text(name) for name in _xml_itertools.islice(root.attrib, 6)]
            children = []
            for child in _xml_itertools.islice(root, 4):
                if type(child) is not _xml_element_type:
                    raise ValueError("unsupported XML child type")
                children.append(_xml_text(child.tag))
            event = {"source_line": frame.f_lineno,
                "root_tag": tag, "root_tag_truncated": tag_cut,
                "root_attribute_names": [name for name, cut in attributes],
                "attributes_truncated": len(root.attrib) > 6 or any(cut for name, cut in attributes),
                "child_tags": [name for name, cut in children],
                "children_truncated": len(root) > 4 or any(cut for name, cut in children)}
            if len(json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) <= 1200:
                _xml_observations.append(event)
    except Exception:
        # Observation failure must not replace the candidate's return value.
        pass
    return root

def pytest_configure(config):
    _xml_configure(config)
    _xml_tree_type.getroot = _xml_observed_getroot

def pytest_unconfigure(config):
    _xml_tree_type.getroot = _xml_original_getroot
    _xml_unconfigure(config)
    path = os.environ.get("DIFF_FEEDBACK_XML_PATH")
    if path:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(_xml_observations, handle, ensure_ascii=False, separators=(",", ":"))
'''


def make_xml_bootstrap(original: str) -> str:
    """Version the trusted bootstrap without changing the legacy script bytes."""
    changes = (
        ('("v1", "v2", "v5")', '("v1", "v2", "v5", "v13")', 1),
        ('evidence_profile in {"v2", "v5"}', 'evidence_profile in {"v2", "v5", "v13"}', 2),
        ('if evidence_profile == "v5":', 'if evidence_profile in {"v5", "v13"}:', 2),
        ('env["DIFF_FEEDBACK_TRACE_PATH"] = str(trace_path)',
         'env["DIFF_FEEDBACK_TRACE_PATH"] = str(trace_path)\n'
         '                env["DIFF_FEEDBACK_XML_PATH"] = str(Path(temp) / "xml-observations.json")\n'
         '                env["DIFF_FEEDBACK_CANDIDATE_PATH"] = str(test_file)', 1),
        ('        emit("result", exit_code=run.returncode,',
         '        xml_path = Path(temp) / "xml-observations.json"\n'
         '        if not xml_path.is_file() or xml_path.stat().st_size > 6000:\n'
         '            emit("infrastructure", reason="invalid_xml_evidence")\n'
         '            sys.exit(0)\n'
         '        phase_evidence["xml_observations"] = json.loads(xml_path.read_text(encoding="utf-8"))\n'
         '        emit("result", exit_code=run.returncode,', 1),
    )
    script = original
    for before, after, expected in changes:
        if script.count(before) != expected:
            raise ValueError('trusted XML bootstrap patch does not match')
        script = script.replace(before, after)
    compile(script, 'trusted-xml-bootstrap', 'exec')
    return script
