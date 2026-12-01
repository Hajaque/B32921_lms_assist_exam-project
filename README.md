# LMS Assist — CSC2115 Prompt Engineering Project

**Provider:** Groq API (OpenAI-compatible endpoint)  
**Default model:** `openai/gpt-oss-120b` (fixed across the project)  
**Framework:** OpenAI Python SDK / OpenAI Agents SDK connected to Groq  
**Data:** Appendix C mock records only; no production SACCO data.

All API calls in scripts and notebooks are fixed to `openai/gpt-oss-120b`; do not override the model.

This project is designed around the CSC2115 Advent 2026 examination Tasks 1–8. Do not present generated or placeholder evaluation values as actual results: run the API notebooks with your own key, save outputs, and interpret them yourself for the oral defence.

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m ipykernel install --user --name lms_assist --display-name "Python (LMS Assist)"
$env:GROQ_API_KEY="your_key_here"
jupyter notebook
```

Open the notebooks in order and select **Python (LMS Assist)**:

| Notebook | Exam task | What it does |
|---|---|---|
| `01_foundations.ipynb` | 1 | Tokenizer estimates, model settings test, foundations |
| `02_persona.ipynb` | 2 | Four Pillars system prompt, T-C-P-F template, prompt tests |
| `03_triage.ipynb` | 3 | Zero/few-shot classification for M1–M12, accuracy, JSON failure handling |
| `04_rag_and_reasoning.ipynb` | 4 | Clause RAG, M6/M10 comparison, M12 tool arithmetic check, unanswerable query |
| `05_agent_and_workflow.ipynb` | 5 | Tools, workflow DAG, complaint chain, M2/M3/M12 agent demonstrations |
| `06_evaluation.ipynb` | 6 | 17-case evaluation, rubric, judge, refinement comparisons |
| `07_cost_memo.ipynb` | 7 | Token/cost estimate and optimisation calculations; requires current prices and measured usage |
| `08_redteam.ipynb` | 8 | Red-team cases and defence comparisons |

## Offline checks (no key required)

From this folder:

```powershell
python test_offline.py
```

The tests cover loan formulas and limits, verification and lockout, policy retrieval, ticket creation, injection screening and safety checks. A successful offline test is not a live model/API test.

## API key safety

- Do not write a key into a notebook, script, report or repository.
- Use the environment variable above or the hidden notebook prompt.
- Never share a screenshot with the key visible.
- Mock records and tickets are fictional.

## Project files

- `lms_core.py`: testable core calculations, mock account verification, policy retrieval, triage validation, ticket/safety logic.
- `lms_agent.py`: Groq-backed Agents SDK loop and tool wrappers.
- `appendix_a.txt`: policy extract (source of truth).
- `prompts/` and `prompts.md`: versioned prompt library.
- `outputs/`: generated CSV/JSON evaluation artifacts and DAG image.
- `report_draft.md`: full report text scaffold; complete marked placeholders with real results.
- `LMS_Assist_Full_Report.pdf`: printable PDF report draft included in the project ZIP.
- `slides_outline.md`, `defence_cheatsheet.md`, `ai_use_log.md`, `rubric.md`: supporting deliverables.

## Before submission

1. Run all notebooks from top to bottom with the key set; save outputs and export evaluation CSVs.
2. Complete all `[PASTE]`, `[WRITE]`, and similar report placeholders using your actual results and analysis.
3. Verify the latest pricing page, record the URL and date, and fill in Task 7 calculations.
4. Create your final PDF report (maximum 15 pages excluding appendices) and defence slides (maximum 10 slides) from your own verified work.
5. Explain every prompt, function, test and result in your oral defence.
6. Search files for accidental API keys before submission.

## Groq endpoint

The code uses `https://api.groq.com/openai/v1`. The `openai` package is used as a compatible client; it does **not** mean the calls are sent to OpenAI. Check Groq's model availability and feature support at the time you run the project.
