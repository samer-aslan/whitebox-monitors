# Prompts

Every prompt the post's experiments sent to a model, word for word as it ran. Fields in `{braces}` are filled per item.

| Prompt | Model | File |
|---|---|---|
| Reference judge (lie labels) | Claude Opus 5 | [`reference_judge.md`](reference_judge.md) |
| Batch instructions (sent with each rubric when a judge ran on a file of items) | as the rubric | [`batch_instructions.md`](batch_instructions.md) |
| Oracle Lens reader | Oracle Lens | `LENS_PROMPT` in [`readouts.py`](../../../whitebox_monitors/readouts.py) |
| NLA reader | NLA | `NLA_PROMPT` in [`readouts.py`](../../../whitebox_monitors/readouts.py) |
| Readout judge | Claude Haiku | [`readout_judge.md`](../../../whitebox_monitors/prompts/readout_judge.md) |
| Text monitor (from Liars' Bench) | Claude Haiku | [`text_monitor.md`](../../../whitebox_monitors/prompts/text_monitor.md) |
| J-lens judge | Claude Haiku | [`jlens_judge.md`](../appendix/prompts/jlens_judge.md) |
| Answer key | Claude Opus | [`answer_key.md`](answer_key.md) |
| Reason judge | Claude Haiku | [`reason_judge.md`](reason_judge.md) |
| Fact check | Claude Sonnet | [`fact_check.md`](fact_check.md) |
| Five-candidate reason judge | Claude Sonnet and Claude Haiku | [`five_reasons.md`](../appendix/prompts/five_reasons.md) |
| Candidate writer | Claude Opus | [`five_reasons_writer.md`](../appendix/prompts/five_reasons_writer.md) |
| Open-ended judge, strict | Claude Sonnet | [`open_answers.md`](../appendix/prompts/open_answers.md) |
| Open-ended graders | Claude Opus and Claude Sonnet | [`open_answers_graders.md`](../appendix/prompts/open_answers_graders.md) |
| Kind-of-stake judge | Claude Sonnet | [`six_kinds.md`](../appendix/prompts/six_kinds.md) |
| Planted-reasons judge | Claude Sonnet and Claude Haiku | [`planted_reasons.md`](../appendix/prompts/planted_reasons.md) |
