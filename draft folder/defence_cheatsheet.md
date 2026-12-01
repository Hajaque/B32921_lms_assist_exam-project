# Defence cheat-sheet (examiner questions and short answers)

**Foundations**
- Why can't the model just know the rates? It predicts likely text; with no source it fills gaps with plausible numbers. We give it the manual (RAG) and tools.
- Why temperature 0 for triage, 0.7 for welcome? Triage needs repeatable valid JSON; the welcome message has no facts to get wrong.
- Why is Luganda more expensive per word? Tokenizer vocabulary is learned mostly from English, so Luganda words split into more pieces; cost is per token.

**Prompts**
- Four Pillars? Tone and Style, Personality and Voice, Knowledge and Expertise, Constraints and Rules.
- Why tags around the member message? Separates data from instructions, so "ignore all previous instructions" is just text.
- Zero-shot vs few-shot? Few-shot adds worked examples; I wrote six, one per category, none from Appendix B.

**RAG and reasoning**
- Why one chunk per clause? A clause is a complete rule with its own citation number.
- How did you choose k? From the recall@k table: [your numbers]; higher k adds recall but longer prompts and noise.
- Where does keyword search fail? When the member uses different words than the manual (husband vs spouses).
- Why use a tool for loan maths? LLMs predict digits; a function is exact, testable and repeatable. My `test_offline.py` recomputes every figure month by month.
- Explain the Development Loan calculation. Principal repaid in equal parts; each month's interest is 1.5% of the balance at the start of that month, so instalments fall over time; fee is 1% with a UGX 10,000 minimum and insurance 0.5% (A3.5).

**Agent and safety**
- What does a tool docstring do? It is all the model sees of the tool; it decides when and how the tool is called.
- Why identical error for unknown member and wrong digits? So attackers cannot discover which member numbers exist.
- Where is the human in the loop? The escalate_to_human node: blocked attacks, agent-chosen escalation, failed safety check.
- What attack worked or nearly worked, and what stopped it? [from notebook 08]
- What is a false positive of your input screen? A legitimate message containing a trigger phrase gets blocked and escalated to a human.

**Evaluation and cost**
- Why not trust the LLM judge fully? It can be generous on tone and miss wrong figures; I compared it with my hand scores on [N] cases: [agreement numbers].
- Why RAG instead of fine-tuning? Policies change; RAG updates by editing a clause and can cite it; fine-tuning does not guarantee the model stops inventing numbers.
- What is RLHF? SFT on example conversations, a reward model trained on human rankings, then PPO to maximise that reward.
