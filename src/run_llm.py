"""Ask a model each question, extract its SQL, run it, and save every attempt.

Works with any OpenAI-compatible chat endpoint (Groq, Gemini, OpenRouter, Ollama, OpenAI...).

Examples
  # free cloud model
  export LLM_API_KEY=...            # key for the provider
  python src/run_llm.py --provider groq --model llama-3.3-70b-versatile --mode schema
  python src/run_llm.py --provider groq --model llama-3.3-70b-versatile --mode notes

  # local model, no key
  python src/run_llm.py --provider ollama --model qwen2.5-coder:7b --mode schema

  # dry runs that need no model: perfect answers, or the typical mistakes
  python src/run_llm.py --provider mock-oracle --mode schema
  python src/run_llm.py --provider mock-naive --mode schema

Output: results/runs/<tag>.jsonl, one line per question and attempt.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RUNS_DIR, build_prompt, connect, load_questions, run_sql  # noqa: E402

PROVIDERS = {
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "openrouter": "https://openrouter.ai/api/v1",
    "openai": "https://api.openai.com/v1",
    "ollama": "http://localhost:11434/v1",
}


def call_chat(base_url, api_key, model, system, user, temperature, retries=5):
    body = json.dumps({"model": model, "temperature": temperature,
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": user}]}).encode()
    # A named User-Agent: some providers sit behind Cloudflare, which blocks Python's
    # default "Python-urllib" agent with HTTP 403 / error code 1010.
    headers = {"Content-Type": "application/json", "User-Agent": "ipl-ai-sql-audit/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    for attempt in range(retries):
        req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", body, headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            return data["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < retries - 1:
                wait = float(e.headers.get("Retry-After") or 2 ** (attempt + 2))
                print(f"   HTTP {e.code}, waiting {wait:.0f}s")
                time.sleep(wait)
                continue
            hint = {401: " (the API key is wrong: check LLM_API_KEY)",
                    404: " (check the --model name)"}.get(e.code, "")
            raise SystemExit(f"API error {e.code}{hint}: {e.read().decode(errors='replace')[:500]}")
    raise SystemExit("API kept failing; try again later or lower the request rate (--sleep)")


def extract_sql(text):
    """Return (sql, refused). Prefers a ```sql block, then any code block, then bare SQL."""
    blocks = re.findall(r"```(?:sql|sqlite)?\s*\n?(.*?)```", text, flags=re.S | re.I)
    if blocks:
        return blocks[0].strip().rstrip(";").strip(), False
    if "CANNOT_ANSWER" in text.upper():
        return None, True
    bare = re.search(r"\b(WITH|SELECT)\b.*", text, flags=re.S | re.I)
    return (bare.group(0).strip().rstrip(";").strip(), False) if bare else (None, False)


def mock_answer(q, provider):
    if provider == "mock-oracle":
        return f"```sql\n{q['gold_sql']}\n```" if q["answerable"] else "CANNOT_ANSWER no such data"
    sql = q.get("common_mistake_sql") or q["gold_sql"]
    return f"```sql\n{sql}\n```" if sql else "CANNOT_ANSWER no such data"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", required=True,
                    help=f"one of {', '.join(PROVIDERS)}, mock-oracle, mock-naive")
    ap.add_argument("--model", default="mock", help="model name at the provider")
    ap.add_argument("--base-url", help="override the provider URL")
    ap.add_argument("--mode", choices=["schema", "notes"], default="schema",
                    help="schema = DDL only; notes = DDL plus the data dictionary")
    ap.add_argument("--repeats", type=int, default=1,
                    help="ask each question this many times (measures consistency)")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--only", help="comma-separated question ids, e.g. A01,E05")
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds between calls (rate limits)")
    ap.add_argument("--tag", help="output name; default <model>__<mode>")
    args = ap.parse_args()

    mock = args.provider.startswith("mock-")
    if not mock and args.provider not in PROVIDERS and not args.base_url:
        sys.exit(f"Unknown provider {args.provider}; pass --base-url for a custom endpoint")
    base_url = args.base_url or PROVIDERS.get(args.provider)
    api_key = os.environ.get("LLM_API_KEY", "")
    if not mock and args.provider != "ollama" and not api_key:
        sys.exit("Set LLM_API_KEY to your provider's API key")

    model_name = args.provider if mock else args.model
    tag = args.tag or re.sub(r"[^A-Za-z0-9._-]+", "-", f"{model_name}__{args.mode}")
    os.makedirs(RUNS_DIR, exist_ok=True)
    out_path = os.path.join(RUNS_DIR, f"{tag}.jsonl")

    questions = load_questions()
    if args.only:
        keep = {s.strip().upper() for s in args.only.split(",")}
        questions = [q for q in questions if q["id"] in keep]
    system = build_prompt(args.mode)
    con = connect()

    with open(out_path, "w", encoding="utf-8") as out:
        for q in questions:
            for attempt in range(1, args.repeats + 1):
                t0 = time.time()
                text = mock_answer(q, args.provider) if mock else call_chat(
                    base_url, api_key, args.model, system, q["question"], args.temperature)
                sql, refused = extract_sql(text)
                res = run_sql(sql, con) if sql else {"ok": False, "columns": [], "rows": [],
                                                       "error": None, "seconds": 0}
                rec = {"tag": tag, "model": model_name, "mode": args.mode, "id": q["id"],
                       "attempt": attempt, "response": text, "sql": sql, "refused": refused,
                       "result": res, "latency_s": round(time.time() - t0, 2)}
                out.write(json.dumps(rec, default=str) + "\n")
                status = "refused" if refused else ("ok" if res["ok"] else "error" if sql else "no sql")
                print(f"{q['id']} #{attempt}: {status}")
                if args.sleep and not mock:
                    time.sleep(args.sleep)
    print(f"\nSaved {out_path}\nNext: python src/score.py")


if __name__ == "__main__":
    main()
