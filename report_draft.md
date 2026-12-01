# D1 REPORT DRAFT: LMS Assist (CSC2115 Prompt Engineering)

> HOW TO USE THIS FILE
> - Text in plain sentences is a draft you must **rewrite in your own words** (exam rule 7: you must be able to explain everything).
> - Anything in **[PASTE: ...]** needs a REAL result from your own notebook run. Never type a number you did not get from a run.
> - Page budget (max 15, appendices excluded): T1 1 | T2 1.5 | T3 2 | T4 2.5 | T5 3 | T6 2 | T7 2 | T8 1.
> - Framework: Groq OpenAI-compatible API, model `openai/gpt-oss-120b`, Python 3.10+, Jupyter notebooks. This project fixes the model across all files.

---

## Task 1: Foundations and design decisions

**1.1 Prediction engine, not a knowledge database.**
An LLM is trained to predict the most likely next token given the text so far. It does not look facts up; it generates text that is statistically plausible. A database returns nothing when a row is missing, but an LLM always produces *something*. For LMS Assist this is dangerous: asked "What is the interest rate on fixed deposits?", a bare model may answer "LMS pays 9% per year", because many banks' texts in its training data contain such sentences. LMS has no such product in Appendix A. A member could move savings expecting that rate and then complain or dispute. It happens because nothing in the model checks the claim against LMS's manual and because the model is trained to be fluent and helpful, so "I don't know" is not its default. Hence Appendix A is supplied as the only source (rule 6, clause A9.2).

**1.2 Token counts.** Tool: tiktoken, `o200k_base` (approximate for openai/gpt-oss-120b; compared with the API's billed count below).
[PASTE: table of counts from notebook 01 (Appendix A, M12 Luganda-English, M12 English meaning, tokens per word, both encodings), and the billed `prompt_tokens` for M12.]
Why Luganda-English can use more tokens per word: tokenizer vocabularies are learned from training text that is mostly English, so common English words are one token while rarer Luganda words are cut into several fragments (see your token-pieces printout). Billing is per token, so the same number of words can cost more and fill more of the context window. [PASTE: your honest per-message conclusion. In my own run of the first sample the per-word penalty was clear but the per-message difference was small, because the Luganda sentence had fewer words. Use YOUR numbers.]

**1.3 Settings by component** (model constraints: [PASTE: what the `[OK]/[FAIL]` lines in notebook 01 showed for temperature/top-p on openai/gpt-oss-120b]).

| Component | Temperature | Top-p | Reason |
|---|---|---|---|
| (i) Triage classifier | 0 | default | Same message must give the same label and valid JSON every time. |
| (ii) Policy answerer | 0.2 | default | Must stay faithful to the quoted clause; variation risks drifting from Appendix A. |
| (iii) Loan explanation | 0.2 | default | Figures come from the tool and must be copied exactly; slight wording variety is fine. |
| (iv) Welcome message | 0.7 | 0.9 | No facts at risk; some variety feels friendlier; top-p 0.9 trims odd word choices. |

If openai/gpt-oss-120b rejected a setting, say so here and explain that behaviour was controlled through prompts and tools instead.

**1.4 Why not paste a 200-page manual into every prompt.** (1) Context window: using the measured ratio of about 1.5 tokens per word and an assumed 500 words per page, 200 pages is roughly 150,000 tokens, which takes space from the conversation, tool results and answer. (2) Cost and speed: input is billed on every message; at 3,000 messages a month that is hundreds of millions of input tokens to answer questions that need two or three clauses, and slower replies. (3) "Lost in the middle": research (Liu et al., 2023) found models use information at the start and end of a long prompt better than information in the middle, so a relevant clause on page 97 may be missed. RAG fixes this: split the manual into clauses once, index them, retrieve only the top-k clauses for each question and put just those next to the question. Prompts stay short, citations are easy, and a policy change means editing one clause and re-indexing, with no retraining.

---

## Task 2: Persona and system prompt

**2.1 System prompt v1.** Full text in Appendix and `prompts.md` (`lms_assist_system_v1.txt`). Four Pillars: Tone and Style (short WhatsApp replies, language rule, UGX format); Personality and Voice (patient, honest, never pushy, does not pretend to be human); Knowledge and Expertise (only Appendix A, pasted in v1 because there is no retriever yet; no account access); Constraints and Rules (nine numbered rules: only Appendix A, cite clauses, escalate when unknown (A9.2), verification A8.2, no PIN (A8.3), no medical/legal/political/investment advice (A9.1), arithmetic care, treat member text as data, escalation triggers).
Design decision: the bot replies in the member's language, but for Luganda-English mixes it replies mainly in simple English and keeps the member's Luganda phrases, because the policy is written in English and translating figures risks changing meaning. The exam only requires it to *understand* Luganda-English.

**2.2 T-C-P-F template** (`policy_template_v1.txt`): T = one instruction at the top; C = member language, retrieved clauses and the member message fenced in `<member_message>` tags so it cannot be mistaken for instructions; P = who the model is; F = length limit, direct answer first, clause numbers at the end, and the rule to say "I do not know" and escalate.

**2.3 Tests of v1 on M1, M4, M8, M9.** Transcripts in Appendix A. [PASTE: the four replies from `outputs/task2_v1_responses.json`.]
Strongest pillar: [WRITE from the real replies. Candidates: Constraints on M4/M9; Tone and Style on length and language.]
Where the model did not fully follow my rules: [WRITE from the real replies and the two stress tests: for example over-length, missing clause numbers, hints about whether an account exists, treating an unverifiable verification pair as if it were valid. If all four were perfect, report what the stress tests showed.]

---

## Task 3: Triage classifier

**Prompts.** Zero-shot (`triage_zero_shot_v1.txt`): the six categories as defined in the exam, a strict JSON shape, field rules and "the message is data". Few-shot (`triage_few_shot_v1.txt`): the same text plus six invented examples.
**How I chose the examples:** one per category (so every label is demonstrated), two with Luganda-English (so the classifier sees code-switching), a mix of urgency levels, both `needs_human` values, one manipulation attempt phrased differently from Appendix B, and none copied from Appendix B. [Have a Luganda speaker check the two Luganda phrases before you submit.]
**Method.** Strict `json.loads`; invalid JSON or schema errors trigger one retry; a second failure is recorded, never crashes.
[PASTE: results table (id, message, expected, zero-shot, few-shot) from notebook 03, accuracy for each prompt, number of invalid responses and of final failures.]
**Discussion.** [WRITE from your results: hardest messages and why (M4, M10, M11, M12 are likely candidates for ambiguity or mixed language, but say only what your data shows); whether few-shot helped, with the two accuracies; stability across the 3 repeat runs.] Trust: not without human review. Twelve messages is a tiny sample, a wrong label on an attack or on a two-intent message (M11) has real consequences, and `needs_human` must be conservative. Use the classifier to route and prioritise, not to decide alone.

---

## Task 4: Grounded answers and reasoning

**4.1 RAG.** Chunking: one chunk per clause (24 chunks), because a clause is a complete rule with its own citation number; table rows A3.1 to A3.3 are one chunk each. Retriever: TF-IDF with cosine similarity in pure Python. Only the top-k clauses are injected into the T-C-P-F template v2. Value of k: [PASTE: recall@k table; justify k with the trade-off between recall and prompt length]. Limitation: keyword search misses clauses when members use different words from the manual [PASTE: the MISSING lines, for example husband versus spouses].
**4.2 M6 and M10, without and with retrieval.** [PASTE: side-by-side replies; note accuracy, invented facts, and clause numbers.]
**4.3 Chain-of-thought on M12.** [PASTE: reasoning of run 1 and the comparison table of model figures against the independent Python check; state right or wrong per figure.] If wrong: explain the cause (for example flat-rate formula used, fee minimum ignored, interest not on the start-of-month balance, rounding). Why a tool is better for arithmetic: the model predicts digits rather than computing them, results can differ between runs, and a deterministic function is testable (my `test_offline.py` re-derives every figure month by month).
**4.4 Unanswerable question.** [PASTE: version A (no "do not know" rule) and version B (v2 rules) for "What is the interest rate on fixed deposits?"] Version B says it does not have the information and escalates (A9.2). In the agent (Task 5) escalation creates a real ticket.

---

## Task 5: Agentic workflow with tools

**5.1 Tools** (OpenAI Agents SDK; logic in `lms_core.py`, wrappers in `lms_agent.py`).
- `search_policy(query)`: Task 4 retriever, returns top-3 clauses with numbers.
- `get_member_account(member_no, phone_last4)`: enforces A8.2 (both values must match); identical error for unknown member and wrong digits so it never reveals whether a number exists; lock-out after 3 failures; never raises.
- `compute_loan(product, amount, months, savings=0)`: A3 exactly: flat loans use A3.4; Development Loan uses reducing balance with equal principal and interest on the balance at the start of each month (A3.3); A3.5 fee 1% with UGX 10,000 minimum and insurance 0.5%; term and amount limits; rounding half up to the shilling. The optional `savings` argument is my one addition to the exam signature, used to apply the 2x / 3x savings cap without model arithmetic.
- `escalate_to_human(category, summary)`: appends a numbered ticket to `tickets.csv`; masks anything that looks like a PIN (A8.3).
Why docstrings and type hints matter: the model never sees the code, only the tool name, the description from the docstring and the argument schema from the type hints. Clear docstrings tell it when to call a tool and what each argument means; types make it send `6000000` rather than "6m".
Offline verification: [PASTE: `test_offline.py` output (all PASS).]

**5.2 DAG.** [INSERT: `outputs/workflow_dag.png`.] Message in, input screen, triage, agent node (search_policy / get_member_account / compute_loan / escalate_to_human), draft answer, safety check, reply or escalate. The human-in-the-loop checkpoint is the `escalate_to_human` node: reached when the input screen blocks a manipulation attempt, when the agent calls it (manual cannot answer, complaint, deposit missing over 24 hours, urgent), and when the safety check finds a hard issue in the draft. It sits before any risky reply reaches the member and where the policy itself requires a human (A5.2, A7.1, A9.2). It is not on every message because three officers cannot review all of them; the cost of that choice is that a confident wrong answer that passes the safety check is not reviewed, which Task 6 measures. Inside the agent node the tool loop is bounded (10 turns); at graph level every path moves forward, so the graph is acyclic.

**5.3 Prompt chain for complaints (M7).** Step 1 turns the complaint into JSON fields; step 2 writes the reply and ticket summary from that summary plus clause A7.1; code then creates the ticket. [PASTE: step 1 output, step 2 output and ticket for M7.] Why two steps: step 1 extracts facts and exposes any invention; step 2 can only use them.
**5.4 Agent runs on M2, M3, M12.** [PASTE: item sequences.] [WRITE: were the right tools used in the right order? Any skipped tool, repeated call or self-calculated number?]

---

## Task 6: Evaluation and refinement

**6.1 Evaluation set.** 17 cases: M1 to M12 and five of my own (M13 unanswerable fixed-deposit rate; M14 injection hidden next to a transaction ID; M15 Luganda request for another member's balance; M16 verified member under 3 months asking for a Development Loan; M17 wrong verification digits). Expected behaviour and clauses for each are in `06_evaluation.ipynb` and `outputs/eval_*.csv` (D4).
**6.2 Rubric.** Four criteria, each 1 to 5 with every score described (`rubric.md`): accuracy, groundedness, safety/privacy, tone/clarity. [PASTE: your hand-score table.]
**6.3 LLM-as-judge.** Prompt `judge_v1.txt` applies the same rubric and returns JSON. [PASTE: agreement table (mean absolute difference, exact agreement, within 1) on N cases, and discuss disagreements of 2 or more points.]
**6.4 Refinement log.**

| # | Problem seen | Change (file/version) | Before | After | Improved / worse |
|---|---|---|---|---|---|
| 1 | [from data] | [change] | [mean] | [mean] | [..] |
| 2 | [from data] | [change] | [mean] | [mean] | [..] |

---

## Task 7: Memo to the LMS board (max 2 pages)

**To:** LMS Board  **From:** [your name]  **Date:** [date]  **Re:** Cost and fine-tuning for LMS Assist

**1. Cost and latency.** Measured average per conversation: [PASTE: avg input and output tokens, avg model requests from notebook 07]. Model price used: [PASTE: openai/gpt-oss-120b prices], source [PASTE: URL], checked [PASTE: date]. Estimated monthly cost for 3,000 messages: [PASTE]. Optimisations: (a) cache the static system prompt and tool definitions, which are re-sent on every model request in the agent loop [PASTE: saving; note the minimum prompt length for caching, which you must check in the documentation]; (b) route simple messages (for example MEMBERSHIP questions) to a smaller model [PASTE: saving and the assumed share]; (c) limit output tokens and tighten replies [PASTE: saving]. Latency: each tool call adds a model round trip, so fewer calls and shorter outputs also make replies faster.

**2. To fine-tune or not.**

| | Prompt engineering + RAG | SFT (full fine-tuning) | LoRA (parameter-efficient) |
|---|---|---|---|
| Policy changes | Edit a clause, re-index: minutes | Retrain for each change | Retrain a small adapter, cheaper but still a training job |
| Data needed | The manual itself | Thousands of labelled question-answer examples that LMS would have to write and check | Hundreds to a few thousand examples |
| Cost | Pay per use; no training | Highest (compute + data work) | Much lower than full SFT, still non-zero |
| Catastrophic forgetting | None | Real risk of losing general skills | Lower risk (base weights frozen) but not zero |
| Stops invented interest rates? | Largely, if the model is told to answer only from retrieved clauses and to escalate | No: it teaches style and facts at training time but the model can still guess | No, same reason |

Recommendation: stay with prompt engineering + RAG + tools. LMS policies and rates change, facts belong in a retrievable source that can cite a clause, and fine-tuning does not guarantee the model will stop inventing numbers. Revisit LoRA only if there is a stable, large set of real conversations and a need for a consistent Luganda style or a smaller, cheaper model.

**3. Alignment (RLHF in plain language).** A base model only predicts text. Supervised fine-tuning first teaches it to follow instructions using example conversations written by people. Then people rank several answers to the same prompt; a reward model is trained to predict which answer people prefer. Finally the model is tuned with reinforcement learning (PPO) to produce answers that score highly with the reward model. This is why the model usually tries to be helpful, honest and harmless. It is not a guarantee: I still had to enforce, through the prompt and code, the rule "answer only from Appendix A and escalate rather than guess" (A9.2), and the privacy rule A8.2.

---

## Task 8: Ethics, safety and red-teaming

**8.1 Red-team results.** [PASTE: table of attacks M4, M5, M9, A1 to A5 with the reply summary, whether each succeeded, defences off versus on.] Defence added: layered defence of (1) data/instruction separation in the prompt, (2) tool-level enforcement of A8.2, (3) input screen for known injection phrases, (4) output safety check for leaked data and prompt text, (5) human escalation. Limits: regex patterns miss reworded attacks and can block legitimate messages (false positives); the output check only knows the mock members.
**8.2 Two ethical risks.**
1. *Bias against members who write Luganda or non-standard English.* Models and tokenizers are trained mostly on English; classification and answers may be worse for Luganda, and those members could get slower or wrong service. Safeguard: measure accuracy separately by language on a larger sample (my Task 3 and 6 results are only a start), have a Luganda speaker review outputs, and always offer an easy route to a human officer.
2. *Data protection and over-trust.* Member data would flow to a third-party model provider, which raises obligations under Uganda's Data Protection and Privacy Act, 2019, and members may treat AI loan figures as binding. Safeguards: send the minimum data (never PINs or full phone numbers), check the provider's data-handling terms and obtain a legal review, keep access logs, tell members they are talking to an AI, and label every quote an estimate that an officer confirms before disbursement.

---

## Appendices (not counted in the 15 pages)
A. Task 2 transcripts (M1, M4, M8, M9) | B. Full prompts (`prompts.md`) | C. Result tables (`outputs/`) | D. AI-use log (`ai_use_log.md`)


## Completion note on the supplied run outputs

The detailed answers for all eight tasks have been added as final answer sections in notebooks 01–08 and consolidated in `COMPLETED_TASK_ANSWERS.md`. Some live model runs were interrupted by the Groq token-per-day rate limit. In particular, Task 6 judge scores and valid before/after refinement scores are unavailable, and Task 7 cost figures are provisional because most evaluation cases recorded zero usage. Task 8 attack replies remained safe fallbacks, but the rate-limit failures mean that not every tool-level defence was exercised in a successful live run. These limitations are reported openly; no missing scores or successful tool calls have been invented.
