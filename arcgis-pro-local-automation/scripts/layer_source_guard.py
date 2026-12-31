"""Strict source identity from an existing native get_layers receipt; no file/GUI/network access."""
from pathlib import PureWindowsPath
import json

def parse_source_plan(text):
    """Reject an explicitly empty guard and duplicate JSON keys before the parser discards them."""
    def unique(items):
        data = dict(items)
        if len(data) != len(items):
            raise ValueError("Duplicate map or layer in source plan")
        return data
    plan = json.loads(text, object_pairs_hook=unique)
    if not isinstance(plan, dict) or not plan:
        raise ValueError("A source plan must name maps and layers")
    return plan

LAYER_COMMANDS={"get_layer_info","get_raster_palette","set_raster_palette","set_layer_visibility","set_layer_transparency","rename_layer","set_definition_query"}
EXPORTS={"export_layout","export_map_view"}

def source_path(value):
    if not isinstance(value,str) or not value or "\x00" in value:
        raise ValueError("Missing absolute layer data source")
    path=PureWindowsPath(value)
    if not path.is_absolute() or len(path.drive)!=2 or ".." in path.parts or "\x00" in str(path):
        raise ValueError("Unverified/nonlocal data source")
    return path

def normalize_sources(command,params,raw):
    if raw is None:return {}
    if not isinstance(raw,dict) or not raw:raise ValueError("Expected nonempty map -> layer -> absolute source")
    def names(group):
        if (not isinstance(group,dict) or not group or any(not isinstance(k,str) or not k.strip() for k in group)
                or len({k.casefold() for k in group})!=len(group)):
            raise ValueError("Missing/ambiguous source plan names")
    names(raw);result={}
    for m,layers in raw.items():
        names(layers);result[m]={k:source_path(v) for k,v in layers.items()}
    if command=="set_layer_visibility" and ("layer_names" in params or type(params.get("visible")) is not bool):
        raise ValueError("Source-guarded visibility requires one layer and explicit bool")
    if command in LAYER_COMMANDS or command in {"get_layers","export_map_view"}:
        if set(result)!={params.get("map_name")}:raise ValueError("Source plan must identify the requested map")
        if command in LAYER_COMMANDS and params.get("layer_name") not in result[params["map_name"]]:
            raise ValueError("Source plan must identify the requested layer")
    elif command not in {"export_layout","save_project"}:
        raise ValueError("Source guard not defined for this command")
    return result

def check_layers(data,map_name,expected,*,exact=False):
    if not isinstance(data,dict) or data.get("map")!=map_name or not isinstance(data.get("layers"),list):
        raise ValueError("Wrong map/layer source response")
    layers=data["layers"]
    if type(data.get("layer_count")) is not int or data["layer_count"]!=len(layers):
        raise ValueError("Incomplete layer source response")
    if exact and len(layers)!=len(expected):raise ValueError("Unexpected layer count for source-guarded export")
    byname={}
    for item in layers:
        name=item.get("name") if isinstance(item,dict) else None
        if not isinstance(name,str) or not name.strip():raise ValueError("Unidentified layer")
        byname.setdefault(name.casefold(),[]).append(item)
    for layer,path in expected.items():
        matches=byname.get(layer.casefold(),[])
        if len(matches)!=1:raise ValueError("Missing or ambiguous source layer: "+layer)
        if source_path(matches[0].get("data_source"))!=path:raise ValueError("Layer source mismatch: "+layer)

def check_layout(data,layout,expected):
    if not isinstance(data,dict) or data.get("name")!=layout or not isinstance(data.get("elements"),list):
        raise ValueError("Wrong layout source response")
    if any(not isinstance(e,dict) for e in data["elements"]):raise ValueError("Invalid layout element")
    for item in data["elements"]:
        if not isinstance(item.get("type"), str) or not item["type"].strip():
            raise ValueError("Unidentified layout element")
        if item["type"]=="MapFrame" and type(item.get("visible")) is not bool:
            raise ValueError("Missing map frame visibility")
    frames=[e.get("map") for e in data["elements"] if e["type"]=="MapFrame" and e["visible"]]
    if any(not isinstance(f,str) for f in frames) or sorted(frames)!=sorted(expected):raise ValueError("Visible layout frames do not match source-guarded maps")
