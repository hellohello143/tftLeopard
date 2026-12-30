"""Build a dense screen-coordinate occupancy view without manufacturing empty cells."""
from __future__ import annotations

OCCUPANCY_VERSION = "tft-board-occupancy-view/0.1.0"


def cell_key(cell):
    if cell["region"]=="board":
        return "board",cell["screen_row"],cell["screen_col"]
    return cell["region"],cell["screen_slot"]


def occupancy_view(mapping):
    """Produce dense geometry rows, plus explicit uncertainty and no inferred empties."""
    is_transferred="query_source_sha256" in mapping
    source=(mapping["query_source_sha256"] if is_transferred else mapping["source_sha256"])
    geom=mapping.get("geometry") if is_transferred else mapping.get("calibration")
    board_cells=[] if not geom else geom["cells"]
    bench_cells=(geom["bench_geometry"] if geom else []) if is_transferred else mapping["bench_geometry"]
    rows={}
    for cell in board_cells:
        key=("board",cell["screen_row"],cell["screen_col"])
        valid=cell.get("inside_active_support",cell.get("inside_reviewed_support",False))
        rows[key]={"region":"board","screen_rc":[key[1],key[2]],
                   "geometry_status":("registered_candidate" if is_transferred else "reviewed_projection") if valid else "unsupported"}
    for slot in bench_cells:
        key=(slot["region"],slot["screen_slot"])
        rows[key]={"region":key[0],"screen_slot":key[1],
                   "geometry_status":"registered_candidate" if is_transferred else "reviewed_polygon"}
    for row in rows.values():
        row.update(occupancy="unknown", empty=None, candidate_observation_ids=[],
                   reviewed_contact_observation_ids=[], planning_occupancy_observation_ids=[])
    unresolved=[]
    for o in mapping.get("positions",[]):
        ident=o["observation_id"]
        candidates=set()
        for c in o.get("candidates",[]):
            key=cell_key(c)
            if key in rows:
                candidates.add(key)
        for key in sorted(candidates):
            rows[key]["candidate_observation_ids"].append(ident)
        if o.get("cell") is None or o.get("status")!="reviewed_point_mapped_under_calibration" or is_transferred:
            unresolved.append(ident)
            continue
        key=cell_key(o["cell"])
        if key not in rows:
            unresolved.append(ident)
            continue
        rows[key]["reviewed_contact_observation_ids"].append(ident)
        if o.get("deployment_rc") is not None or o.get("bench_owner_slot") is not None:
            rows[key]["planning_occupancy_observation_ids"].append(ident)
            rows[key]["owner_placement"]=(o["deployment_rc"] if key[0]=="board" else o["bench_owner_slot"])
    for row in rows.values():
        if len(row["planning_occupancy_observation_ids"])==1:
            row["occupancy"]="reviewed_stationary_unit"
        elif row["reviewed_contact_observation_ids"]:
            row["occupancy"]="reviewed_contact_without_static_occupancy"
            row.pop("owner_placement",None)
        elif row["candidate_observation_ids"]:
            row["occupancy"]="possible_contact"
    return dict(schema_version=OCCUPANCY_VERSION,source_sha256=source,
                viewport_xyxy_px=mapping["viewport_xyxy_px"],frame_size=mapping["frame_size"],
                view=mapping.get("view","unknown"),phase=mapping.get("phase","unknown"),
                owner_alignment=mapping.get("owner_alignment","unknown"),
                coverage="geometry_candidates_only" if is_transferred and rows
                else "reviewed_geometry_only" if rows else "unavailable",
                board=[row for row in rows.values() if row["region"]=="board"],
                bench=[row for row in rows.values() if row["region"]!="board"],
                unresolved_observation_ids=unresolved,match_id=None,frame_timestamp=None)
