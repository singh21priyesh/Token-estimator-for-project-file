"""
Codebase Token Counter
Run this script in your project root folder to estimate token usage.
Usage: python count_tokens.py
"""

import os
import sys

try:
    import tiktoken
except ImportError:
    print("Installing tiktoken...")
    os.system(f"{sys.executable} -m pip install tiktoken")
    import tiktoken

# ─── SETTINGS ───────────────────────────────────────────
SUPPORTED_EXTENSIONS = {
    '.py', '.js', '.jsx', '.ts', '.tsx',
    '.html', '.css', '.scss', '.json',
    '.md', '.txt', '.env.example',
    '.yaml', '.yml', '.toml', '.cfg', '.ini'
}

SKIP_FOLDERS = {
    'node_modules', '.git', '__pycache__', '.venv',
    'venv', 'env', 'dist', 'build', '.next',
    'coverage', '.pytest_cache', 'migrations'
}
# ────────────────────────────────────────────────────────


def format_number(n):
    return f"{n:,}"


def estimate_cost(tokens):
    # Claude Pro: flat $20/month
    # Claude API pricing (approximate per million tokens)
    api_input_cost = (tokens / 1_000_000) * 3.0   # $3 per 1M input tokens
    api_output_cost = (tokens / 1_000_000) * 15.0  # $15 per 1M output tokens
    return api_input_cost, api_output_cost


def get_claude_assessment(total_tokens):
    if total_tokens < 50_000:
        return "✅ Very Small — Claude Pro handles easily in ONE session"
    elif total_tokens < 200_000:
        return "✅ Small-Medium — Claude Pro handles comfortably in ONE session"
    elif total_tokens < 500_000:
        return "⚠️  Medium-Large — Claude Pro needs 2-3 focused sessions"
    elif total_tokens < 1_000_000:
        return "⚠️  Large — Split into 4-5 sessions or use Claude API"
    else:
        return "❌ Very Large — Claude API recommended, split into many sessions"


def count_tokens_in_project(root_dir="."):
    enc = tiktoken.get_encoding("cl100k_base")

    total_tokens = 0
    total_files = 0
    skipped_files = 0
    file_breakdown = []

    print(f"\n📁 Scanning: {os.path.abspath(root_dir)}")
    print("=" * 60)

    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Skip unwanted folders
        dirnames[:] = [d for d in dirnames if d not in SKIP_FOLDERS]

        for filename in filenames:
            ext = os.path.splitext(filename)[1].lower()
            if ext not in SUPPORTED_EXTENSIONS:
                skipped_files += 1
                continue

            filepath = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(filepath, root_dir)

            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()

                tokens = len(enc.encode(content))
                size_kb = os.path.getsize(filepath) / 1024

                total_tokens += tokens
                total_files += 1
                file_breakdown.append((rel_path, tokens, size_kb))

            except Exception as e:
                skipped_files += 1

    # Sort by token count descending
    file_breakdown.sort(key=lambda x: x[1], reverse=True)

    # ─── PRINT RESULTS ───────────────────────────────────

    print(f"\n{'FILE':<55} {'TOKENS':>10} {'SIZE':>8}")
    print("-" * 75)

    for rel_path, tokens, size_kb in file_breakdown:
        display_path = rel_path if len(rel_path) <= 55 else "..." + rel_path[-52:]
        print(f"{display_path:<55} {format_number(tokens):>10} {size_kb:>6.1f}KB")

    print("=" * 75)

    # ─── SUMMARY ─────────────────────────────────────────
    api_in, api_out = estimate_cost(total_tokens)

    print(f"""
📊 SUMMARY
{'='*60}
  Total Files Scanned    : {format_number(total_files)}
  Files Skipped          : {format_number(skipped_files)}
  Total Tokens           : {format_number(total_tokens)}
  Estimated Words        : {format_number(int(total_tokens * 0.75))}
  Estimated Pages        : ~{int(total_tokens / 400)} pages

💰 COST ESTIMATE
{'='*60}
  Claude Pro ($20/mo)    : Flat rate — no per-token charge
  Claude API (input)     : ~${api_in:.2f} per full read
  Claude API (output)    : ~${api_out:.2f} per full rewrite

🤖 CLAUDE ASSESSMENT
{'='*60}
  {get_claude_assessment(total_tokens)}

  Context Window         : 200,000 tokens max per session
  Your Codebase          : {format_number(total_tokens)} tokens
  Fits in one session?   : {'✅ YES' if total_tokens <= 180_000 else '❌ NO — needs splitting'}

📋 TOP 10 LARGEST FILES
{'='*60}""")

    for rel_path, tokens, size_kb in file_breakdown[:10]:
        print(f"  {format_number(tokens):>8} tokens  →  {rel_path}")

    print(f"\n{'='*60}")
    print("Done! Use this info to plan your Claude sessions wisely.")
    print("=" * 60)


if __name__ == "__main__":
    # Run in current directory or pass a path as argument
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    count_tokens_in_project(target)
