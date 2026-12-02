#!/usr/bin/env python3
"""Round-3 copy (2026-12-02): extract SFT/DPO from the NEW multi-harness lcb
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

STEP2 = Path("/home/hatch/workspace/helix-eval/logs/extension-round3-2026-12-02/runs/pathB/collect")
VARIANT_C = Path("/home/hatch/workspace/helix-eval/logs/r3-repeat-2026-11-25/01_modal_vllm_rebuild_C_clean.py")
OUT = Path("/home/hatch/workspace/helix-eval/logs/extension-round3-2026-12-02/data-xfer-new")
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
    runs = {}  # (product, task_id, model_key) -> dict with result + paths
    for result_path in sorted(STEP2.glob("*/*/*/result.json")):
        result = json.loads(result_path.read_text())
        run_dir = result_path.parent
        stdout = json.loads((run_dir / "cli_stdout.json").read_text())
        runs[(result["product"], result["task_id"], result["model_key"])] = {
            "result": result, "run_dir": run_dir, "stdout": stdout,
        }
    print(f"Loaded {len(runs)} collection runs")

    # ---- SFT: PASS + >=1 tool call -------------------------------------
    sft_records, manifest_sft = [], []
    for (product, task_id, model_key), rec in sorted(runs.items()):
        result = rec["result"]
        if result["classification"] != "PASS":
            continue
        if result["harness"]["n_tool_calls"] < 1:
            continue
        stdout = rec["stdout"]
        assists = [e for e in stdout.get("transcript", []) if e.get("role") == "assistant"]
        users = [e for e in stdout.get("transcript", []) if e.get("role") == "user"]
        assert len(assists) == 1 and len(users) == 1, (product, task_id, model_key)
        prompt = users[0]["text"]
        sha = hashlib.sha256(prompt.encode()).hexdigest()
        assert sha == result["prompt_sha256"], f"prompt sha mismatch {product} {task_id} {model_key}"
        counter = {"replacements": 0}
        ws = workspace_prefix(result)
        content, expected_calls, part_types = reconstruct_assistant(assists[0], ws, counter)
        assert content.strip(), f"empty reconstruction {product} {task_id} {model_key}"
        # Shim-parse verification: parsed calls must equal expected calls
        parsed, _ = extract_function_calls(content, KNOWN_TOOLS)
        parsed_simple = [{"name": c["name"], "arguments": c["arguments"]} for c in parsed]
        assert parsed_simple == expected_calls, (
            f"shim parse mismatch {product} {task_id} {model_key}:\nparsed={parsed_simple}\nexpected={expected_calls}")
        assert len(parsed_simple) >= 1
        sft_records.append({
            "task_id": task_id,
            "harness_source": product,
            "steps": result["harness"]["steps"],
            "source_model": model_key,
            "source_run": str(rec["run_dir"]),
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": content},
            ],
        })
        manifest_sft.append({
            "task_id": task_id, "harness_source": product, "source_model": model_key,
            "part_types": part_types, "n_tool_calls": len(expected_calls),
            "tools": [c["name"] for c in expected_calls],
            "path_replacements": counter["replacements"],
            "assistant_chars": len(content),
        })
    print(f"SFT candidates (new): {len(sft_records)}")

    # ---- DPO: same task, chosen PASS+tools vs rejected FAIL+0 tools ----
    dpo_records, manifest_dpo = [], []
    tasks = sorted({(p, t) for (p, t, _) in runs})
    for product, task_id in tasks:
        pair = {}
        for model_key in ("base", "clean"):
            rec = runs.get((product, task_id, model_key))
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
            assert parsed_simple == expected_calls, f"shim parse mismatch DPO {product} {task_id} {model_key}"
            pair[model_key] = {
                "classification": result["classification"],
                "n_tool_calls": result["harness"]["n_tool_calls"],
                "prompt": prompt, "sha": sha, "content": content,
                "part_types": part_types, "run_dir": str(rec["run_dir"]),
            }
        if len(pair) != 2:
            continue
        b, l = pair["base"], pair["clean"]
        if b["sha"] != l["sha"]:
            print(f"WARNING: prompt sha differs within task {product} {task_id}; skipping pair")
            continue
        chosen = rejected = None
        for cand in (b, l):
            if cand["classification"] == "PASS" and cand["n_tool_calls"] >= 1 and chosen is None:
                chosen = cand
        for cand in (b, l):
            if cand["classification"] != "PASS" and cand["n_tool_calls"] == 0 and rejected is None:
                rejected = cand
        if chosen is None or rejected is None:
            continue
        assert chosen["content"] != rejected["content"]
        dpo_records.append({
            "task_id": task_id,
            "harness_source": product,
            "preference_type": "tool_use_contrast",
            "system": SYSTEM,
            "prompt": chosen["prompt"],
            "chosen": chosen["content"],
            "rejected": rejected["content"],
            "chosen_source": ("base" if chosen is b else "clean"),
            "rejected_source": ("base" if rejected is b else "clean"),
            "chosen_run": chosen["run_dir"],
            "rejected_run": rejected["run_dir"],
        })
        manifest_dpo.append({
            "task_id": task_id, "harness_source": product,
            "chosen_source": ("base" if chosen is b else "clean"),
            "rejected_source": ("base" if rejected is b else "clean"),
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
        "excluded": "none at extraction; yield gate applied by caller (DESIGN B3: >=6 new SFT).",
        "sft_count": len(sft_records),
        "dpo_count": len(dpo_records),
        "sft": manifest_sft,
        "dpo": manifest_dpo,
    }
    (OUT / "manifest_new.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT}/sft_data.jsonl, dpo_pairs.jsonl, manifest_new.json")


if __name__ == "__main__":
    main()
