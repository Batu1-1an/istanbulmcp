"""Canonical MCP tool surface manifest, deterministic fingerprint and 3-class contract diff."""
from __future__ import annotations

from collections.abc import Iterable
import hashlib
import json
from typing import Any

CANONICAL_TOOL_KEYS = (
    "name",
    "title",
    "description",
    "inputSchema",
    "outputSchema",
    "annotations",
    "_meta",
)


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_tool_definition(tool: Any) -> dict[str, Any]:
    """Normalize an SDK Tool model or wire tools/list dict to one canonical shape."""
    if hasattr(tool, "model_dump"):
        raw = tool.model_dump(by_alias=True, exclude_none=True)
    elif isinstance(tool, dict):
        raw = tool
    else:
        raise TypeError(f"Unsupported tool definition type: {type(tool).__name__}")
    normalized: dict[str, Any] = {}
    for key in CANONICAL_TOOL_KEYS:
        value = raw.get(key)
        if value is not None:
            normalized[key] = value
    return normalized


def build_tool_manifest(
    tools: Iterable[Any],
    *,
    instructions: str | None = None,
) -> dict[str, Any]:
    """Build a deterministic manifest and SHA-256 fingerprints for a tool surface."""
    normalized_tools = [normalize_tool_definition(tool) for tool in tools]
    instructions_text = instructions or ""
    tools_sha256 = sha256_text(canonical_json(normalized_tools))
    instructions_sha256 = sha256_text(instructions_text)
    manifest_sha256 = sha256_text(
        canonical_json({"tools": normalized_tools, "instructions": instructions_text})
    )
    return {
        "manifest_sha256": manifest_sha256,
        "tools_sha256": tools_sha256,
        "instructions_sha256": instructions_sha256,
        "tool_count": len(normalized_tools),
        "tool_names": [tool["name"] for tool in normalized_tools],
        "tools": normalized_tools,
        "instructions": instructions_text,
    }


def manifest_summary(manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        "sha256": manifest["manifest_sha256"],
        "tools_sha256": manifest["tools_sha256"],
        "instructions_sha256": manifest["instructions_sha256"],
        "tool_count": manifest["tool_count"],
    }


def _resolve_schema(node: Any, defs: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(node, dict):
        return {}
    ref = node.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/$defs/"):
        target = defs.get(ref.removeprefix("#/$defs/"))
        if isinstance(target, dict):
            merged = {**target, **{k: v for k, v in node.items() if k != "$ref"}}
            return merged
    return node


def _extract_types(schema: dict[str, Any], defs: dict[str, Any]) -> set[str]:
    resolved = _resolve_schema(schema, defs)
    if "type" in resolved:
        raw_type = resolved["type"]
        if isinstance(raw_type, list):
            return {str(item) for item in raw_type}
        if isinstance(raw_type, str):
            return {raw_type}
    if isinstance(resolved.get("anyOf"), list):
        types: set[str] = set()
        for branch in resolved["anyOf"]:
            types.update(_extract_types(branch, defs))
        return types
    if isinstance(resolved.get("enum"), list):
        types = set()
        for value in resolved["enum"]:
            if value is None:
                types.add("null")
            elif isinstance(value, bool):
                types.add("boolean")
            elif isinstance(value, int):
                types.add("integer")
            elif isinstance(value, float):
                types.add("number")
            elif isinstance(value, str):
                types.add("string")
        return types
    return set()


def _extract_enum(schema: dict[str, Any], defs: dict[str, Any]) -> set[Any] | None:
    resolved = _resolve_schema(schema, defs)
    if isinstance(resolved.get("enum"), list):
        return set(resolved["enum"])
    if isinstance(resolved.get("anyOf"), list):
        values: set[Any] = set()
        found_enum = False
        for branch in resolved["anyOf"]:
            b_res = _resolve_schema(branch, defs)
            if isinstance(b_res.get("enum"), list):
                found_enum = True
                values.update(b_res["enum"])
            elif b_res.get("type") == "null":
                values.add(None)
            else:
                return None
        if found_enum:
            return values
    return None


def _strip_descriptions(node: Any) -> Any:
    if isinstance(node, list):
        return [_strip_descriptions(item) for item in node]
    if isinstance(node, dict):
        return {k: _strip_descriptions(v) for k, v in node.items() if k != "description"}
    return node


def _diff_input_schema(
    tool_name: str,
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    changes: dict[str, list[dict[str, Any]]],
) -> None:
    old_defs = old_schema.get("$defs") or {}
    new_defs = new_schema.get("$defs") or {}
    old_props = old_schema.get("properties") or {}
    new_props = new_schema.get("properties") or {}
    old_req = set(old_schema.get("required") or [])
    new_req = set(new_schema.get("required") or [])

    if old_schema.get("additionalProperties") is not False and new_schema.get("additionalProperties") is False:
        changes["breaking"].append({
            "tool": tool_name,
            "kind": "input_additional_properties_disallowed",
            "detail": "inputSchema now sets additionalProperties=false",
        })

    for param in sorted(old_props.keys() - new_props.keys()):
        changes["breaking"].append({
            "tool": tool_name,
            "kind": "input_property_removed",
            "detail": f"input parameter '{param}' removed",
        })

    for param in sorted(new_props.keys() - old_props.keys()):
        if param in new_req:
            changes["breaking"].append({
                "tool": tool_name,
                "kind": "input_required_added",
                "detail": f"new required input parameter '{param}' added",
            })
        else:
            changes["additive"].append({
                "tool": tool_name,
                "kind": "input_property_added",
                "detail": f"optional input parameter '{param}' added",
            })

    for param in sorted(old_props.keys() & new_props.keys()):
        if param not in old_req and param in new_req:
            changes["breaking"].append({
                "tool": tool_name,
                "kind": "input_required_added",
                "detail": f"optional input parameter '{param}' became required",
            })
        elif param in old_req and param not in new_req:
            changes["additive"].append({
                "tool": tool_name,
                "kind": "input_required_relaxed",
                "detail": f"required input parameter '{param}' became optional",
            })

        old_p = _resolve_schema(old_props[param], old_defs)
        new_p = _resolve_schema(new_props[param], new_defs)

        if old_p.get("description") != new_p.get("description"):
            changes["behavioral"].append({
                "tool": tool_name,
                "kind": "input_description_changed",
                "detail": f"description changed for input parameter '{param}'",
            })

        old_types = _extract_types(old_p, old_defs)
        new_types = _extract_types(new_p, new_defs)
        if old_types != new_types:
            if old_types < new_types:
                changes["additive"].append({
                    "tool": tool_name,
                    "kind": "input_type_widened",
                    "detail": f"input '{param}' types widened: {sorted(old_types)} -> {sorted(new_types)}",
                })
            else:
                changes["breaking"].append({
                    "tool": tool_name,
                    "kind": "input_type_narrowed",
                    "detail": f"input '{param}' types narrowed/changed: {sorted(old_types)} -> {sorted(new_types)}",
                })

        old_enum = _extract_enum(old_p, old_defs)
        new_enum = _extract_enum(new_p, new_defs)
        if old_enum != new_enum:
            if old_enum is None and new_enum is not None:
                changes["breaking"].append({
                    "tool": tool_name,
                    "kind": "input_enum_narrowed",
                    "detail": f"input '{param}' restricted to enum {sorted(map(str, new_enum))}",
                })
            elif old_enum is not None and new_enum is None:
                changes["additive"].append({
                    "tool": tool_name,
                    "kind": "input_enum_widened",
                    "detail": f"input '{param}' enum restriction removed",
                })
            elif old_enum is not None and new_enum is not None:
                if old_enum < new_enum:
                    changes["additive"].append({
                        "tool": tool_name,
                        "kind": "input_enum_widened",
                        "detail": f"input '{param}' enum widened (+{sorted(map(str, new_enum - old_enum))})",
                    })
                else:
                    changes["breaking"].append({
                        "tool": tool_name,
                        "kind": "input_enum_narrowed",
                        "detail": f"input '{param}' enum narrowed (-{sorted(map(str, old_enum - new_enum))})",
                    })

        for key in ("minimum", "minLength", "minItems"):
            ov, nv = old_p.get(key), new_p.get(key)
            if ov != nv:
                if nv is not None and (ov is None or nv > ov):
                    changes["breaking"].append({
                        "tool": tool_name,
                        "kind": "input_constraint_narrowed",
                        "detail": f"input '{param}' {key} tightened: {ov} -> {nv}",
                    })
                else:
                    changes["additive"].append({
                        "tool": tool_name,
                        "kind": "input_constraint_widened",
                        "detail": f"input '{param}' {key} relaxed: {ov} -> {nv}",
                    })

        for key in ("maximum", "maxLength", "maxItems"):
            ov, nv = old_p.get(key), new_p.get(key)
            if ov != nv:
                if nv is not None and (ov is None or nv < ov):
                    changes["breaking"].append({
                        "tool": tool_name,
                        "kind": "input_constraint_narrowed",
                        "detail": f"input '{param}' {key} tightened: {ov} -> {nv}",
                    })
                else:
                    changes["additive"].append({
                        "tool": tool_name,
                        "kind": "input_constraint_widened",
                        "detail": f"input '{param}' {key} relaxed: {ov} -> {nv}",
                    })


def _diff_output_object(
    tool_name: str,
    prefix: str,
    old_obj: dict[str, Any],
    new_obj: dict[str, Any],
    old_defs: dict[str, Any],
    new_defs: dict[str, Any],
    changes: dict[str, list[dict[str, Any]]],
    seen: set[str],
) -> None:
    old_res = _resolve_schema(old_obj, old_defs)
    new_res = _resolve_schema(new_obj, new_defs)
    old_props = old_res.get("properties") or {}
    new_props = new_res.get("properties") or {}
    old_req = set(old_res.get("required") or [])
    new_req = set(new_res.get("required") or [])
    old_forbids_extra = old_res.get("additionalProperties") is False

    for field in sorted(old_props.keys() - new_props.keys()):
        changes["breaking"].append({
            "tool": tool_name,
            "kind": "output_property_removed",
            "detail": f"output field '{prefix}{field}' removed",
        })

    for field in sorted(old_req - new_req):
        if field in new_props:
            changes["breaking"].append({
                "tool": tool_name,
                "kind": "output_required_removed",
                "detail": f"output field '{prefix}{field}' is no longer required (stale validators expect it)",
            })

    for field in sorted(new_props.keys() - old_props.keys()):
        target = "breaking" if old_forbids_extra else "additive"
        changes[target].append({
            "tool": tool_name,
            "kind": "output_property_added",
            "detail": f"output field '{prefix}{field}' added",
        })

    for field in sorted(old_props.keys() & new_props.keys()):
        path = f"{prefix}{field}"
        old_p = _resolve_schema(old_props[field], old_defs)
        new_p = _resolve_schema(new_props[field], new_defs)

        if old_p.get("description") != new_p.get("description"):
            changes["behavioral"].append({
                "tool": tool_name,
                "kind": "output_description_changed",
                "detail": f"description changed for output field '{path}'",
            })

        old_types = _extract_types(old_p, old_defs)
        new_types = _extract_types(new_p, new_defs)
        if old_types != new_types:
            # Stale clients validate live output against the OLD schema: any new
            # type not accepted by the old schema breaks cached validation.
            if new_types <= old_types and new_types:
                changes["additive"].append({
                    "tool": tool_name,
                    "kind": "output_type_narrowed",
                    "detail": f"output '{path}' types narrowed: {sorted(old_types)} -> {sorted(new_types)}",
                })
            else:
                changes["breaking"].append({
                    "tool": tool_name,
                    "kind": "output_type_incompatible",
                    "detail": f"output '{path}' types incompatible with cached schema: {sorted(old_types)} -> {sorted(new_types)}",
                })

        old_enum = _extract_enum(old_p, old_defs)
        new_enum = _extract_enum(new_p, new_defs)
        if old_enum != new_enum:
            if old_enum is not None and (new_enum is None or not new_enum <= old_enum):
                changes["breaking"].append({
                    "tool": tool_name,
                    "kind": "output_enum_widened",
                    "detail": f"output '{path}' may emit values outside cached enum",
                })
            else:
                changes["additive"].append({
                    "tool": tool_name,
                    "kind": "output_enum_narrowed",
                    "detail": f"output '{path}' enum narrowed",
                })

        if path not in seen:
            seen.add(path)
            if "properties" in old_p or "properties" in new_p:
                _diff_output_object(tool_name, f"{path}.", old_p, new_p, old_defs, new_defs, changes, seen)
            elif isinstance(old_p.get("items"), dict) and isinstance(new_p.get("items"), dict):
                old_item = _resolve_schema(old_p["items"], old_defs)
                new_item = _resolve_schema(new_p["items"], new_defs)
                if "properties" in old_item or "properties" in new_item:
                    _diff_output_object(
                        tool_name, f"{path}[].", old_item, new_item, old_defs, new_defs, changes, seen
                    )


def diff_manifests(
    baseline: dict[str, Any],
    current: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Classify differences between two tool manifests into breaking/behavioral/additive."""
    changes: dict[str, list[dict[str, Any]]] = {
        "breaking": [],
        "behavioral": [],
        "additive": [],
    }

    if (baseline.get("instructions") or "") != (current.get("instructions") or ""):
        changes["behavioral"].append({
            "tool": None,
            "kind": "instructions_changed",
            "detail": "server instructions changed",
        })

    base_tools = {t["name"]: normalize_tool_definition(t) for t in baseline.get("tools", [])}
    curr_tools = {t["name"]: normalize_tool_definition(t) for t in current.get("tools", [])}
    base_order = [t["name"] for t in baseline.get("tools", [])]
    curr_order = [t["name"] for t in current.get("tools", [])]

    for name in sorted(base_tools.keys() - curr_tools.keys()):
        changes["breaking"].append({
            "tool": name,
            "kind": "tool_removed",
            "detail": f"tool '{name}' removed from tools/list",
        })

    for name in sorted(curr_tools.keys() - base_tools.keys()):
        changes["behavioral"].append({
            "tool": name,
            "kind": "tool_added",
            "detail": f"new tool '{name}' added to tools/list",
        })

    common_base_order = [name for name in base_order if name in curr_tools]
    common_curr_order = [name for name in curr_order if name in base_tools]
    if common_base_order != common_curr_order:
        changes["behavioral"].append({
            "tool": None,
            "kind": "tool_order_changed",
            "detail": "deterministic tools/list ordering changed",
        })

    for name in common_base_order:
        old_t = base_tools[name]
        new_t = curr_tools[name]

        if old_t.get("title") != new_t.get("title"):
            changes["behavioral"].append({
                "tool": name,
                "kind": "title_changed",
                "detail": f"title changed: {old_t.get('title')!r} -> {new_t.get('title')!r}",
            })

        if old_t.get("description") != new_t.get("description"):
            changes["behavioral"].append({
                "tool": name,
                "kind": "description_changed",
                "detail": "tool description changed",
            })

        old_ann = old_t.get("annotations") or {}
        new_ann = new_t.get("annotations") or {}
        if old_ann != new_ann:
            read_only_weakened = old_ann.get("readOnlyHint") is True and new_ann.get("readOnlyHint") is not True
            became_destructive = old_ann.get("destructiveHint") is not True and new_ann.get("destructiveHint") is True
            target = "breaking" if (read_only_weakened or became_destructive) else "behavioral"
            changes[target].append({
                "tool": name,
                "kind": "annotations_changed",
                "detail": f"annotations changed: {old_ann} -> {new_ann}",
            })

        if old_t.get("_meta") != new_t.get("_meta"):
            changes["behavioral"].append({
                "tool": name,
                "kind": "meta_changed",
                "detail": "tool _meta changed",
            })

        old_in = old_t.get("inputSchema") or {}
        new_in = new_t.get("inputSchema") or {}
        if old_in != new_in:
            before_counts = tuple(len(changes[k]) for k in ("breaking", "behavioral", "additive"))
            _diff_input_schema(name, old_in, new_in, changes)
            after_counts = tuple(len(changes[k]) for k in ("breaking", "behavioral", "additive"))
            if before_counts == after_counts and _strip_descriptions(old_in) != _strip_descriptions(new_in):
                changes["behavioral"].append({
                    "tool": name,
                    "kind": "input_schema_changed",
                    "detail": "inputSchema structure changed",
                })

        old_out = old_t.get("outputSchema")
        new_out = new_t.get("outputSchema")
        if old_out != new_out:
            if old_out is not None and new_out is None:
                changes["breaking"].append({
                    "tool": name,
                    "kind": "output_schema_removed",
                    "detail": "outputSchema removed",
                })
            elif old_out is None and new_out is not None:
                changes["behavioral"].append({
                    "tool": name,
                    "kind": "output_schema_added",
                    "detail": "outputSchema added",
                })
            elif isinstance(old_out, dict) and isinstance(new_out, dict):
                before_counts = tuple(len(changes[k]) for k in ("breaking", "behavioral", "additive"))
                _diff_output_object(
                    name,
                    "",
                    old_out,
                    new_out,
                    old_out.get("$defs") or {},
                    new_out.get("$defs") or {},
                    changes,
                    set(),
                )
                after_counts = tuple(len(changes[k]) for k in ("breaking", "behavioral", "additive"))
                if before_counts == after_counts and _strip_descriptions(old_out) != _strip_descriptions(new_out):
                    changes["behavioral"].append({
                        "tool": name,
                        "kind": "output_schema_changed",
                        "detail": "outputSchema structure changed",
                    })

    return changes
