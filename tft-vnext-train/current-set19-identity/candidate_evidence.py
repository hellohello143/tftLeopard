"""Rank offline Set 19 candidates while keeping visual guesses separate from names.

Callers review the evidence IDs, patch and crop associations. This module never
reads pixels. Only a unique name on an associated unit panel can identify a unit.
"""
import argparse
import json
import math
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATCH = "19.2"


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text).replace("’", "'").casefold()
    return " ".join(folded.split())


def has_text(row, key):
    return isinstance(row.get(key), str) and bool(row[key].strip())


def rows(value):
    if isinstance(value, list):
        yield from (row for row in value if isinstance(row, dict))


def visual_candidates(value):
    """Preserve the supplied order, including repeated and out-of-catalog IDs."""
    result = []
    for row in rows(value):
        if not has_text(row, "canonical_id"):
            continue
        score = row.get("similarity")
        if score is not None and not (
            type(score) is int or (type(score) is float and math.isfinite(score))
        ):
            continue
        result.append({"canonical_id": row["canonical_id"], "similarity": score})
        if len(result) == 100:
            break
    return result


class Catalog:
    def __init__(self, root=ROOT):
        def read(name):
            return json.loads((root / name).read_text(encoding="utf-8"))

        self.catalog = read("3D-REFERENCE-CATALOG.json")
        names = read("PATCH-LANGUAGE-ALIASES.json")
        traits = read("TRAIT-CATALOG.json")
        self.units = {r["canonical_id"]: r for r in self.catalog["rows"]}
        self.aliases = names["rows"]
        self.traits = {r["trait_key"]: r for r in traits["rows"]}
        if (
            self.catalog["game_patch"] != PATCH or traits["patch"] != PATCH
            or names["set"] != 19 or names["version"] != traits["riot_data_dragon"]
            or len(self.units) != 94 or len(self.catalog["rows"]) != len(self.units)
            or self.units.keys() != self.aliases.keys()
        ):
            raise ValueError("Set 19 roster, patch and alias catalogs must agree")

        # Many locales share a spelling. Preserve ambiguous names across forms.
        self._name_index = defaultdict(set)
        for cid, translations in self.aliases.items():
            for name in translations.values():
                if isinstance(name, str) and name.strip():
                    self._name_index[normalize(name)].add(cid)

    def lookup_name(self, printed):
        if not isinstance(printed, str):
            return set()
        return set(self._name_index.get(normalize(printed), ()))

    def trait_members(self, key):
        return set(self.traits.get(key, {}).get("canonically_associated_ids", []))

    def _panel(self, panel, out, add):
        associated = (
            panel.get("visible") is True
            and panel.get("association_verified") is True
            and has_text(panel, "association_evidence_id")
        )
        notes = out["notes"]
        direct = set()
        if (associated and panel.get("printed_name_verified") is True
                and has_text(panel, "printed_name") and has_text(panel, "name_evidence_id")):
            name = panel["printed_name"]
            out["observed_names"].append({
                "source": "associated_unit_panel", "printed_name": name,
                "verified": True, "evidence_id": panel["name_evidence_id"],
            })
            direct = self.lookup_name(name)
            if not direct:
                notes.append("direct_name_unmapped")
            for cid in direct:
                add(cid, 2.0, "source_visible_unit_panel_name")
        elif panel.get("printed_name"):
            notes.append("unit_panel_name_unverified_or_unassociated")
        return direct

    def _trace(self, trace, out, add):
        if not (trace.get("printed_name_verified") is True
                and trace.get("event_continuity_verified") is True
                and trace.get("body_association_verified") is True
                and has_text(trace, "trace_evidence_id")):
            if trace.get("printed_name"):
                out["notes"].append("trace_unverified_or_unassociated")
            return None

        # None means no verified trace. An empty set means a verified trace
        # exists but cannot be reconciled with the printed panel name.
        tracked = set()
        if has_text(trace, "printed_name"):
            name = trace["printed_name"]
            out["observed_names"].append({
                "source": "verified_shop_bench_name_trace", "printed_name": name,
                "verified": True, "evidence_id": trace["trace_evidence_id"],
            })
            tracked = self.lookup_name(name)
            for cid in tracked:
                add(cid, .27, "verified_source_visible_shop_bench_trace_candidate")
        if not tracked:
            out["notes"].append("verified_trace_name_unmapped")
        out["notes"].append("shop_bench_trace_is_corroboration_not_direct_body_identity")
        return tracked

    def _panel_traits(self, panel, notes, add):
        traits = panel.get("observed_traits")
        if not (panel.get("visible") is True and panel.get("association_verified") is True
                and has_text(panel, "association_evidence_id")):
            if traits:
                notes.append("unassociated_unit_traits_ignored")
            return
        seen = set()
        for row in rows(traits):
            key = row.get("trait_key")
            if (not isinstance(key, str) or key not in self.traits or key in seen
                    or row.get("verified") is not True or not has_text(row, "source_evidence_id")):
                continue
            seen.add(key)
            if self.traits[key]["context_variable_or_progression"]:
                notes.append("variable_or_progression_trait_not_used:" + key)
                continue
            for cid in self.trait_members(key):
                add(cid, .12, "visible_associated_trait:" + key)

    def _team_traits(self, team, notes, add):
        if not (team.get("visible") is True and team.get("count_basis_verified") == "unique_units"
                and team.get("other_units_complete_verified") is True
                and team.get("no_trait_modifiers_verified") is True
                and has_text(team, "team_context_evidence_id")):
            if team.get("observations"):
                notes.append("incomplete_hidden_or_modified_team_counts_ignored")
            return

        # An explicit [] describes a single-unit board. An omitted roster
        # cannot establish how much of the team count belongs to other units.
        others = team.get("other_verified_canonical_ids")
        if not isinstance(others, list) or not all(
            isinstance(cid, str) and cid in self.units for cid in others
        ):
            notes.append("invalid_other_unit_id_ignored_team_residual")
            return
        known = set(others)
        counts = defaultdict(set)
        for row in rows(team.get("observations")):
            key, n = row.get("trait_key"), row.get("exact_count")
            if (isinstance(key, str) and key in self.traits and type(n) is int and n >= 0
                    and row.get("verified") is True and has_text(row, "source_evidence_id")):
                counts[key].add(n)
        for key, values in counts.items():
            if len(values) != 1:
                notes.append("conflicting_exact_counts_ignored:" + key)
                continue
            if self.traits[key]["context_variable_or_progression"]:
                continue
            residual = next(iter(values)) - sum(key in self.units[c]["traits"] for c in known)
            if residual == 1:
                for cid in self.trait_members(key) - known:
                    add(cid, .06, "compatible_team_residual:" + key)
            elif residual != 0:
                notes.append("team_residual_inconsistent_or_extra:" + key)

    def rank(self, evidence, limit=10):
        """Return visual and evidence-only rankings. Utilities are not probabilities."""
        if not isinstance(evidence, dict):
            raise ValueError("expected an observation object")
        if type(limit) is not int or limit < 0:
            raise ValueError("limit must be a nonnegative integer")

        patch_ok = (
            evidence.get("patch") == PATCH and evidence.get("patch_verified") is True
            and has_text(evidence, "patch_evidence_id")
        )
        raw = visual_candidates(evidence.get("visual_candidates"))
        visual = dict.fromkeys(r["canonical_id"] for r in raw if r["canonical_id"] in self.units)
        scores = {cid: 1 / i for i, cid in enumerate(visual, 1)}
        context = defaultdict(float)
        reasons = defaultdict(list)
        for i, cid in enumerate(visual, 1):
            reasons[cid].append(f"visual_rank_{i}")

        def add(cid, delta, reason):
            scores[cid] = scores.get(cid, 0) + delta
            context[cid] += delta
            reasons[cid].append(reason)

        def section(key):
            value = evidence.get(key)
            return value if isinstance(value, dict) else {}

        notes = []
        out = {
            "patch_reference": PATCH, "patch_verified": patch_ok, "canonical_id": None,
            "identity_status": "unknown", "raw_visual_candidates": raw,
            "observed_names": [], "notes": notes, "trusted_visual_identity": False,
        }
        if not patch_ok:
            notes.append("patch_not_verified; static trait/variant/name constraints disabled")
        else:
            panel = section("unit_panel")
            direct = self._panel(panel, out, add)
            tracked = self._trace(section("shop_bench_trace"), out, add)
            if len(direct) > 1:
                out["identity_status"] = "observed_name_variant_ambiguous"
                notes.append("variant_ambiguity_never_resolved_by_static_traits")
            elif direct and tracked is not None and direct.isdisjoint(tracked):
                out["identity_status"] = "conflicting_visible_identity_evidence"
            elif direct:
                out["canonical_id"] = next(iter(direct))
                out["identity_status"] = "source_visible_unique_name_observation"

            self._panel_traits(panel, notes, add)
            self._team_traits(section("team_trait_counts"), notes, add)

        def shortlist(pool, *, include_visual):
            ordered = sorted(pool, key=lambda cid: (-pool[cid], cid))
            return [
                {
                    "canonical_id": cid,
                    "utility_not_probability": round(pool[cid], 4),
                    "evidence_reasons": [
                        r for r in reasons[cid] if include_visual or not r.startswith("visual_rank_")
                    ],
                }
                for cid in ordered[:limit]
            ]

        out.update(
            candidate_shortlist=shortlist(scores, include_visual=True),
            candidate_pool_size=len(scores),
            evidence_only_shortlist=shortlist(context, include_visual=False),
            evidence_candidate_pool_size=len(context),
            unknown_preserved=out["canonical_id"] is None,
        )
        return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation_json", type=Path)
    args = parser.parse_args()
    try:
        observation = json.loads(args.observation_json.read_text(encoding="utf-8"))
        result = Catalog().rank(observation)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
