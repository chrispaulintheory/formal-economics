# Formal Economics — The Economic Discovery Lab

Interactive educational website helping complete beginners understand why economists disagree, how causal inference and scientific warrants work, what Formal Economics has accomplished (and where it failed), and what comes next in Milestones 7–10.

## Local Launch on macOS (Single Command)

From the repository root (`/Volumes/projects/formal_economics`):

```bash
bash website/launch.sh
```

Then open **http://127.0.0.1:8765** in your browser.

This launches a single local server (`website/server/m7_bridge.py`) using the existing project virtualenv (`research/milestone-5/.venv/bin/python`) that serves:
1. The built production web application (`website/dist/`).
2. Live read-only Milestone 7 Python research engine endpoints (`/api/m7/timing-experiment`, `/api/m7/warrant-validate`, `/api/m7/inadequacy-diagnose`) — automatically connecting Lessons 6, 9, and 11 directly to the frozen `m7` v7.0.1 engine!

### Developer HMR Mode

To run Vite with hot-module reload alongside the M7 bridge:

```bash
bash website/launch.sh --dev
```

(Frontend at `http://127.0.0.1:5173`, proxying `/api/m7/*` to `http://127.0.0.1:8765`.)

### Standalone Browser Mode (No Python Required)

```bash
cd website
pnpm run dev:ui
```

Every interactive simulation gracefully falls back to reproducible seeded browser simulations when the Python bridge is not running, and clearly displays a **Browser Mode** vs. **Live M7 Engine** badge in the top bar.

## Updating for Future Milestones & Reviews

1. Run `python3 website/scripts/sync_research_data.py` after committing new machine-readable results or public review aggregates (strictly read-only; never accesses sealed answer keys).
2. Add the milestone record and updated capability statuses in `website/src/data/projectData.ts`.
3. Rebuild with `cd website && pnpm run build`.
4. Never modify frozen milestone implementations (`research/milestone-*`) or independent review artifacts (`research/reviews/*`).
