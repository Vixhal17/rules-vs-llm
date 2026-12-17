# FireAi — Project A & Project B

- **Install:** `py -m venv .venv`, then `.venv\Scripts\activate`, then `py -m pip install -r requirements.txt`
- **API key (only for `--live`):** copy `.env` with `GEMINI_API_KEY=...` (not needed for replay)
- **Run (replay):** `py run_all.py` (~6 min; downloads NYC 311 data if missing and verifies SHA-256)
- **Run (live API on cache misses):** `py run_all.py --live`
- **What is replayed:** all 492 Gemini responses from `replay/` (direct LLM, 10x determinism, parser, LLM batch/row, and hybrid pipeline); all pytest suites, compiled checks, profiler, cleaner, and rule/statistical detectors execute live locally.
- **Reports:** [Project A](project_a/RESULTS_A.md) · [Project B](project_b/RESULTS_B.md) · [Decision Matrix](DECISION_MATRIX.md) · [AI Usage](AI_USAGE.md)
