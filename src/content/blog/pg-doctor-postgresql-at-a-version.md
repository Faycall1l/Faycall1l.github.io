---
title: "PG-Doctor: answering PostgreSQL questions at a specific version"
description: "A knowledge graph built from the PostgreSQL source tree, facts that hold over observed runs of releases, and an agent that answers by writing SPARQL — citing the source lines, or abstaining with a reason. Results, and an honest account of where the gap over retrieval comes from."
date: 2026-12-20
draft: false
tags: ["postgresql", "knowledge-graph", "sparql", "evaluation", "abstention"]
---

## PG-Doctor

`wal_keep_segments` can be set up to PostgreSQL 12 and no longer from 13. The default of `checkpoint_completion_target` is 0.5 up to 13 and 0.9 from 14. Whether a 12.x configuration starts on 18 depends on both versions, and on the values written in files, not only on the names. Most support questions about PostgreSQL look like these. They are questions about a specific version, and they need an answer that can be checked.

Language models answer such questions from memory that mixes releases. Retrieval helps less than I expected when I tried it, because the passages for different releases are nearly identical. The model has to find which release's line it is reading, inside eight chunks that differ by a line or two.

PG-Doctor takes a different route. It parses the PostgreSQL source tree at pinned release tags into a knowledge graph, models every fact as holding over observed runs of releases, and answers by translating the question into SPARQL over that graph. The answer cites the source lines behind it. If the graph cannot support an answer, the agent abstains and says why. The same graph, with no language model involved, checks a server's settings before an upgrade.


## A graph whose facts are diffs, not prose

I read four kinds of files at each release. The GUC tables give every parameter's context, type, group, boot value, enum options and flags. `errcodes.txt` gives every SQLSTATE code and its condition name. The release notes are parsed too, but only as evidence: no fact is extracted from prose. Facts come only from diffing per-release snapshots, so a claim like "removed in 13" is never trusted just because a note says so. Each record keeps its file, tag and line span, which becomes a permalink on the fact.

57 releases are ingested (9.6.0 to 19.0, every major's `.0` and latest minor, plus minors the notes point to, below). The graph holds 457 parameters and 264 SQLSTATE codes in 120,137 triples. Each run of observations with the same value becomes a `pgd:Statement` node: subject, aspect, value, first and last observed release, the nearest releases with a different value, and PROV links to the source spans. Version ordinals are copied onto the statements, so a version filter is a comparison without joins. The build fails on any SHACL violation.

Validity is the part I spent the most time on. A half-open range `[start, end)` looks natural and is wrong. SQLSTATE `22P07` is absent at 14.0, 15.0 and 16.0, and present at 14.25, 15.20 and 16.16, because it was back-patched into several branches in minor releases. One range cannot say that. So a fact's history is a list of runs, and a lookup at version *v* returns `Known` (v inside a run), `Uncertain` (v between two runs with different values), or `NotCovered` (v outside the observed releases). Between runs the graph says "changed somewhere in here" and does not pick a boundary.


Release notes earn their keep in one more place. With only `.0` and latest minors pinned, 26 within-branch changes could not be dated. Pinning the minor releases whose notes name the changed parameter, plus the release before each (36 more releases), dates 21 of the 26 from source, and clears the three parameters that were uncertain on a real 16.15 server.

## Defaults written as C symbols

The GUC table often writes a default as a name: `DEFAULT_CPU_TUPLE_COST`, `WAL_LEVEL_REPLICA`. A server reports the value, `0.01` or `replica`. So the graph stores two aspects: `pgd:bootValue`, as written, and `pgd:defaultValue`, with the tree's definitions substituted. Macros are followed up to four deep, per preprocessor branch. Enum constants become their first visible label, which is what `pg_settings` shows. The evidence for a resolved value is the defining line itself. Symbols that live in `configure` output or system headers (`BLCKSZ`, `DEF_PGPORT`, `LOG_LOCAL0`) cannot be resolved from the tree. The build prints them instead of failing quietly.


## How a question becomes SPARQL

The agent never answers from memory. It binds the names in the question to graph subjects with a lexicon (identifiers, SQLSTATE codes, condition names, former parameter names), drafts one read-only SPARQL query, and runs it through a guard that parses the query algebra, rejects non-SELECT forms and adds `LIMIT 50`. Static checks on the parsed query trigger repairs, at most three: a query that never filters on the version, rows with no source column, a `FILTER` on an unbound variable, a version string compared with a number. The answer step then reads the rows together with the ontology's description of each aspect, because a row saying `pgd:exists false` is an answer, not missing data. That detail cost real failures before I added it: answers cited the right row and then misread it.

Two checks run without the model at all. A version outside the ingested releases abstains. A bound subject whose presence is uncertain at the asked version abstains. And an answer must cite rows that carry permalinks, or the agent abstains as `ungrounded_answer` rather than answering without citations. There are seven abstention reasons in a closed set, from `unknown_subject` (a parameter-shaped name that binds to nothing, which used to send the model off answering about the wrong parameter) to `no_result` after the repair budget runs out.


Two real runs, from the command line with `--show-query` so the executed SPARQL is printed under the answer:


The first answer is worth pausing on. The GUC entry for `scram_iterations` contains the symbol `SCRAM_SHA_256_DEFAULT_ITERATIONS`. The value 4096 is in `scram-common.h`. The graph stored both, linked, before any question was asked.

## Diagnostics: the same graph, no model

Diagnostics read one server's `pg_settings`, plus `pg_file_settings` for values as written, through a read-only session or a CSV export. A write attempt in the test session fails, which is tested. Each setting is compared with the graph at the server's version and at an upgrade target. Findings carry permalinks and the linked release notes: parameters a target removes, old names it still accepts, written values it refuses, defaults and contexts that change, and patched builds (a reported default that no build of the source produces; the official Docker images patch exactly one parameter this way).


Against five stock servers (official images 12, 14, 16, 17, 18), the graph agrees with every server on whether each of its 316–400 parameters exists and on its context. On defaults there is one disagreement per server, the patched `unix_socket_directories` described above. The upgrade check from 12.22 to 18.7 reports exactly the 13 removed parameters and 8 changed defaults that the two real servers show, with nothing missed and nothing extra. Those checks are assertions in the test suite, not a demo.

I also ran upgrade trials with configurations a user actually changed. A fragment goes into a stock old server, whose settings feed the tool, and into a stock new server, whose startup rejections are the ground truth (found by commenting out rejected lines and restarting). The first 12 → 18 trial predicted 10 of 11 rejections with one false alarm. The miss was a written value (`password_encryption = on`, a hidden alias dropped in 14) that `pg_settings` shows already parsed, so diagnostics now read written values from `pg_file_settings`. The false alarm was `ssl_ecdh_curve`, which 18 still accepts through the old-name map, now recorded in the graph. After those fixes the same trial is 11 of 11, and a held-out 10 → 13 trial, written after the fixes, is 4 of 4 with no false alarms. Fifteen rejections total, hand-written scenarios, so I would not oversell it. Numeric ranges and units are not checked.

## How I measured it

Question sets are minted from graph statements with gold values and gold sources, split by subject into dev and test. Tuning happens on dev only. Each test set is run once at a recorded commit and then counts as spent. v1 covers existence, context, defaults and code lookups (112 answerable) and was run with three different 8–12B models. v2 rewrites the same kinds in free-form wording, including questions dressed up as `postgresql.conf` fragments, on subjects v1 never used (140 answerable). v3 and v4 ask about the new facts: resolved defaults, the release and reason for a change with a note to cite, minor-release additions, and old names (56 and 24 answerable).

Value accuracy is the cross-system metric: the value each answer states is extracted by the same model and compared deterministically with gold, with context answers compared on the required action (restart, reload, session start, anytime). Grounded accuracy additionally requires PG-Doctor's cited rows to hold the gold value and source; strict accuracy is both. Intervals are bootstrap 95%, comparisons are exact McNemar with Holm correction, and abstentions on answerable items count as wrong.

Baselines use the same model and settings. Closed book answers from memory. Text RAG retrieves the top 8 chunks by BM25 (identifier-aware tokenization, standard untuned constants) from 46,145 chunks: one per GUC entry, errcodes line or release-note entry. Version-filtered RAG restricts retrieval to the nearest release at or below the asked version. All baselines answer in one model call. PG-Doctor takes several (bind, draft, repairs, answer; median 6.0 s per question on v2 against 0.9 s for RAG), so the comparison is system against baseline, not call-matched. I come back to that below.

## Results


| Set (test, one run) | n | PG-Doctor | Best baseline | p (Holm) |
|---|---|---|---|---|
| v1, qwen3.5-9b | 112 | 0.857 | 0.643 (text RAG) | 0.00036 |
| v1, ministral-3-8b | 112 | 0.884 | 0.634 (versioned RAG) | ≤ 3e-05 |
| v1, gemma-4-12b | 112 | 0.929 | 0.580 (versioned RAG) | ≤ 1.2e-09 |
| v2, qwen3.5-9b-long | 140 | 0.921 | 0.550 (both RAGs) | ≤ 2.7e-10 |
| v3, qwen3.5-9b-long | 56 | 0.875 | 0.625 (versioned RAG) | 0.0043 |
| v4, qwen3.5-9b-long | 24 | 0.917 | 0.250 (closed book) | 0.00014 |

On v2, PG-Doctor answered 129 questions, abstained on 11, and answered none wrongly. Text RAG answered 36 of the 140 with "not in excerpts" and got 27 wrong. Closed book got 92 wrong and abstained once. By kind, PG-Doctor leads everywhere on v2 except code-by-condition, where finding one errcodes line is exactly what retrieval is good at (0.67 against 1.00) and SPARQL-by-condition is still its weakest path.

## Where does the gap come from?

A gap this size deserves suspicion, so I decomposed the baseline failures from the recorded runs. Four effects are mine to claim, and the rest I should discount.

Version scoping is deterministic in PG-Doctor: the ordinal filter runs before the model reads anything. Unfiltered RAG must pick the asked release's line out of eight near-identical chunks. Filtering retrieval to one release fixes that and breaks other questions instead. On v1's default-change items the filtered baseline scores 0 of 6 where unfiltered scores 6 of 6, because the evidence for a change is precisely the other releases.

Binding names before generation, and converting doubtful answers into typed abstentions, is the second effect. On v2 every PG-Doctor miss is an abstention. The RAG systems mostly lose by declining answerable questions their retrieval failed on.

The discounts: the answer step receives the ontology's description of each aspect, and the RAG prompt receives no mapping from `PGC_*` contexts to actions like "restart". Part of the context gap (0.96 against 0.36 on v2) is that prompt asymmetry, not the graph. PG-Doctor also spends several model calls per question against the baselines' one. And the benchmark's kinds are the graph's aspects, minted from graph statements. v2 rewrites the wording and the subjects, not the distribution of question types. No human wrote these questions.

The resolved-default sets need a discount of their own, and it is the largest one. For 14 of 40 v3 items and 12 of 26 v4 items, every gold source is a header file that defines a macro. Those files were in the graph and not in the RAG corpus, and the RAG prompt forbade outside knowledge. Eleven of text RAG's fifteen wrong answers on v4 are the bare symbol copied from the excerpt. Closed book beats text RAG on v4 (0.250 to 0.083) because memory resolves common macros that the excerpt forbids it to use.

So I built the baseline a fairer chance, after the fact and labelled as such. A two-hop RAG over a corpus extended with symbol-definition chunks (59,770 chunks) follows symbols named in the first retrieval to their definitions. On v4 it reaches 0.292. Nine of its eleven wrong answers are still a bare enum symbol: given `"replica"` next to `WAL_LEVEL_REPLICA` in twelve excerpts, the model copies the symbol. Retrieval was only half the problem on those items. The other half is reading twelve near-duplicate excerpts and picking a value, which is exactly the step the graph removes by storing one resolved row per fact.

Stated precisely, the supported claim is this: PG-Doctor beats single-shot BM25 retrieval over the GUC, errcodes and notes sources, and closed-book answering, with the same model, on graph-minted questions, with the caveats above. I have not run dense or hybrid retrieval, documentation-based RAG, a call-matched retrieval agent, a per-parameter release table, or one-shot text-to-SPARQL without the repair loop. Those are the comparisons that would price each mechanism, and they are the next experiments, not a footnote to hide. The server checks carry no such caveats, because they involve no model and no benchmark: the graph agrees with five real servers on existence and context completely, and predicts one real upgrade exactly.

Old names still fail, by the way. There are only three mapped old names in `guc.c`, all three are in the test sets, and the agent gets the parameter right but cannot ground the answer. A worked example in the query prompt is the likely fix, and there is nothing held out left to measure it on. That is the honest state of a small, spent benchmark.

## Why I built it this way

The pattern I care about is not specific to PostgreSQL. Translate a human question into a formal query over a versioned graph, check the query before it runs, answer only from returned rows with their evidence attached, and abstain by name when the evidence is not there. APIs evolve, enterprise data models evolve, and documented behaviour drifts from deployed behaviour. In each case the expensive mistakes are the confident ones: an answer at the wrong version, a value from the wrong release, a citation to a line that does not say the thing claimed. Putting validity in the data, and forcing the model to operate inside returned evidence, removes those failure modes structurally rather than by prompting harder.

## Code and numbers

The system, graph build, benchmark and diagnostics are in [the pg-doctor repository](https://github.com/Faycall1l/pg-doctor). `docs/REPORT.md` there is the short version of this post. `docs/research/EXPERIMENTS.md` records every run with its commit, including the decomposition summarised above and the two-hop baseline. The graph rebuilds deterministically from the pinned manifest in `data/releases.json`: same manifest, same triples, same citations.

```sh
uv sync --extra dev
uv run python -m pgdoctor.build --corpus data/build/corpus.jsonl
set -a && source .env && set +a   # any OpenAI-compatible endpoint
uv run python -m pgdoctor.agent "Does max_connections need a restart?" --version 15.4
uv run python -m pgdoctor.diagnostics upgrade --csv settings.csv --target 18.0
```
