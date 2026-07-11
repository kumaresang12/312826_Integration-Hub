"""Ontology Template Converter — upload Excel/CSV/JSON → download OWL or Turtle.

Accepts three template formats:
  • JSON  (.json) — structured {ontology, classes, object_properties, data_properties}
  • CSV   (.csv)  — flat rows with a ``type`` column
                    (meta / class / object_property / data_property)
  • Excel (.xlsx) — four sheets: Ontology, Classes, ObjectProperties, DataProperties

Outputs either:
  • OWL/RDF XML  (.owl) — standard W3C RDF/XML serialisation (rdflib "xml")
  • Turtle       (.ttl) — compact, human-readable Turtle (rdflib "turtle")

The resulting file can be directly attached to any EM collection via
``POST /api/v1/collections/{id}/ontology`` to guide graph extraction
during cognify (``vector_graph`` store-type documents).

Endpoints
---------
POST /api/v1/ontology/convert
    Upload a filled template → receive converted OWL / Turtle.

GET /api/v1/ontology/templates/{fmt}
    Download a sample template in the requested format (json / csv / excel).
"""

from __future__ import annotations

import csv
import io
import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Literal

# Valid OWL / RDF local name: must start with a letter or underscore,
# followed by letters, digits, underscores, hyphens, or dots.
# Rejects blank values, hint strings, and anything with spaces.
_SAFE_LOCAL_NAME_RE = re.compile(r"^[A-Za-z_][\w\-\.]*$")

# Accepted MIME types and extensions
_ALLOWED_EXTENSIONS = {".json", ".csv", ".xlsx", ".xls"}
_MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def _is_safe_name(name: str) -> bool:
    """Return True when *name* is a valid RDF local name (safe URI fragment)."""
    return bool(name and _SAFE_LOCAL_NAME_RE.match(name))


# ── Validation result container ───────────────────────────────────────

@dataclass
class _ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """True when there are no blocking errors."""
        return len(self.errors) == 0

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ontology", tags=["ontology-converter"])


# ── XSD type resolution ───────────────────────────────────────────────
_XSD_BASE = "http://www.w3.org/2001/XMLSchema#"

_XSD_TYPES: dict[str, str] = {
    "xsd:string":   _XSD_BASE + "string",
    "xsd:integer":  _XSD_BASE + "integer",
    "xsd:int":      _XSD_BASE + "integer",
    "xsd:float":    _XSD_BASE + "float",
    "xsd:double":   _XSD_BASE + "double",
    "xsd:boolean":  _XSD_BASE + "boolean",
    "xsd:date":     _XSD_BASE + "date",
    "xsd:datetime": _XSD_BASE + "dateTime",
    "xsd:dateTime": _XSD_BASE + "dateTime",
    "xsd:decimal":  _XSD_BASE + "decimal",
    "xsd:anyuri":   _XSD_BASE + "anyURI",
    "xsd:anyURI":   _XSD_BASE + "anyURI",
    # short aliases (no prefix)
    "string":   _XSD_BASE + "string",
    "integer":  _XSD_BASE + "integer",
    "int":      _XSD_BASE + "integer",
    "float":    _XSD_BASE + "float",
    "double":   _XSD_BASE + "double",
    "boolean":  _XSD_BASE + "boolean",
    "date":     _XSD_BASE + "date",
    "datetime": _XSD_BASE + "dateTime",
    "decimal":  _XSD_BASE + "decimal",
}


def _xsd_uri(val: str | None) -> str:
    """Resolve a user-supplied range string to a full XSD URI.

    Falls back to xsd:string for unknown / blank values so the output
    is always a valid OWL datatype property range.
    """
    v = (val or "xsd:string").strip()
    return _XSD_TYPES.get(v, _XSD_TYPES.get(v.lower(), _XSD_BASE + "string"))


# ── Normalised internal schema ────────────────────────────────────────
# All three parsers produce this dict:
# {
#   "ontology": {prefix, base_uri, title},
#   "classes": [{name, label, comment, subclass_of}],
#   "object_properties": [{name, label, comment, domain, range}],
#   "data_properties":   [{name, label, comment, domain, range}],
# }


def _parse_json(raw: bytes) -> dict[str, Any]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("JSON must be a top-level object.")
    # Structural check — warn about unrecognised top-level keys
    known_keys = {"ontology", "classes", "object_properties", "data_properties"}
    unknown = set(data.keys()) - known_keys
    if unknown:
        raise ValueError(
            f"JSON contains unrecognised top-level keys: {sorted(unknown)}. "
            f"Expected keys: {sorted(known_keys)}."
        )
    for section in ("classes", "object_properties", "data_properties"):
        val = data.get(section)
        if val is not None and not isinstance(val, list):
            raise ValueError(f"JSON key '{section}' must be a list, got {type(val).__name__}.")
    return data


def _parse_csv(raw: bytes) -> dict[str, Any]:
    """Parse the flat CSV template.

    Expected columns (order-independent):
        type, name, label, comment, subclass_of, domain, range
    ``type`` values: meta | class | object_property | data_property
    ``meta`` rows: name = key (prefix / base_uri / title), label = value
    """
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    # Validate required columns exist
    if reader.fieldnames is None:
        raise ValueError("CSV file appears to be empty or has no header row.")
    lower_fields = [f.lower().strip() for f in reader.fieldnames]
    if "type" not in lower_fields:
        raise ValueError(
            "CSV is missing the required 'type' column. "
            "Expected columns: type, name, label, comment, subclass_of, domain, range. "
            "Download the sample template to see the correct format."
        )
    if "name" not in lower_fields:
        raise ValueError(
            "CSV is missing the required 'name' column. "
            "Expected columns: type, name, label, comment, subclass_of, domain, range."
        )

    meta: dict[str, str] = {}
    classes: list[dict[str, str]] = []
    obj_props: list[dict[str, str]] = []
    data_props: list[dict[str, str]] = []

    for row in reader:
        rtype = (row.get("type") or "").strip().lower()
        name = (row.get("name") or "").strip()
        if not rtype or not name:
            continue

        label = (row.get("label") or "").strip()
        comment = (row.get("comment") or "").strip()
        subclass_of = (row.get("subclass_of") or "").strip()
        domain = (row.get("domain") or "").strip()
        rng = (row.get("range") or "").strip()

        if rtype == "meta":
            # meta row: name=key, label=value
            meta[name] = label or rng or comment
        elif rtype == "class":
            classes.append(
                {"name": name, "label": label, "comment": comment, "subclass_of": subclass_of}
            )
        elif rtype in ("object_property", "objectproperty", "op"):
            obj_props.append(
                {"name": name, "label": label, "comment": comment, "domain": domain, "range": rng}
            )
        elif rtype in ("data_property", "dataproperty", "dp"):
            data_props.append(
                {"name": name, "label": label, "comment": comment, "domain": domain, "range": rng}
            )

    return {
        "ontology": {
            "prefix": meta.get("prefix", "ex"),
            "base_uri": meta.get("base_uri", "http://example.org/ontology#"),
            "title": meta.get("title", ""),
        },
        "classes": classes,
        "object_properties": obj_props,
        "data_properties": data_props,
    }


def _parse_excel(raw: bytes) -> dict[str, Any]:
    """Parse the multi-sheet Excel template.

    Expected sheets (case/space-insensitive):
        Ontology          — key / value / description rows
        Classes           — name / label / comment / subclass_of
        ObjectProperties  — name / label / comment / domain / range
        DataProperties    — name / label / comment / domain / range
    """
    try:
        import openpyxl  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "openpyxl is required for Excel parsing. "
            "Run: pip install openpyxl"
        ) from exc

    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)

    def _normalise_sheet_name(n: str) -> str:
        return n.lower().replace(" ", "").replace("_", "")

    def _sheet_rows(canonical: str) -> list[dict[str, str]]:
        """Return dicts keyed by lowercased headers for the first matching sheet."""
        for sname in wb.sheetnames:
            if _normalise_sheet_name(sname) == _normalise_sheet_name(canonical):
                ws = wb[sname]
                rows = list(ws.rows)
                if not rows:
                    return []
                headers = [str(c.value or "").strip().lower() for c in rows[0]]
                out: list[dict[str, str]] = []
                for row in rows[1:]:
                    vals = [str(c.value or "").strip() for c in row]
                    if all(not v for v in vals):
                        continue
                    # Skip hint / comment rows (first cell starts with "#")
                    if vals and vals[0].startswith("#"):
                        continue
                    out.append(dict(zip(headers, vals)))
                return out
        return []

    # ── Ontology metadata ──
    meta: dict[str, str] = {}
    for r in _sheet_rows("Ontology"):
        k = (r.get("key") or r.get("setting") or "").strip().lower()
        v = (r.get("value") or "").strip()
        if k and v:
            meta[k] = v

    def _prop_rows(sheet: str, extra_cols: list[str]) -> list[dict[str, str]]:
        out = []
        for r in _sheet_rows(sheet):
            name = (r.get("name") or "").strip()
            if not name:
                continue
            item: dict[str, str] = {
                "name": name,
                "label": (r.get("label") or "").strip(),
                "comment": (r.get("comment") or r.get("description") or "").strip(),
            }
            for col in extra_cols:
                item[col] = (r.get(col) or "").strip()
            out.append(item)
        return out

    # Validate at least one content sheet exists
    normalised_sheets = {_normalise_sheet_name(s) for s in wb.sheetnames}
    content_sheets = {"classes", "objectproperties", "dataproperties"}
    if not normalised_sheets.intersection(content_sheets):
        raise ValueError(
            f"Excel workbook has no recognised content sheets. "
            f"Found sheets: {wb.sheetnames}. "
            f"Expected: Classes, ObjectProperties, DataProperties. "
            f"Download the sample Excel template to see the correct structure."
        )

    return {
        "ontology": {
            "prefix": meta.get("prefix", "ex"),
            "base_uri": meta.get("base_uri", "http://example.org/ontology#"),
            "title": meta.get("title", ""),
        },
        "classes": _prop_rows("Classes", ["subclass_of"]),
        "object_properties": _prop_rows("ObjectProperties", ["domain", "range"]),
        "data_properties": _prop_rows("DataProperties", ["domain", "range"]),
    }

    # Validate at least one content sheet exists
    normalised_sheets = {_normalise_sheet_name(s) for s in wb.sheetnames}
    content_sheets = {"classes", "objectproperties", "dataproperties"}
    if not normalised_sheets.intersection(content_sheets):
        raise ValueError(
            f"Excel workbook has no recognised content sheets. "
            f"Found sheets: {wb.sheetnames}. "
            f"Expected: Classes, ObjectProperties, DataProperties. "
            f"Download the sample Excel template to see the correct structure."
        )


# ── Semantic validation ───────────────────────────────────────────────

def _validate_data(data: dict[str, Any]) -> _ValidationResult:
    """Run semantic checks on the normalised template dict.

    Returns a _ValidationResult with:
      errors   — blocking problems (conversion must not proceed)
      warnings — non-blocking issues reported back to the caller
      stats    — counts of valid terms found
    """
    result = _ValidationResult()

    classes: list[dict] = data.get("classes") or []
    obj_props: list[dict] = data.get("object_properties") or []
    data_props: list[dict] = data.get("data_properties") or []

    # ── 1. Collect valid class names (used for reference checks) ──────
    defined_classes: set[str] = set()
    seen_class_names: set[str] = set()
    valid_classes = 0

    for i, cls in enumerate(classes, start=1):
        raw_name = (cls.get("name") or "").strip()
        if not raw_name:
            result.warnings.append(
                f"classes row {i}: 'name' is blank — row skipped."
            )
            continue
        if not _is_safe_name(raw_name):
            result.errors.append(
                f"classes row {i}: name {raw_name!r} is not a valid RDF identifier "
                f"(must start with a letter/underscore and contain only letters, digits, "
                f"hyphens, underscores, or dots — no spaces). Row skipped."
            )
            continue
        if raw_name in seen_class_names:
            result.errors.append(
                f"classes row {i}: duplicate class name {raw_name!r}. "
                f"Each class must have a unique name."
            )
            continue
        seen_class_names.add(raw_name)
        defined_classes.add(raw_name)
        valid_classes += 1

    # Check subclass_of references
    for i, cls in enumerate(classes, start=1):
        sco = (cls.get("subclass_of") or "").strip()
        raw_name = (cls.get("name") or "").strip()
        if sco and raw_name in defined_classes:
            if not _is_safe_name(sco):
                result.errors.append(
                    f"classes row {i} ({raw_name!r}): subclass_of {sco!r} "
                    f"is not a valid RDF identifier."
                )
            elif sco not in defined_classes:
                result.errors.append(
                    f"classes row {i} ({raw_name!r}): subclass_of {sco!r} "
                    f"is not defined as a class in this template. "
                    f"Defined classes: {sorted(defined_classes)}."
                )

    # ── 2. Object properties ──────────────────────────────────────────
    seen_op_names: set[str] = set()
    valid_ops = 0

    for i, prop in enumerate(obj_props, start=1):
        raw_name = (prop.get("name") or "").strip()
        if not raw_name:
            result.warnings.append(
                f"object_properties row {i}: 'name' is blank — row skipped."
            )
            continue
        if not _is_safe_name(raw_name):
            result.errors.append(
                f"object_properties row {i}: name {raw_name!r} is not a valid "
                f"RDF identifier (no spaces allowed, must start with a letter). Row skipped."
            )
            continue
        if raw_name in seen_op_names:
            result.errors.append(
                f"object_properties row {i}: duplicate property name {raw_name!r}."
            )
            continue
        seen_op_names.add(raw_name)
        valid_ops += 1

        dom = (prop.get("domain") or "").strip()
        rng = (prop.get("range") or "").strip()
        if dom and _is_safe_name(dom) and defined_classes and dom not in defined_classes:
            result.warnings.append(
                f"object_properties row {i} ({raw_name!r}): domain {dom!r} "
                f"is not defined as a class — relationship will have no domain constraint."
            )
        if rng and _is_safe_name(rng) and defined_classes and rng not in defined_classes:
            result.warnings.append(
                f"object_properties row {i} ({raw_name!r}): range {rng!r} "
                f"is not defined as a class — relationship will have no range constraint."
            )

    # ── 3. Data properties ────────────────────────────────────────────
    seen_dp_names: set[str] = set()
    valid_dps = 0

    for i, prop in enumerate(data_props, start=1):
        raw_name = (prop.get("name") or "").strip()
        if not raw_name:
            result.warnings.append(
                f"data_properties row {i}: 'name' is blank — row skipped."
            )
            continue
        if not _is_safe_name(raw_name):
            result.errors.append(
                f"data_properties row {i}: name {raw_name!r} is not a valid "
                f"RDF identifier (no spaces allowed, must start with a letter). Row skipped."
            )
            continue
        if raw_name in seen_dp_names:
            result.errors.append(
                f"data_properties row {i}: duplicate property name {raw_name!r}."
            )
            continue
        seen_dp_names.add(raw_name)
        valid_dps += 1

        dom = (prop.get("domain") or "").strip()
        rng = (prop.get("range") or "xsd:string").strip()
        if dom and _is_safe_name(dom) and defined_classes and dom not in defined_classes:
            result.warnings.append(
                f"data_properties row {i} ({raw_name!r}): domain {dom!r} "
                f"is not defined as a class."
            )
        if rng and rng not in _XSD_TYPES:
            result.warnings.append(
                f"data_properties row {i} ({raw_name!r}): range {rng!r} is not a "
                f"recognised XSD type — defaulted to xsd:string. "
                f"Supported types: {', '.join(sorted({k for k in _XSD_TYPES if k.startswith('xsd:')}))}"
            )

    # ── 4. Blocking check — nothing to convert ────────────────────────
    if valid_classes == 0 and valid_ops == 0 and valid_dps == 0:
        result.errors.append(
            "Template has no valid terms to convert (no classes, object properties, "
            "or data properties with valid names). "
            "Check that the 'name' column contains CamelCase/camelCase identifiers "
            "with no spaces."
        )

    result.stats = {
        "classes": valid_classes,
        "object_properties": valid_ops,
        "data_properties": valid_dps,
        "total_valid": valid_classes + valid_ops + valid_dps,
    }
    return result


# ── RDF graph builder (rdflib) ────────────────────────────────────────

def _build_rdf_graph(data: dict[str, Any]):  # noqa: ANN201
    """Convert the normalised dict to an rdflib Graph."""
    from rdflib import (  # type: ignore
        Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef, XSD,
    )

    meta = data.get("ontology") or {}
    raw_uri = (meta.get("base_uri") or "http://example.org/ontology#").strip()
    # Ensure the base URI ends with # or / so term URIs are well-formed
    if not raw_uri.endswith(("#", "/")):
        raw_uri += "#"
    prefix = (meta.get("prefix") or "ex").strip()
    title = (meta.get("title") or "").strip()

    EX = Namespace(raw_uri)
    g = Graph()
    g.bind(prefix, EX)
    g.bind("owl", OWL)
    g.bind("rdfs", RDFS)
    g.bind("rdf", RDF)
    g.bind("xsd", XSD)

    # Ontology declaration
    onto_uri = URIRef(raw_uri.rstrip("#/"))
    g.add((onto_uri, RDF.type, OWL.Ontology))
    if title:
        g.add((onto_uri, RDFS.label, Literal(title)))

    # ── Classes ──
    for cls in data.get("classes") or []:
        name = (cls.get("name") or "").strip()
        if not _is_safe_name(name):
            logger.debug("ontology-converter: skipping invalid class name %r", name)
            continue
        uri = EX[name]
        g.add((uri, RDF.type, OWL.Class))
        if cls.get("label"):
            g.add((uri, RDFS.label, Literal(cls["label"])))
        if cls.get("comment"):
            g.add((uri, RDFS.comment, Literal(cls["comment"])))
        sco = (cls.get("subclass_of") or "").strip()
        if sco and _is_safe_name(sco):
            g.add((uri, RDFS.subClassOf, EX[sco]))

    # ── Object Properties ──
    for prop in data.get("object_properties") or []:
        name = (prop.get("name") or "").strip()
        if not _is_safe_name(name):
            logger.debug("ontology-converter: skipping invalid obj-prop name %r", name)
            continue
        uri = EX[name]
        g.add((uri, RDF.type, OWL.ObjectProperty))
        if prop.get("label"):
            g.add((uri, RDFS.label, Literal(prop["label"])))
        if prop.get("comment"):
            g.add((uri, RDFS.comment, Literal(prop["comment"])))
        dom = (prop.get("domain") or "").strip()
        if dom and _is_safe_name(dom):
            g.add((uri, RDFS.domain, EX[dom]))
        rng = (prop.get("range") or "").strip()
        if rng and _is_safe_name(rng):
            g.add((uri, RDFS.range, EX[rng]))

    # ── Data Properties ──
    for prop in data.get("data_properties") or []:
        name = (prop.get("name") or "").strip()
        if not _is_safe_name(name):
            logger.debug("ontology-converter: skipping invalid data-prop name %r", name)
            continue
        uri = EX[name]
        g.add((uri, RDF.type, OWL.DatatypeProperty))
        if prop.get("label"):
            g.add((uri, RDFS.label, Literal(prop["label"])))
        if prop.get("comment"):
            g.add((uri, RDFS.comment, Literal(prop["comment"])))
        dom = (prop.get("domain") or "").strip()
        if dom and _is_safe_name(dom):
            g.add((uri, RDFS.domain, EX[dom]))
        rng_val = (prop.get("range") or "xsd:string").strip()
        g.add((uri, RDFS.range, URIRef(_xsd_uri(rng_val))))

    return g


# ── Sample template content ───────────────────────────────────────────

_SAMPLE_JSON: dict[str, Any] = {
    "ontology": {
        "prefix": "ex",
        "base_uri": "http://example.org/ontology#",
        "title": "My Domain Ontology",
    },
    "classes": [
        {"name": "Person",       "label": "Person",       "comment": "A human being",                        "subclass_of": ""},
        {"name": "Employee",     "label": "Employee",     "comment": "A person who is employed",             "subclass_of": "Person"},
        {"name": "Organization", "label": "Organization", "comment": "A company or group",                   "subclass_of": ""},
        {"name": "Department",   "label": "Department",   "comment": "A division within an organization",    "subclass_of": "Organization"},
        {"name": "Project",      "label": "Project",      "comment": "A time-bounded unit of work",          "subclass_of": ""},
    ],
    "object_properties": [
        {"name": "worksFor",    "label": "works for",    "comment": "Links an employee to their employer",   "domain": "Employee",   "range": "Organization"},
        {"name": "belongsTo",   "label": "belongs to",   "comment": "Links an employee to a department",    "domain": "Employee",   "range": "Department"},
        {"name": "manages",     "label": "manages",      "comment": "Links a person to an entity they manage", "domain": "Person",  "range": "Organization"},
        {"name": "assignedTo",  "label": "assigned to",  "comment": "Links an employee to a project",       "domain": "Employee",   "range": "Project"},
        {"name": "partOf",      "label": "part of",      "comment": "Links a department to an organization", "domain": "Department", "range": "Organization"},
    ],
    "data_properties": [
        {"name": "hasName",        "label": "has name",        "comment": "Full name",                       "domain": "Person",       "range": "xsd:string"},
        {"name": "hasAge",         "label": "has age",         "comment": "Age in years",                    "domain": "Person",       "range": "xsd:integer"},
        {"name": "hasEmail",       "label": "has email",       "comment": "Email address",                   "domain": "Person",       "range": "xsd:string"},
        {"name": "hasJobTitle",    "label": "has job title",   "comment": "Official job title",              "domain": "Employee",     "range": "xsd:string"},
        {"name": "hasSalary",      "label": "has salary",      "comment": "Annual salary in USD",            "domain": "Employee",     "range": "xsd:decimal"},
        {"name": "hasFoundedDate", "label": "has founded date","comment": "Date the organization was founded","domain": "Organization", "range": "xsd:date"},
        {"name": "hasHeadcount",   "label": "has headcount",   "comment": "Number of employees",             "domain": "Organization", "range": "xsd:integer"},
        {"name": "hasDeadline",    "label": "has deadline",    "comment": "Project completion deadline",     "domain": "Project",      "range": "xsd:date"},
    ],
}

_SAMPLE_CSV = """\
type,name,label,comment,subclass_of,domain,range
meta,prefix,ex,,,,
meta,base_uri,http://example.org/ontology#,,,,
meta,title,My Domain Ontology,,,,
class,Person,Person,A human being,,,
class,Employee,Employee,A person who is employed,Person,,
class,Organization,Organization,A company or group,,,
class,Department,Department,A division within an organization,Organization,,
class,Project,Project,A time-bounded unit of work,,,
object_property,worksFor,works for,Links an employee to their employer,,Employee,Organization
object_property,belongsTo,belongs to,Links an employee to a department,,Employee,Department
object_property,manages,manages,Links a person to an entity they manage,,Person,Organization
object_property,assignedTo,assigned to,Links an employee to a project,,Employee,Project
object_property,partOf,part of,Links a department to an organization,,Department,Organization
data_property,hasName,has name,Full name,,Person,xsd:string
data_property,hasAge,has age,Age in years,,Person,xsd:integer
data_property,hasEmail,has email,Email address,,Person,xsd:string
data_property,hasJobTitle,has job title,Official job title,,Employee,xsd:string
data_property,hasSalary,has salary,Annual salary in USD,,Employee,xsd:decimal
data_property,hasFoundedDate,has founded date,Date the organization was founded,,Organization,xsd:date
data_property,hasHeadcount,has headcount,Number of employees,,Organization,xsd:integer
data_property,hasDeadline,has deadline,Project completion deadline,,Project,xsd:date
"""


def _make_excel_template() -> bytes:
    """Build the multi-sheet Excel template workbook and return its bytes."""
    try:
        import openpyxl  # type: ignore
        from openpyxl.styles import Alignment, Font, PatternFill  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "openpyxl is required: pip install openpyxl"
        ) from exc

    HEADER_FONT = Font(bold=True, color="FFFFFF")
    HEADER_FILL = PatternFill(fill_type="solid", start_color="1E3A5F", end_color="1E3A5F")
    HINT_FONT = Font(italic=True, color="64748B")

    def _write_sheet(ws, headers: list[str], rows: list[list[str]], hint: str = "") -> None:
        # Header row
        ws.append(headers)
        for cell in ws[1]:
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.alignment = Alignment(horizontal="left")
        # Optional hint row
        if hint:
            ws.append(["# " + hint] + [""] * (len(headers) - 1))
            ws.cell(row=2, column=1).font = HINT_FONT
        # Data rows
        for row in rows:
            ws.append(row)
        # Auto column widths
        for col in ws.columns:
            max_len = max(
                (len(str(cell.value or "")) for cell in col if cell.value),
                default=12,
            )
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

    wb = openpyxl.Workbook()

    # ── Sheet 1: Ontology Metadata ──
    ws_meta = wb.active
    ws_meta.title = "Ontology"
    _write_sheet(
        ws_meta,
        ["key", "value", "description"],
        [
            ["prefix",   "ex",                              "Short namespace prefix (used in Turtle output)"],
            ["base_uri", "http://example.org/ontology#",    "Base URI for all ontology terms"],
            ["title",    "My Domain Ontology",              "Human-readable title"],
        ],
        hint="Edit the value column. Do not change the key column.",
    )

    # ── Sheet 2: Classes ──
    ws_cls = wb.create_sheet("Classes")
    _write_sheet(
        ws_cls,
        ["name", "label", "comment", "subclass_of"],
        [
            ["Person",       "Person",       "A human being",                     ""],
            ["Employee",     "Employee",     "A person who is employed",          "Person"],
            ["Organization", "Organization", "A company or group",                ""],
            ["Department",   "Department",   "A division within an organization", "Organization"],
            ["Project",      "Project",      "A time-bounded unit of work",       ""],
        ],
        hint="name = CamelCase identifier. subclass_of = parent class name (leave blank for root).",
    )

    # ── Sheet 3: Object Properties ──
    ws_op = wb.create_sheet("ObjectProperties")
    _write_sheet(
        ws_op,
        ["name", "label", "comment", "domain", "range"],
        [
            ["worksFor",   "works for",   "Links an employee to their employer",    "Employee",   "Organization"],
            ["belongsTo",  "belongs to",  "Links an employee to a department",      "Employee",   "Department"],
            ["manages",    "manages",     "Links a person to an entity they manage","Person",     "Organization"],
            ["assignedTo", "assigned to", "Links an employee to a project",         "Employee",   "Project"],
            ["partOf",     "part of",     "Links a department to an organization",  "Department", "Organization"],
        ],
        hint="name = camelCase. domain/range = class names defined in the Classes sheet.",
    )

    # ── Sheet 4: Data Properties ──
    ws_dp = wb.create_sheet("DataProperties")
    _write_sheet(
        ws_dp,
        ["name", "label", "comment", "domain", "range"],
        [
            ["hasName",        "has name",        "Full name",                         "Person",       "xsd:string"],
            ["hasAge",         "has age",         "Age in years",                      "Person",       "xsd:integer"],
            ["hasEmail",       "has email",       "Email address",                     "Person",       "xsd:string"],
            ["hasJobTitle",    "has job title",   "Official job title",                "Employee",     "xsd:string"],
            ["hasSalary",      "has salary",      "Annual salary in USD",              "Employee",     "xsd:decimal"],
            ["hasFoundedDate", "has founded date","Date the organization was founded", "Organization", "xsd:date"],
            ["hasHeadcount",   "has headcount",   "Number of employees",               "Organization", "xsd:integer"],
            ["hasDeadline",    "has deadline",    "Project completion deadline",       "Project",      "xsd:date"],
        ],
        hint="range = XSD type: xsd:string | xsd:integer | xsd:float | xsd:boolean | xsd:date | xsd:decimal",
    )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ── API: Download sample templates ───────────────────────────────────

@router.get(
    "/templates/{fmt}",
    summary="Download a sample ontology template",
    response_description="Template file ready to fill in",
)
async def download_template(
    fmt: Literal["json", "csv", "excel"],
) -> Response:
    """Return a sample ontology template in the requested format.

    Fill in the template with your domain classes and properties,
    then upload it to ``POST /api/v1/ontology/convert`` to produce
    an OWL or Turtle ontology file ready for cognify.

    | format | file | notes |
    |--------|------|-------|
    | json   | .json | All sections in one file — easiest for developers |
    | csv    | .csv  | Flat rows with a ``type`` column — open in any spreadsheet |
    | excel  | .xlsx | Multi-sheet workbook — best for business users |
    """
    if fmt == "json":
        return Response(
            content=json.dumps(_SAMPLE_JSON, indent=2).encode("utf-8"),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="ontology_template.json"'},
        )
    if fmt == "csv":
        return Response(
            content=_SAMPLE_CSV.encode("utf-8"),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="ontology_template.csv"'},
        )
    if fmt == "excel":
        try:
            content = _make_excel_template()
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        return Response(
            content=content,
            media_type=(
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            ),
            headers={"Content-Disposition": 'attachment; filename="ontology_template.xlsx"'},
        )
    raise HTTPException(status_code=404, detail=f"Unknown template format: {fmt!r}")


# ── API: Convert template → OWL / TTL ────────────────────────────────

@router.post(
    "/convert",
    summary="Convert an ontology template to OWL or Turtle",
    response_description="Converted ontology file (.owl or .ttl)",
)
async def convert_template(
    file: UploadFile = File(
        ...,
        description="Template file to convert (.json / .csv / .xlsx)",
    ),
    output_format: Literal["owl", "ttl"] = Query(
        default="ttl",
        description=(
            "Output format: "
            "``ttl`` → Turtle (.ttl, compact + human-readable, recommended), "
            "``owl`` → RDF/XML (.owl, for OWL-aware tools)."
        ),
    ),
) -> Response:
    """Convert a filled ontology template to an OWL or Turtle ontology file.

    **Workflow:**
    1. Download a sample template from ``GET /api/v1/ontology/templates/{fmt}``.
    2. Fill in your domain classes, object properties, and data properties.
    3. Upload here → receive the converted ontology file.
    4. Attach the downloaded file to an EM collection via
       ``POST /api/v1/collections/{id}/ontology`` to guide graph
       extraction during cognify.

    **Template formats accepted:**

    | Extension | Format |
    |-----------|--------|
    | .json | Structured JSON with ``ontology``, ``classes``, ``object_properties``, ``data_properties`` keys |
    | .csv  | Flat CSV with ``type`` column (meta / class / object_property / data_property) |
    | .xlsx | Multi-sheet Excel: Ontology / Classes / ObjectProperties / DataProperties |
    """
    raw = await file.read()

    # ── 1. File size guard ────────────────────────────────────────────
    if not raw:
        raise HTTPException(status_code=422, detail={
            "error": "empty_file",
            "message": "Uploaded file is empty.",
        })
    if len(raw) > _MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail={
            "error": "file_too_large",
            "message": (
                f"File size {len(raw) // 1024} KB exceeds the 10 MB limit. "
                "Split the template into smaller sections."
            ),
        })

    # ── 2. Extension / type guard ─────────────────────────────────────
    fname = (file.filename or "").strip()
    fname_lower = fname.lower()
    ext = "." + fname_lower.rsplit(".", 1)[-1] if "." in fname_lower else ""
    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail={
            "error": "unsupported_file_type",
            "message": (
                f"File type {ext!r} is not supported. "
                f"Accepted formats: .json, .csv, .xlsx. "
                f"Download a sample template from GET /api/v1/ontology/templates/{{json|csv|excel}}."
            ),
        })

    # ── 3. Parse ──────────────────────────────────────────────────────
    try:
        if fname_lower.endswith(".json"):
            data = _parse_json(raw)
        elif fname_lower.endswith(".csv"):
            data = _parse_csv(raw)
        elif fname_lower.endswith((".xlsx", ".xls")):
            data = _parse_excel(raw)
        else:
            # Should be unreachable after extension guard above
            data = _parse_json(raw)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail={
            "error": "parse_error",
            "message": str(exc),
            "hint": (
                "Download a sample template from "
                "GET /api/v1/ontology/templates/{json|csv|excel} "
                "and use it as your starting point."
            ),
        }) from exc

    # ── 4. Semantic validation ────────────────────────────────────────
    validation = _validate_data(data)
    if not validation.ok:
        raise HTTPException(status_code=422, detail={
            "error": "validation_failed",
            "message": (
                f"Template has {len(validation.errors)} error(s) that must be fixed "
                f"before conversion can proceed."
            ),
            "errors": validation.errors,
            "warnings": validation.warnings,
            "stats": validation.stats,
            "hint": (
                "Fix the errors listed above. Warnings are informational and will not "
                "block conversion once errors are resolved. "
                "Download a sample template from "
                "GET /api/v1/ontology/templates/{json|csv|excel} to see the expected format."
            ),
        })

    # ── 5. Build RDF graph ────────────────────────────────────────────
    try:
        g = _build_rdf_graph(data)
    except Exception as exc:
        logger.exception("ontology-converter: rdf graph build failed")
        raise HTTPException(status_code=500, detail={
            "error": "graph_build_failed",
            "message": f"RDF graph construction failed: {exc}",
            "errors": validation.errors,
            "warnings": validation.warnings,
        }) from exc

    # ── 6. Serialise ──────────────────────────────────────────────────
    stem = fname.rsplit(".", 1)[0] if "." in fname else fname or "ontology"

    try:
        if output_format == "ttl":
            content = g.serialize(format="turtle").encode("utf-8")
            media_type = "text/turtle"
            ext_out = "ttl"
        else:
            content = g.serialize(format="xml").encode("utf-8")
            media_type = "application/rdf+xml"
            ext_out = "owl"
    except Exception as exc:
        logger.exception("ontology-converter: serialisation failed")
        raise HTTPException(status_code=500, detail={
            "error": "serialization_failed",
            "message": f"Serialisation to {output_format!r} failed: {exc}",
        }) from exc

    logger.info(
        "ontology-converter: converted %s → %s.%s (%d bytes, %d triples) "
        "classes=%d op=%d dp=%d warnings=%d",
        fname, stem, ext_out, len(content), len(g),
        validation.stats.get("classes", 0),
        validation.stats.get("object_properties", 0),
        validation.stats.get("data_properties", 0),
        len(validation.warnings),
    )

    # Surface warnings in a response header so clients can inspect them without
    # parsing a binary body (the body IS the ontology file).
    extra_headers: dict[str, str] = {
        "Content-Disposition": f'attachment; filename="{stem}.{ext_out}"',
        "X-Ontology-Classes": str(validation.stats.get("classes", 0)),
        "X-Ontology-ObjectProperties": str(validation.stats.get("object_properties", 0)),
        "X-Ontology-DataProperties": str(validation.stats.get("data_properties", 0)),
        "X-Ontology-Triples": str(len(g)),
    }
    if validation.warnings:
        # Encode as JSON array in the header (truncated to 4 KB to stay within limits)
        warnings_json = json.dumps(validation.warnings)
        if len(warnings_json) > 4096:
            warnings_json = json.dumps(validation.warnings[:5] + [f"… {len(validation.warnings) - 5} more"])
        extra_headers["X-Ontology-Warnings"] = warnings_json

    return Response(
        content=content,
        media_type=media_type,
        headers=extra_headers,
    )
