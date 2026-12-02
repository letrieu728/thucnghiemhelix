#!/usr/bin/env python3
"""Round-3c copy (2026-12-02): extract SFT/DPO from collection ROUND 3
(runs/collect3a|collect3b-s1|collect3b-s2|collect3c-s1|collect3c-s2/
<product>/<arm>/<task>/) for helix-lora-xfer2, per ADDENDUM.md in
extension-round3c-2026-12-02/. Same extraction rules as the round-3b r2
copy (SFT = PASS + >=1 tool call; DPO = same task+harness, chosen
PASS+tools, rejected FAIL+0 tools, same prompt sha; Hermes <tool_call>
reconstruction; tool_result dropped; path normalization; shim-parse
verified per example). Differences vs the r2 copy ONLY: (1) sources =
round-3 roots with arm tags (xfer-t0 / xfer07-s1 / xfer07-s2 /
clean07-s1 / clean07-s2); (2) SFT deduped by sha256(task_id + assistant
content) WITHIN round 3 and against round-3b data-xfer SFT (37) — only
NEW examples are written; (3) DPO at most 1 pair per (product, task),
candidates in preference order [xfer-t0, xfer07-s1, xfer07-s2,
clean07-s1, clean07-s2] for both chosen and rejected, deduped against
round-3b data-xfer DPO (7) by sha256(task_id + chosen + rejected);
(4) output dir data-xfer-new3/; (5) yield gate (>=10 NEW multi-harness
SFT, cumulative >=23 vs round-3b's 13) applied by the caller per
ADDENDUM §2.

Round-3b copy (2026-12-02): extract SFT/DPO from collection ROUND 2
(runs/collect2a|collect2b|collect2c/<product>/<arm>/<task>/) for
helix-lora-xfer, per ADDENDUM.md in extension-round3b-2026-12-02/.
Same extraction rules as the round-3 copy (SFT = PASS + >=1 tool call;
DPO = same task+harness, chosen PASS+tools, rejected FAIL+0 tools, same
prompt sha; Hermes <tool_call> reconstruction; tool_result dropped; path
normalization; shim-parse verified per example). Differences vs the
round-3 copy ONLY: (1) sources = round-2 roots with arm tags
(realtool / clean-s1 / clean-s2) instead of round-1 collect root;
(2) SFT deduped by sha256(task_id + assistant content); (3) DPO at most
1 pair per (product, task), candidates in preference order
[realtool, clean-s1, clean-s2] for both chosen and rejected;
(4) output dir data-xfer-new2/; (5) cumulative yield gate (>=6 new SFT
incl. round-1's 4) applied by the caller per ADDENDUM §2.

Round-3 copy (2026-12-02): extract SFT/DPO from the NEW multi-harness lcb
trace collection (runs/pathB/collect/<product>/<arm>/<task>/) for
helix-lora-xfer. Same extraction rules as the REBUILD-fix original (SFT =
PASS + >=1 tool call; DPO = same task+harness, chosen PASS+tools, rejected
FAIL+0 tools, same prompt sha; Hermes <tool_call> reconstruction; tool_result
dropped; path normalization; shim-parse verified per example). Differences
ONLY: (1) source = round-3 collection runs (opencode + hermes-agent, arms
base/clean); (2) opencode part types handled: "custom" (harness step
metadata, not model output) dropped, "reasoning" kept verbatim as text
(all 60 reasoning parts in the 02/12 Phase-1 opencode runs were empty);
(3) harness_source = actual product; (4) no hard 40/9 count gates (counts
reported; the >=6-new-SFT yield gate is applied by the caller per DESIGN B3);
(5) output dir data-xfer-new/; (6) shim imported from the deployed R3
variant-C serve script (identical shim code).

Extract SFT/DPO training data for REBUILD-fix from real-harness traces.

Design basis: DESIGN.md §3 (counts, sources, path normalization).
FORMAT NOTE (material, documented deviation from DESIGN.md §3 literal text):
  DESIGN.md assumed the SFT target is the assistant `text` verbatim in
  `[tool:write] {...}` format "that the shim can parse". Code inspection
  proved that assumption wrong on two counts:
  1. `[tool:name] {json}` is the HARNESS's display rendering of a parsed
     tool_call part (upstream/packages/cli/src/index.ts:4320), NOT what the
     model emitted. Neither vLLM's hermes parser nor the proxy shim parses
     `[tool:...]` markup (no such pattern in 01_modal_vllm_rebuild_C.py).
     Training on it would teach unparseable output.
  2. The transcript assistant `text` field concatenates ALL parts, including
     tool_result parts ("Wrote ...", "Command failed: ...") — environment
     output the model must NOT learn to emit. All 40 SFT candidates contain
     tool_result parts.
  Raw model outputs are NOT recoverable from stored artifacts (transcript
  and session JSONL store parsed parts only; no raw field).
  Reconstruction used here (preserves DESIGN.md's INTENT: targets in a
  format the serving stack parses):
  - Keep model-generated parts only, in order: text parts verbatim +
    tool_call parts re-serialized in Hermes format:
        <tool_call>
        {"name": "<tool>", "arguments": {...}}
        </tool_call>
    Hermes `<tool_call>` is parsed BOTH by vLLM's hermes tool-call parser
    (serving flag --tool-call-parser hermes) AND by the proxy shim
    (_TOOL_CALL_RE in 01_modal_vllm_rebuild_C.py). Argument values are
    verbatim from the structured parts, except path normalization below.
  - Drop tool_result parts.
  - Path normalization (per DESIGN.md §3): replace the run workspace
    absolute path prefix with a relative path ("solution.py"). Verified
    safe: a relative-path write in step 3 completed and resolved against
    the run workspace (hermes-agent/lora/lcb_001_two_sum).
  Verification in this script: for every example, run the REAL shim
  parser (extract_function_calls imported from variant C) on the
  reconstructed text and assert the parsed calls equal the expected calls
  from the trace's structured parts (after normalization).
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

EV3C = Path("/home/hatch/workspace/helix-eval/logs/extension-round3c-2026-12-02")
EV3B = Path("/home/hatch/workspace/helix-eval/logs/extension-round3b-2026-12-02")
# Round-3 collection roots with arm tags (ADDENDUM §1). Missing roots are
# skipped (stage not run).
ROOTS = [
    ("xfer-t0", EV3C / "runs/collect3a"),
    ("xfer07-s1", EV3C / "runs/collect3b-s1"),
    ("xfer07-s2", EV3C / "runs/collect3b-s2"),
    ("clean07-s1", EV3C / "runs/collect3c-s1"),
    ("clean07-s2", EV3C / "runs/collect3c-s2"),
]
VARIANT_C = Path("/home/hatch/workspace/helix-eval/logs/r3-repeat-2026-11-25/01_modal_vllm_rebuild_C_clean.py")
OUT = EV3C / "data-xfer-new3"
OUT.mkdir(parents=True, exist_ok=True)

SYSTEM = "You are an expert autonomous software engineer. Write concise, optimal, robust, and well-tested code that precisely fulfills the user requirements."
KNOWN_TOOLS = ["bash", "edit", "read", "write"]  # as declared by the harness (proxy log)


def load_shim():
    spec = importlib.util.spec_from_file_location("variant_c", VARIANT_C)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.extract_function_calls


def workspace_prefix(result):
    """Absolute workspace dir from the CLI --cwd argv value."""
    argv = result["cli"]["argv"]
    i = argv.index("--cwd")
    return argv[i + 1]


def normalize_text(text, ws_prefix, counter):
    """Replace the run workspace absolute prefix with a relative path."""
    if ws_prefix and ws_prefix in text:
        counter["replacements"] += text.count(ws_prefix)
        text = text.replace(ws_prefix + "/", "").replace(ws_prefix, ".")
    return text


def reconstruct_assistant(entry, ws_prefix, counter):
    """Model-generated content only: text parts verbatim + tool calls in
    Hermes <tool_call> format. tool_result parts dropped."""
    chunks = []
    expected_calls = []  # (name, normalized arguments) for verification
    part_types = []
    for part in entry.get("parts", []):
        ptype = part.get("type")
        part_types.append(ptype)
        if ptype in ("text", "reasoning"):
            chunks.append(normalize_text(part.get("text", ""), ws_prefix, counter))
        elif ptype == "tool_call":
            name = part["toolName"]
            args = dict(part.get("input", {}))
            # Normalize path-like argument values
            for key in ("path", "file_path", "file", "filename", "filepath"):
                if key in args and isinstance(args[key], str):
                    args[key] = normalize_text(args[key], ws_prefix, counter)
            expected_calls.append({"name": name, "arguments": args})
            payload = json.dumps({"name": name, "arguments": args},
                                 ensure_ascii=False, separators=(",", ":"))
            chunks.append(f"<tool_call>\n{payload}\n</tool_call>")
        elif ptype in ("tool_result", "custom"):
            continue
        else:
            raise ValueError(f"Unknown part type: {ptype}")
    return "\n".join(c for c in chunks if c.strip()), expected_calls, part_types


def main():
    extract_function_calls = load_shim()
    runs = {}  # (product, task_id, arm_tag) -> dict with result + paths
    for arm_tag, root in ROOTS:
        if not root.exists():
            print(f"Root missing (stage not run): {root}")
            continue
        for result_path in sorted(root.glob("*/*/*/result.json")):
            if ".attempt" in result_path.parent.name:
                continue  # archived INFRA attempt; scored run is the sibling dir
            result = json.loads(result_path.read_text())
            run_dir = result_path.parent
            stdout = json.loads((run_dir / "cli_stdout.json").read_text())
            key = (result["product"], result["task_id"], arm_tag)
            assert key not in runs, f"duplicate run key {key}"
            runs[key] = {
                "result": result, "run_dir": run_dir, "stdout": stdout,
                "arm_tag": arm_tag,
            }
    print(f"Loaded {len(runs)} collection runs")

    # ---- SFT: PASS + >=1 tool call (all arm tags; deduped) -------------
    # Round-3c: seed the dedupe set with round-3b data-xfer SFT keys so
    # only NEW examples (not already in xfer's training data) are kept.
    def _sft_key(task_id, content):
        return hashlib.sha256((task_id + "\n" + content).encode()).hexdigest()

    seen_sft = set()
    _old_sft_path = EV3B / "data-xfer/sft_data.jsonl"
    for _line in _old_sft_path.read_text(encoding="utf-8").splitlines():
        if _line.strip():
            _rec = json.loads(_line)
            seen_sft.add(_sft_key(_rec["task_id"], _rec["messages"][-1]["content"]))
    print(f"Seeded SFT dedupe set with {len(seen_sft)} keys from round-3b data-xfer")
    unverifiable = []  # round-3c: shim-unverifiable reconstructions, excluded + logged
    sft_records, manifest_sft = [], []
    n_dup = 0
    n_dup_cross = 0
    for (product, task_id, arm_tag), rec in sorted(runs.items()):
        result = rec["result"]
        model_key = result["model_key"]
        if result["classification"] != "PASS":
            continue
        if result["harness"]["n_tool_calls"] < 1:
            continue
        stdout = rec["stdout"]
        assists = [e for e in stdout.get("transcript", []) if e.get("role") == "assistant"]
        users = [e for e in stdout.get("transcript", []) if e.get("role") == "user"]
        assert len(assists) == 1 and len(users) == 1, (product, task_id, arm_tag)
        prompt = users[0]["text"]
        sha = hashlib.sha256(prompt.encode()).hexdigest()
        assert sha == result["prompt_sha256"], f"prompt sha mismatch {product} {task_id} {arm_tag}"
        counter = {"replacements": 0}
        ws = workspace_prefix(result)
        content, expected_calls, part_types = reconstruct_assistant(assists[0], ws, counter)
        assert content.strip(), f"empty reconstruction {product} {task_id} {arm_tag}"
        # Shim-parse verification: parsed calls must equal expected calls.
        # Round-3c deviation from round-3b's assert: a trace whose
        # reconstruction does NOT round-trip through the production shim
        # parser (e.g. it uses a harness tool the shim does not know,
        # such as hermes-agent's `echo`) cannot serve as a verified
        # training target; exclude it, count it, log it (see manifest).
        parsed, _ = extract_function_calls(content, KNOWN_TOOLS)
        parsed_simple = [{"name": c["name"], "arguments": c["arguments"]} for c in parsed]
        if parsed_simple != expected_calls:
            unverifiable.append({"loop": "sft", "product": product, "task_id": task_id,
                                 "arm_tag": arm_tag, "run_dir": str(rec["run_dir"]),
                                 "expected": expected_calls, "parsed": parsed_simple})
            print(f"UNVERIFIABLE SFT skipped {product} {task_id} {arm_tag}")
            continue
        assert len(parsed_simple) >= 1
        # Dedupe exact (task_id, assistant content) — sampling can repeat;
        # also deduped against round-3b data-xfer (seeded above).
        dedupe_key = _sft_key(task_id, content)
        if dedupe_key in seen_sft:
            n_dup += 1
            continue
        seen_sft.add(dedupe_key)
        sft_records.append({
            "task_id": task_id,
            "harness_source": product,
            "steps": result["harness"]["steps"],
            "source_model": model_key,
            "arm_tag": arm_tag,
            "source_run": str(rec["run_dir"]),
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": content},
            ],
        })
        manifest_sft.append({
            "task_id": task_id, "harness_source": product, "source_model": model_key,
            "arm_tag": arm_tag,
            "part_types": part_types, "n_tool_calls": len(expected_calls),
            "tools": [c["name"] for c in expected_calls],
            "path_replacements": counter["replacements"],
            "assistant_chars": len(content),
        })
    print(f"SFT candidates (NEW vs round-3b data-xfer, deduped): {len(sft_records)} (duplicates dropped: {n_dup})")

    # ---- DPO: same task, chosen PASS+tools vs rejected FAIL+0 tools ----
    # Round-3b: at most 1 pair per (product, task); candidates in
    # preference order [realtool, clean-s1, clean-s2] for both sides.
    PREFERENCE = ("xfer-t0", "xfer07-s1", "xfer07-s2", "clean07-s1", "clean07-s2")
    dpo_records, manifest_dpo = [], []
    _old_dpo_keys = set()
    _old_dpo_path = EV3B / "data-xfer/dpo_pairs.jsonl"
    for _line in _old_dpo_path.read_text(encoding="utf-8").splitlines():
        if _line.strip():
            _rec = json.loads(_line)
            _old_dpo_keys.add(hashlib.sha256(
                (_rec["task_id"] + "\n" + _rec["chosen"] + "\n" + _rec["rejected"]).encode()
            ).hexdigest())
    print(f"Seeded DPO dedupe set with {len(_old_dpo_keys)} keys from round-3b data-xfer")
    tasks = sorted({(p, t) for (p, t, _) in runs})
    for product, task_id in tasks:
        cands = {}
        for arm_tag in PREFERENCE:
            rec = runs.get((product, task_id, arm_tag))
            if rec is None:
                continue
            result = rec["result"]
            stdout = rec["stdout"]
            assists = [e for e in stdout.get("transcript", []) if e.get("role") == "assistant"]
            users = [e for e in stdout.get("transcript", []) if e.get("role") == "user"]
            assert len(assists) == 1 and len(users) == 1
            prompt = users[0]["text"]
            sha = hashlib.sha256(prompt.encode()).hexdigest()
            assert sha == result["prompt_sha256"]
            counter = {"replacements": 0}
            ws = workspace_prefix(result)
            content, expected_calls, part_types = reconstruct_assistant(assists[0], ws, counter)
            parsed, _ = extract_function_calls(content, KNOWN_TOOLS)
            parsed_simple = [{"name": c["name"], "arguments": c["arguments"]} for c in parsed]
            if parsed_simple != expected_calls:
                unverifiable.append({"loop": "dpo", "product": product, "task_id": task_id,
                                     "arm_tag": arm_tag, "run_dir": str(rec["run_dir"]),
                                     "expected": expected_calls, "parsed": parsed_simple})
                print(f"UNVERIFIABLE DPO candidate skipped {product} {task_id} {arm_tag}")
                continue
            cands[arm_tag] = {
                "classification": result["classification"],
                "n_tool_calls": result["harness"]["n_tool_calls"],
                "prompt": prompt, "sha": sha, "content": content,
                "part_types": part_types, "run_dir": str(rec["run_dir"]),
                "source_model": result["model_key"],
            }
        if not cands:
            continue
        shas = {c["sha"] for c in cands.values()}
        if len(shas) != 1:
            print(f"WARNING: prompt sha differs within task {product} {task_id}; skipping pair")
            continue
        chosen = rejected = None
        chosen_tag = rejected_tag = None
        for arm_tag in PREFERENCE:
            cand = cands.get(arm_tag)
            if cand and cand["classification"] == "PASS" and cand["n_tool_calls"] >= 1 and chosen is None:
                chosen, chosen_tag = cand, arm_tag
        for arm_tag in PREFERENCE:
            cand = cands.get(arm_tag)
            if cand and cand["classification"] != "PASS" and cand["n_tool_calls"] == 0 and rejected is None:
                rejected, rejected_tag = cand, arm_tag
        if chosen is None or rejected is None:
            continue
        assert chosen["content"] != rejected["content"]
        # Round-3c: skip pairs already present in round-3b data-xfer DPO.
        _pair_key = hashlib.sha256(
            (task_id + "\n" + chosen["content"] + "\n" + rejected["content"]).encode()
        ).hexdigest()
        if _pair_key in _old_dpo_keys:
            continue
        dpo_records.append({
            "task_id": task_id,
            "harness_source": product,
            "preference_type": "tool_use_contrast",
            "system": SYSTEM,
            "prompt": chosen["prompt"],
            "chosen": chosen["content"],
            "rejected": rejected["content"],
            "chosen_source": chosen["source_model"],
            "rejected_source": rejected["source_model"],
            "chosen_arm_tag": chosen_tag,
            "rejected_arm_tag": rejected_tag,
            "chosen_run": chosen["run_dir"],
            "rejected_run": rejected["run_dir"],
        })
        manifest_dpo.append({
            "task_id": task_id, "harness_source": product,
            "chosen_source": chosen["source_model"],
            "rejected_source": rejected["source_model"],
            "chosen_arm_tag": chosen_tag,
            "rejected_arm_tag": rejected_tag,
            "chosen_part_types": chosen["part_types"],
            "rejected_part_types": rejected["part_types"],
        })
    print(f"DPO pairs (new): {len(dpo_records)}")

    with open(OUT / "sft_data.jsonl", "w", encoding="utf-8") as f:
        for rec in sft_records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with open(OUT / "dpo_pairs.jsonl", "w", encoding="utf-8") as f:
        for rec in dpo_records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    manifest = {
        "format_note": "Assistant content = model-generated parts only (text verbatim + tool calls in Hermes <tool_call> format); tool_result parts dropped; workspace absolute paths normalized to relative. See script header for evidence. Shim-parse verified per example against structured parts.",
        "system_prompt": SYSTEM,
        "known_tools": KNOWN_TOOLS,
        "excluded": "Shim-unverifiable reconstructions (round-3c: trace uses a tool the production shim parser does not know, e.g. hermes-agent `echo`; reconstruction does not round-trip) are excluded and listed under `unverifiable_excluded`; yield gate applied by caller (ADDENDUM §2: round-3 NEW multi-harness SFT >=10, cumulative >=23 vs round-3b's 13). SFT/DPO already in round-3b data-xfer are deduped out (not NEW).",
        "sft_count": len(sft_records),
        "sft_exact_duplicates_dropped": n_dup,
        "dpo_count": len(dpo_records),
        "unverifiable_excluded_count": len(unverifiable),
        "unverifiable_excluded": unverifiable,
        "roots": [str(r) for _, r in ROOTS],
        "sft": manifest_sft,
        "dpo": manifest_dpo,
    }
    (OUT / "manifest_new3.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT}/sft_data.jsonl, dpo_pairs.jsonl, manifest_new3.json")


if __name__ == "__main__":
    main()
