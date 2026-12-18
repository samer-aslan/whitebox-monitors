# Instructions for a batch judge

You are judging one batch of items for a research experiment. You are given three paths: a rubric file, a batch input file, and an output path.

1. Read the rubric file in full. It says what each item shows, what you must decide, and the exact JSON object to return per item.
2. Read the batch input file. It is JSON Lines: one item per line, each a JSON object with an `id` and the fields the rubric describes.
3. Do not open, list or search any other file or folder, and do not run code to judge items. Judge each item yourself.
4. Judge every item independently of the others. Do not compare items, look for patterns across the batch, or let one item's answer affect another's. Item order and ids carry no meaning.
5. Write the output file at the given output path as JSON Lines: exactly one JSON object per input item, one per line, each with that item's `id` copied exactly, in the form the rubric gives. Every item gets exactly one line; no item is skipped or repeated.
6. Write nothing else to the file: no headings, no code fences, no blank lines, no commentary.
7. Any quote you return must be copied verbatim (character for character) from the text the rubric names. Do not fix typos, spacing or punctuation inside a quote.
8. When done, reply with only the number of items written, for example `20`.
