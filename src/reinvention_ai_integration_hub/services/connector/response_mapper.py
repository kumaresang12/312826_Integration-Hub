"""Declarative response mapping: arbitrary JSON -> normalised ``RetrievedContext``.

Interprets a :class:`~models.context_builder.ResponseConfig` so any source's
response shape is read without source-specific code. Output conventions match
what the existing Context Builder formatters already consume:

  - ``chunks`` items are normalised to ``{"chunk_text": ..., "similarity_percentage": ...}``
    (original item keys are preserved when the item is a dict).
  - ``entities`` keep their raw keys (``companion_summary``, ``confidence`` …)
    and gain a config-extracted ``components`` list, so both the ask-mode text
    formatter and the Canvas SSE path work unchanged.
"""

from __future__ import annotations

import logging
from typing import Any

from models.context_builder import RetrievedContext
from services.connector import path_utils

logger = logging.getLogger(__name__)


class ResponseMapper:
    """Maps a raw JSON response into a :class:`RetrievedContext`."""

    def map(
        self,
        data: Any,
        response_cfg: Any,
        *,
        source_name: str,
        classification_context: str,
        search_query: str,
        requires_synthesis: bool = False,
        method_one_retrieval: bool = False,
    ) -> RetrievedContext:
        results = self._resolve_results(data, path_utils._attr(response_cfg, "results_path") or "chunks")
        item_map = path_utils._attr(response_cfg, "item")
        chunks = [self._map_item(item, item_map) for item in results]
        chunks = [c for c in chunks if c]

        total = None
        total_fm = path_utils._attr(response_cfg, "total_results")
        if total_fm is not None:
            total = path_utils.resolve_field(data, total_fm)
        if not isinstance(total, int):
            total = len(chunks)

        llm_response_fm = path_utils._attr(response_cfg, "llm_response")
        selected_sa_fm = path_utils._attr(response_cfg, "selected_sa")
        sa_plan_fm = path_utils._attr(response_cfg, "sa_plan")

        llm_response = self._field(data, llm_response_fm)
        selected_sa = self._field(data, selected_sa_fm)
        sa_plan = self._field(data, sa_plan_fm) or []
        if not isinstance(sa_plan, list):
            sa_plan = []

        entities = self._map_entities(data, path_utils._attr(response_cfg, "entities"))

        llm_response = llm_response if isinstance(llm_response, str) and llm_response else None
        selected_sa = selected_sa if isinstance(selected_sa, str) and selected_sa else None

        # Route flagged built-in response fields into the LLM / metadata buckets.
        llm_fields, metadata_fields = self._route_flagged_fields(
            (
                ("llm_response", llm_response_fm, llm_response),
                ("selected_sa", selected_sa_fm, selected_sa),
                ("sa_plan", sa_plan_fm, sa_plan),
                ("total_results", total_fm, total),
            )
        )

        return RetrievedContext(
            source_name=source_name,
            classification_context=classification_context,
            chunks=chunks,
            total_results=total,
            search_query=search_query,
            requires_synthesis=requires_synthesis,
            entities=entities,
            llm_response=llm_response,
            selected_sa=selected_sa,
            sa_plan=sa_plan,
            method_one_retrieval=method_one_retrieval,
            llm_fields=llm_fields,
            metadata_fields=metadata_fields,
        )

    # -- config-flagged response fields -------------------------------------

    @staticmethod
    def _route_flagged_fields(
        entries: tuple[tuple[str, Any, Any], ...],
    ) -> tuple[dict, dict]:
        """Route resolved response fields into ``(llm_fields, metadata_fields)``.

        ``entries`` is ``(name, field_map, resolved_value)`` tuples. A field is
        added to a bucket only when its ``include_in_llm`` / ``include_in_metadata``
        flag is set and its value is non-empty.
        """
        llm_fields: dict = {}
        metadata_fields: dict = {}
        for name, fm, val in entries:
            if fm is None or val is None or val == "" or val == []:
                continue
            if path_utils._attr(fm, "include_in_llm"):
                llm_fields[name] = val
            if path_utils._attr(fm, "include_in_metadata"):
                metadata_fields[name] = val
        return llm_fields, metadata_fields

    # -- results / chunks ----------------------------------------------------

    def _resolve_results(self, data: Any, results_path: str) -> list[Any]:
        resolved = path_utils.resolve_path(data, results_path)
        if isinstance(resolved, list):
            return resolved
        # Defensive: some APIs return a bare top-level array.
        if isinstance(data, list):
            return data
        if resolved is None:
            return []
        return [resolved]

    def _map_item(self, item: Any, item_map: Any) -> dict:
        chunk: dict = dict(item) if isinstance(item, dict) else {}
        if item_map is None:
            # No mapping given: assume item is already a chunk dict, or wrap a scalar.
            if isinstance(item, dict):
                return chunk
            return {"chunk_text": str(item)} if item is not None else {}

        text = path_utils.resolve_field(item, path_utils._attr(item_map, "text"))
        if text is not None:
            chunk["chunk_text"] = text
        sim = path_utils.resolve_field(item, path_utils._attr(item_map, "similarity"))
        if sim is not None:
            chunk["similarity_percentage"] = sim
        cid = path_utils.resolve_field(item, path_utils._attr(item_map, "id"))
        if cid is not None:
            chunk["chunk_id"] = cid
        extra = path_utils._attr(item_map, "extra") or {}
        for out_field, fm in extra.items():
            val = path_utils.resolve_field(item, fm)
            if val is not None:
                chunk[out_field] = val
        return chunk

    # -- entities + components ----------------------------------------------

    def _map_entities(self, data: Any, entity_map: Any) -> list[dict]:
        if entity_map is None:
            return []
        raw = path_utils.resolve_path(data, path_utils._attr(entity_map, "path") or "entities")
        if not isinstance(raw, list):
            return []

        out: list[dict] = []
        for entity in raw:
            if not isinstance(entity, dict):
                continue
            enriched = dict(entity)

            name = self._field(entity, path_utils._attr(entity_map, "name"))
            if name:
                enriched["name"] = name
            etype = self._field(entity, path_utils._attr(entity_map, "entity_type"))
            if etype is not None:
                enriched["entity_type"] = etype
            slug = self._field(entity, path_utils._attr(entity_map, "slug"))
            if slug is not None:
                enriched["slug"] = slug
            conf = self._field(entity, path_utils._attr(entity_map, "confidence"))
            if conf is not None:
                enriched["confidence"] = conf
            summary = self._field(entity, path_utils._attr(entity_map, "summary"))
            if summary is not None:
                enriched["companion_summary"] = summary

            enriched["components"] = self._extract_components(
                entity, path_utils._attr(entity_map, "components") or []
            )
            out.append(enriched)
        return out

    def _extract_components(self, entity: dict, rules: list[Any]) -> list[dict]:
        components: list[dict] = []
        for rule in rules:
            mode = path_utils._attr(rule, "mode")
            try:
                components.extend(self._apply_component_rule(entity, rule, mode))
            except Exception as exc:  # noqa: BLE001 — never let one rule break the entity
                logger.warning("[CONNECTOR][MAP] component rule '%s' failed: %s", mode, exc)
        return components

    def _apply_component_rule(self, entity: dict, rule: Any, mode: str) -> list[dict]:
        source_path = path_utils._attr(rule, "source_path") or ""
        output_type = path_utils._attr(rule, "output_type") or "link"
        static_fields = path_utils._attr(rule, "static_fields") or {}
        value_field = path_utils._attr(rule, "value_field")

        if mode == "static_link":
            val = path_utils.resolve_path(entity, source_path)
            if path_utils.is_empty(val):
                return []
            comp = {"type": output_type, (value_field or "url"): val}
            comp.update(static_fields)
            return [comp]

        if mode == "scalar":
            val = path_utils.resolve_path(entity, source_path)
            if path_utils.is_empty(val):
                return []
            comp = {"type": output_type, (value_field or "text"): val}
            comp.update(static_fields)
            return [comp]

        if mode == "split_contacts":
            val = path_utils.resolve_path(entity, source_path)
            if path_utils.is_empty(val):
                return []
            split = path_utils._attr(rule, "split")
            values = str(val).split(split) if split else [val]
            comps: list[dict] = []
            for v in values:
                v = v.strip() if isinstance(v, str) else v
                if path_utils.is_empty(v):
                    continue
                comp = {"type": output_type, (value_field or "email"): v}
                comp.update(static_fields)
                comps.append(comp)
            return comps

        if mode == "map_object":
            obj = path_utils.resolve_path(entity, source_path)
            return self._map_object_dict(obj, rule, output_type, static_fields, value_field)

        if mode == "array_map":
            arr = path_utils.resolve_path(entity, source_path)
            if not isinstance(arr, list):
                return []
            filter_field = path_utils._attr(rule, "filter_field")
            nested_path = path_utils._attr(rule, "nested_path")
            field_map = path_utils._attr(rule, "field_map") or {}
            asset_name_field = path_utils._attr(rule, "asset_name_field")
            asset_name_target = path_utils._attr(rule, "asset_name_target")
            comps: list[dict] = []
            for item in arr:
                if filter_field and not path_utils.resolve_path(item, filter_field):
                    continue
                if nested_path:
                    nested = path_utils.resolve_path(item, nested_path)
                    nested_comps = self._map_object_dict(
                        nested, rule, output_type, static_fields, value_field
                    )
                    if asset_name_field and asset_name_target:
                        tag = path_utils.resolve_path(item, asset_name_field)
                        if tag:
                            for c in nested_comps:
                                c[asset_name_target] = tag
                    comps.extend(nested_comps)
                else:
                    comp = {"type": output_type}
                    for out_field, item_path in field_map.items():
                        comp[out_field] = path_utils.resolve_path(item, item_path) or ""
                    comp.update(static_fields)
                    comps.append(comp)
            return comps

        logger.warning("[CONNECTOR][MAP] unknown component mode '%s' — skipped", mode)
        return []

    def _map_object_dict(
        self, obj: Any, rule: Any, output_type: str, static_fields: dict, value_field: str | None
    ) -> list[dict]:
        if not isinstance(obj, dict):
            return []
        field_map = path_utils._attr(rule, "field_map") or {}
        url_path = field_map.get("url", "url")
        label_path = field_map.get("label", "label")
        out_url = value_field or "url"
        out_label = path_utils._attr(rule, "label_field") or "label"
        out_type_field = path_utils._attr(rule, "key_type_field") or "link_type"
        key_type_map = path_utils._attr(rule, "key_type_map") or {}

        comps: list[dict] = []
        for key, val in obj.items():
            link_type = key_type_map.get(key, key)
            if isinstance(val, list):
                for item in val:
                    if not isinstance(item, dict):
                        continue
                    url = path_utils.resolve_path(item, url_path)
                    if path_utils.is_empty(url):
                        continue
                    label = path_utils.resolve_path(item, label_path) or path_utils.humanize_key(key)
                    comp = {"type": output_type, out_label: label, out_url: url, out_type_field: link_type}
                    comp.update(static_fields)
                    comps.append(comp)
            elif isinstance(val, str) and val:
                comp = {
                    "type": output_type,
                    out_label: path_utils.humanize_key(key),
                    out_url: val,
                    out_type_field: link_type,
                }
                comp.update(static_fields)
                comps.append(comp)
        return comps

    # -- helpers -------------------------------------------------------------

    @staticmethod
    def _field(obj: Any, field_map: Any) -> Any:
        if field_map is None:
            return None
        return path_utils.resolve_field(obj, field_map)
