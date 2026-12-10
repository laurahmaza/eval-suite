# SYNTHETIC example data: not real labels

The JSONL files in this folder are **synthetic fixtures** built so that the linearly weighted kappa and the percent agreement can be checked by hand. They are not labels of rag-compliance outputs, not scores of golden cases, and not the result of any model API call.

Item ids use the prefix `synth-`. Case ids such as `g05` appear only to show the intended schema; the scores are made up. In these files `false_premise` is null on most items and an integer on four of them, only to exercise both cases in the tests.

Do not merge these files into `labels/` in the eval-suite repository.

Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my direction; all design decisions, risk judgments and validation conclusions are my own.
