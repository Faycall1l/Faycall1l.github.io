---
title: "PG-Doctor: answering PostgreSQL questions at a specific version"
description: "A knowledge graph built from the PostgreSQL source tree, facts recorded over the releases where they were observed, and an agent that answers by writing SPARQL, citing source lines or abstaining with a reason. Results, and where the gap over retrieval comes from."
date: 2026-12-20
draft: false
tags: ["postgresql", "knowledge-graph", "sparql", "evaluation", "abstention"]
---

## PG-Doctor

`wal_keep_segments` can be set up to PostgreSQL 12 and is gone from 13. The default of `checkpoint_completion_target` is 0.5 up to 13 and 0.9 from 14. Whether a 12.x configuration starts on 18 depends on both versions, on the parameter names, and on the values written in the files. Most support questions about PostgreSQL are like these: they concern a specific version, and the answer has to be checkable.

Language models answer them from memory that mixes releases. Retrieval helped less than I expected when I tried it, because the passages for different releases are nearly identical. The model gets eight chunks that differ by a line or two and has to work out which one belongs to the release in the question.

PG-Doctor parses the PostgreSQL source tree at pinned release tags into a knowledge graph and records each fact over the releases where it was observed. It answers a question by translating it into SPARQL over that graph and cites the source lines behind the answer. If the graph cannot support an answer, the agent abstains and gives a reason. The same graph also checks a server's settings before an upgrade, without a language model.

<!-- fig:pipeline -->
<figure class="anim">
<div class="anim-stage">
<svg class="anim-svg" viewBox="0 0 840 210" role="img" aria-label="Source tree to parsers to graph, which the agent and the diagnostics both query">
<rect x="6" y="66" width="170" height="78" style="fill:none;stroke:var(--muted)"/>
<text class="lbl" x="18" y="90">Source tree</text>
<text class="lbl lbl-faint" x="18" y="111" style="fill:var(--muted)">57 release tags</text>
<text class="lbl lbl-faint" x="18" y="129" style="fill:var(--muted)">pinned by commit</text>
<path d="M176 105H208" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<path d="M200 101L208 105L200 109" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<rect x="208" y="66" width="170" height="78" style="fill:none;stroke:var(--muted)"/>
<text class="lbl" x="220" y="90">Parsers</text>
<text class="lbl lbl-faint" x="220" y="111" style="fill:var(--muted)">one snapshot</text>
<text class="lbl lbl-faint" x="220" y="129" style="fill:var(--muted)">per release</text>
<path d="M378 105H410" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<path d="M402 101L410 105L402 109" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<rect x="410" y="66" width="170" height="78" style="fill:none;stroke:var(--muted)"/>
<text class="lbl" x="422" y="90">Graph</text>
<text class="lbl lbl-faint" x="422" y="111" style="fill:var(--muted)">120,137 triples</text>
<text class="lbl lbl-faint" x="422" y="129" style="fill:var(--muted)">SHACL-checked</text>
<path d="M580 105H598V45H616" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<path d="M608 41L616 45L608 49" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<path d="M598 105V165H616" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<path d="M608 161L616 165L608 169" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
<rect x="616" y="6" width="218" height="78" style="fill:none;stroke:var(--muted)"/>
<text class="lbl" x="628" y="30">Agent</text>
<text class="lbl lbl-faint" x="628" y="51" style="fill:var(--muted)">question + version</text>
<text class="lbl lbl-faint" x="628" y="69" style="fill:var(--muted)">SPARQL, cited answer</text>
<rect x="616" y="126" width="218" height="78" style="fill:none;stroke:var(--muted)"/>
<text class="lbl" x="628" y="150">Diagnostics</text>
<text class="lbl lbl-faint" x="628" y="171" style="fill:var(--muted)">pg_settings + target</text>
<text class="lbl lbl-faint" x="628" y="189" style="fill:var(--muted)">upgrade findings</text>
</svg>
</div>
<figcaption>The agent uses a language model. Every other step is deterministic.</figcaption>
</figure>
<!-- /fig:pipeline -->

## Building the graph from diffs

I read four kinds of files at each release. The GUC tables give every parameter's context, type, group, boot value, enum options and flags. `errcodes.txt` gives every SQLSTATE code and its condition name. Headers and other C files define the symbols used as defaults. Release notes are parsed as supporting evidence only. Every fact comes from comparing the snapshots of successive releases, so a note saying "removed in 13" does not create a fact by itself. Each record keeps its file, tag and line span, which becomes a permalink on the fact.

The graph covers 57 releases from 9.6.0 to 19.0: every major's `.0` and latest minor, plus some minors chosen from the release notes (explained below). It holds 457 parameters and 264 SQLSTATE codes in 120,137 triples. Each run of observations with the same value becomes a `pgd:Statement` node with its subject, aspect, value, first and last observed release, the nearest releases with a different value, and PROV links to the source spans. Version ordinals are copied onto the statements, so filtering by version is a comparison without joins. The build fails on any SHACL violation.

Validity took the most time. I could not store it as one half-open range `[start, end)`. SQLSTATE `22P07` is absent at 14.0, 15.0 and 16.0 and present at 14.25, 15.20 and 16.16, because it was back-patched into several branches in minor releases. A fact's history is therefore a list of runs. A lookup at version *v* returns `Known` when *v* is inside a run, `Uncertain` when it falls between two runs with different values, and `NotCovered` when it is outside the observed releases.

<!-- fig:runs -->
<figure class="anim">
<div class="anim-stage">
<svg class="anim-svg" viewBox="0 0 840 292" role="img" aria-label="Values of three facts at each of the 57 ingested releases">
<text class="lbl" x="6" y="18">wal_keep_segments</text>
<text class="lbl lbl-faint" x="6" y="42" style="fill:var(--muted);text-anchor:start">exists, 9.6.0 to 12.22</text>
<text class="lbl lbl-faint" x="298" y="42" style="fill:var(--muted);text-anchor:start">absent from 13.0</text>
<rect x="6" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="20" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="34" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="48" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="65" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="79" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="93" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="107" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="121" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="135" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="152" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="166" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="180" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="194" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="208" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="222" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="239" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="253" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="267" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="281" y="50" width="12" height="24" style="fill:var(--accent)"/>
<rect x="298" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="312" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="326" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="340" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="357" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="371" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="385" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="399" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="413" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="427" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="444" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="458" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="472" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="486" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="500" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="514" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="531" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="545" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="559" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="573" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="587" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="601" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="615" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="629" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="646" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="660" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="674" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="688" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="702" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="716" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="733" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="747" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="761" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="775" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="789" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="803" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="820" y="50" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<text class="lbl" x="6" y="110">checkpoint_completion_target</text>
<text class="lbl lbl-faint" x="6" y="134" style="fill:var(--muted);text-anchor:start">default 0.5, 9.6.0 to 13.23</text>
<text class="lbl lbl-faint" x="357" y="134" style="fill:var(--muted);text-anchor:start">default 0.9 from 14.0</text>
<rect x="6" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="20" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="34" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="48" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="65" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="79" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="93" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="107" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="121" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="135" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="152" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="166" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="180" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="194" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="208" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="222" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="239" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="253" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="267" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="281" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="298" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="312" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="326" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="340" y="142" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="357" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="371" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="385" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="399" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="413" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="427" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="444" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="458" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="472" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="486" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="500" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="514" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="531" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="545" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="559" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="573" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="587" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="601" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="615" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="629" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="646" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="660" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="674" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="688" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="702" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="716" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="733" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="747" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="761" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="775" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="789" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="803" y="142" width="12" height="24" style="fill:var(--accent)"/>
<rect x="820" y="142" width="12" height="24" style="fill:var(--accent)"/>
<text class="lbl" x="6" y="202">SQLSTATE 22P07</text>
<text class="lbl lbl-faint" x="6" y="226" style="fill:var(--muted);text-anchor:start">absent</text>
<text class="lbl lbl-faint" x="433" y="226" style="fill:var(--muted);text-anchor:middle">14.25</text>
<text class="lbl lbl-faint" x="520" y="226" style="fill:var(--muted);text-anchor:middle">15.20</text>
<text class="lbl lbl-faint" x="635" y="226" style="fill:var(--muted);text-anchor:middle">16.16</text>
<text class="lbl lbl-faint" x="722" y="226" style="fill:var(--muted);text-anchor:middle">17.12</text>
<text class="lbl lbl-faint" x="832" y="226" style="fill:var(--muted);text-anchor:end">18.7, 19.0</text>
<rect x="6" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="20" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="34" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="48" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="65" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="79" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="93" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="107" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="121" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="135" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="152" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="166" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="180" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="194" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="208" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="222" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="239" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="253" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="267" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="281" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="298" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="312" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="326" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="340" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="357" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="371" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="385" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="399" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="413" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="427" y="234" width="12" height="24" style="fill:var(--accent)"/>
<rect x="444" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="458" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="472" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="486" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="500" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="514" y="234" width="12" height="24" style="fill:var(--accent)"/>
<rect x="531" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="545" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="559" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="573" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="587" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="601" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="615" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="629" y="234" width="12" height="24" style="fill:var(--accent)"/>
<rect x="646" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="660" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="674" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="688" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="702" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="716" y="234" width="12" height="24" style="fill:var(--accent)"/>
<rect x="733" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="747" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="761" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="775" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="789" y="234" width="12" height="24" style="fill:var(--ink);fill-opacity:.13"/>
<rect x="803" y="234" width="12" height="24" style="fill:var(--accent)"/>
<rect x="820" y="234" width="12" height="24" style="fill:var(--accent)"/>
<text class="lbl lbl-faint" x="6" y="282" style="fill:var(--muted)">9.6</text>
<text class="lbl lbl-faint" x="65" y="282" style="fill:var(--muted)">10</text>
<text class="lbl lbl-faint" x="152" y="282" style="fill:var(--muted)">11</text>
<text class="lbl lbl-faint" x="239" y="282" style="fill:var(--muted)">12</text>
<text class="lbl lbl-faint" x="298" y="282" style="fill:var(--muted)">13</text>
<text class="lbl lbl-faint" x="357" y="282" style="fill:var(--muted)">14</text>
<text class="lbl lbl-faint" x="444" y="282" style="fill:var(--muted)">15</text>
<text class="lbl lbl-faint" x="531" y="282" style="fill:var(--muted)">16</text>
<text class="lbl lbl-faint" x="646" y="282" style="fill:var(--muted)">17</text>
<text class="lbl lbl-faint" x="733" y="282" style="fill:var(--muted)">18</text>
<text class="lbl lbl-faint" x="820" y="282" style="fill:var(--muted)">19</text>
</svg>
</div>
<figcaption>One cell per ingested release, grouped by major version. SQLSTATE 22P07 was back-patched, so it appears late in each branch from 14 to 18.</figcaption>
</figure>
<!-- /fig:runs -->

Release notes also helped me date changes within a branch. With only the `.0` and latest minors pinned, 26 of these changes could not be dated. I pinned the minor releases whose notes name the changed parameter, plus the release before each (36 more releases). That dates 21 of the 26 from source, and clears the three parameters that were uncertain on a real 16.15 server.

## Defaults written as C symbols

The GUC table often writes a default as a name, such as `DEFAULT_CPU_TUPLE_COST` or `WAL_LEVEL_REPLICA`, while a server reports the value, `0.01` or `replica`. The graph stores both. `pgd:bootValue` keeps the text as written, and `pgd:defaultValue` holds the value after substituting the tree's definitions. For `scram_iterations`, the two lines involved are:

```c
/* GUC table: default, min, max */
SCRAM_SHA_256_DEFAULT_ITERATIONS, 1, INT_MAX,

/* src/include/common/scram-common.h */
#define SCRAM_SHA_256_DEFAULT_ITERATIONS 4096
```

Macros are followed up to four levels deep, per preprocessor branch. Enum constants become their first visible label, which is what `pg_settings` shows. The evidence for a resolved value is the line that defines it. Symbols defined by `configure` or in system headers (`BLCKSZ`, `DEF_PGPORT`, `LOG_LOCAL0`) cannot be resolved from the tree, and the build prints a list of them.

## How a question becomes SPARQL

The agent first binds the names in the question to graph subjects with a lexicon of identifiers, SQLSTATE codes, condition names and former parameter names. It then drafts one read-only SPARQL query and runs it through a guard that parses the query algebra, rejects non-SELECT forms and adds `LIMIT 50`. Static checks on the parsed query can trigger up to three repairs. They catch a query that never filters on the version, rows with no source column, a `FILTER` on an unbound variable, and a version string compared with a number.

The answer step reads the rows together with the ontology's description of each aspect. I added the descriptions after seeing answers that cited the right row and misread it, for example by treating `pgd:exists false` as missing data.

Two checks run without the model. The agent abstains when the version is outside the ingested releases, and when a bound subject's presence is uncertain at the asked version. An answer must also cite rows that carry permalinks, otherwise the agent abstains with `ungrounded_answer`. There are seven abstention reasons in a closed set. `unknown_subject` covers a parameter-shaped name that binds to nothing, which used to make the model answer about the wrong parameter. `no_result` is returned when the repair budget runs out.

Here are two runs from the command line, with `--show-query` printing the executed SPARQL for the first:

```text
$ python -m pgdoctor.agent "What is the default value of scram_iterations if I do not set it?" --version 17.0 --show-query
step 1: rows 2 rows
The default value of scram_iterations is 4096.
sources:
  https://github.com/postgres/postgres/blob/REL_19_0/src/include/common/scram-common.h#L50

SELECT ?value ?source WHERE {
  ?p dcterms:identifier "scram_iterations" .
  ?st pgd:about ?p ; pgd:aspect pgd:defaultValue ; pgd:value ?value ;
      pgd:firstOrdinal ?f ; pgd:lastOrdinal ?l ;
      prov:wasDerivedFrom/pgd:permalink ?source .
  FILTER (?f <= 1700000 && 1700000 <= ?l)
}
LIMIT 50

$ python -m pgdoctor.agent "Can I set wal_keep_segments on this server?" --version 13.0
step 1: rows 2 rows
No, you cannot set wal_keep_segments on this server. The parameter does not exist in PostgreSQL 13.0.
sources:
  https://github.com/postgres/postgres/blob/REL_13_0/src/backend/utils/misc/guc.c
```

The first answer cites the 19.0 tag because a run links to the source at its first and last observed release, and this run extends to 19.0.

## Diagnostics without a model

Diagnostics read one server's `pg_settings`, plus `pg_file_settings` for values as written, through a read-only session or a CSV export. The test suite checks that a write attempted in that session fails. Each setting is compared with the graph at the server's version and at an upgrade target. Findings carry permalinks and the linked release notes. They cover parameters the target removes, old names it still accepts, written values it refuses, and defaults and contexts that change. They also flag patched builds, where the server reports a default that no build of the source produces. The official Docker images patch exactly one parameter this way, `unix_socket_directories`.

This is part of the report for a stock 12.22 server, shortened to two of its 22 findings and one evidence line each:

```text
$ python -m pgdoctor.diagnostics upgrade --csv settings-12.csv --target 18.7
# Upgrade check: PostgreSQL 12.22 → 18.7

316 settings checked against the graph; 22 findings.

- checkpoint_completion_target (default_changed): left at its default,
  which is 0.5 on this server and 0.9 at 18.7 (from 14.0)
  evidence: https://github.com/postgres/postgres/blob/REL_14_0/src/backend/utils/misc/guc.c#L3781-L3789

- wal_keep_segments (removed): does not exist at 18.7 (absent from 13.0 on)
  evidence: https://github.com/postgres/postgres/blob/REL_13_0/src/backend/utils/misc/guc.c
```

I compared the graph with five stock servers (official images 12, 14, 16, 17, 18). It agrees with every server on whether each of its 316–400 parameters exists and on its context. On defaults there is one disagreement per server, the patched `unix_socket_directories`. The upgrade check from 12.22 to 18.7 reports exactly the 13 removed parameters (one of them a rename) and 8 changed defaults that the two real servers show, with nothing missed and nothing extra. These checks are assertions in the test suite.

I also ran upgrade trials with configurations a user had changed. A configuration fragment goes into a stock old server, whose settings feed the tool, and into a stock new server, whose startup rejections are the ground truth (found by commenting out rejected lines and restarting). The first 12 → 18 trial predicted 10 of 11 rejections with one false alarm. The miss was a written value, `password_encryption = on`, a hidden alias dropped in 14. `pg_settings` shows it already parsed, so diagnostics now read written values from `pg_file_settings`. The false alarm was `ssl_ecdh_curve`, which 18 still accepts through the old-name map, now recorded in the graph. After those fixes the same trial is 11 of 11, and a held-out 10 → 13 trial, written after the fixes, is 4 of 4 with no false alarms. Fifteen rejections in hand-written scenarios is a small sample, and numeric ranges and units are not checked.

## How I measured it

Question sets are generated from graph statements with gold values and gold sources, split by subject into dev and test. I tune on dev only. Each test set is run once at a recorded commit and then counts as spent. v1 covers existence, context, defaults and code lookups (112 answerable) and was run with three different 8–12B models. v2 asks the same kinds of question in free-form wording, including questions dressed up as `postgresql.conf` fragments, on subjects v1 never used (140 answerable). v3 and v4 (56 and 24 answerable) cover resolved defaults, the release and reason for a change with a note to cite, minor-release additions, and old names.

The metric used across systems is value accuracy. The same model extracts the value each answer states, and that value is compared deterministically with gold. Context answers are compared on the required action (restart, reload, session start, anytime). Grounded accuracy additionally requires PG-Doctor's cited rows to hold the gold value and source, and strict accuracy requires both. Intervals are bootstrap 95%, comparisons are exact McNemar with Holm correction, and abstentions on answerable items count as wrong.

Baselines use the same model and settings. Closed book answers from memory. Text RAG retrieves the top 8 chunks by BM25 (identifier-aware tokenization, standard untuned constants) from 46,145 chunks, one per GUC entry, errcodes line or release-note entry. Version-filtered RAG restricts retrieval to the nearest release at or below the asked version. These baselines answer in one model call. PG-Doctor takes several (bind, draft, repairs, answer), with a median of 6.0 s per question on v2 against 0.9 s for RAG, so the number of model calls is not matched.

## Results

| Set (test, one run) | n | PG-Doctor | Best baseline | p (Holm) |
|---|---|---|---|---|
| v1, qwen3.5-9b | 112 | 0.857 | 0.643 (text RAG) | 0.00036 |
| v1, ministral-3-8b | 112 | 0.884 | 0.634 (versioned RAG) | ≤ 3e-05 |
| v1, gemma-4-12b | 112 | 0.929 | 0.580 (versioned RAG) | ≤ 1.2e-09 |
| v2, qwen3.5-9b-long | 140 | 0.921 | 0.550 (both RAGs) | ≤ 2.7e-10 |
| v3, qwen3.5-9b-long | 56 | 0.875 | 0.625 (versioned RAG) | 0.0043 |
| v4, qwen3.5-9b-long | 24 | 0.917 | 0.250 (closed book) | 0.00014 |

On v2, PG-Doctor answered 129 questions, abstained on 11, and answered none wrongly. Text RAG answered 36 of the 140 with "not in excerpts" and got 27 wrong. Closed book got 92 wrong and abstained once. By kind of question, PG-Doctor leads everywhere on v2 except on finding a code from its condition name, where it scores 0.67 against 1.00. Retrieval is good at finding a single errcodes line, and this lookup is still the agent's weakest path.

<!-- fig:scores -->
<figure class="anim">
<div class="anim-stage">
<svg class="anim-svg" viewBox="0 0 840 253" role="img" aria-label="Value accuracy on the v2 test set for six systems">
<path d="M200 8V221" style="stroke:var(--hairline)"/>
<text class="lbl lbl-faint" x="200" y="241" style="fill:var(--muted);text-anchor:middle">0</text>
<path d="M340 8V221" style="stroke:var(--hairline)"/>
<text class="lbl lbl-faint" x="340" y="241" style="fill:var(--muted);text-anchor:middle">0.25</text>
<path d="M480 8V221" style="stroke:var(--hairline)"/>
<text class="lbl lbl-faint" x="480" y="241" style="fill:var(--muted);text-anchor:middle">0.5</text>
<path d="M620 8V221" style="stroke:var(--hairline)"/>
<text class="lbl lbl-faint" x="620" y="241" style="fill:var(--muted);text-anchor:middle">0.75</text>
<path d="M760 8V221" style="stroke:var(--hairline)"/>
<text class="lbl lbl-faint" x="760" y="241" style="fill:var(--muted);text-anchor:middle">1</text>
<text class="lbl lbl-r" x="188" y="31">PG-Doctor</text>
<path d="M687.76 26H739.84" style="stroke:var(--accent);stroke-width:2"/>
<circle cx="715.76" cy="26" r="5.5" style="fill:var(--accent)"/>
<text class="lbl" x="749.84" y="31">0.921</text>
<text class="lbl lbl-r" x="188" y="66">Text RAG</text>
<path d="M459.84 61H552.24" style="stroke:var(--muted);stroke-width:2"/>
<circle cx="508" cy="61" r="5.5" style="fill:var(--muted)"/>
<text class="lbl" x="562.24" y="66">0.550</text>
<text class="lbl lbl-r" x="188" y="101">Version-filtered RAG</text>
<path d="M463.76 96H552.24" style="stroke:var(--muted);stroke-width:2"/>
<circle cx="508" cy="96" r="5.5" style="fill:var(--muted)"/>
<text class="lbl" x="562.24" y="101">0.550</text>
<text class="lbl lbl-r" x="188" y="136">Two-hop RAG</text>
<path d="M412.24 131H504.08" style="stroke:var(--muted);stroke-width:2"/>
<circle cx="459.84" cy="131" r="5.5" style="fill:var(--muted)"/>
<text class="lbl" x="514.08" y="136">0.464</text>
<text class="lbl lbl-r" x="188" y="171">Closed book</text>
<path d="M343.92 166H435.76" style="stroke:var(--muted);stroke-width:2"/>
<circle cx="388.16" cy="166" r="5.5" style="fill:var(--muted)"/>
<text class="lbl" x="445.76" y="171">0.336</text>
<text class="lbl lbl-r" x="188" y="206">One-shot SPARQL</text>
<path d="M343.92 201H431.84" style="stroke:var(--muted);stroke-width:2"/>
<circle cx="388.16" cy="201" r="5.5" style="fill:var(--muted)"/>
<text class="lbl" x="441.84" y="206">0.336</text>
</svg>
</div>
<figcaption>Value accuracy on the 140 answerable v2 test questions, with bootstrap 95% intervals. Two-hop RAG and one-shot SPARQL were run after the other four.</figcaption>
</figure>
<!-- /fig:scores -->

I ran two more systems on v2 afterwards. One-shot SPARQL gives the model the same schema and examples but removes name binding, its pre-checks and the repair loop. It scores 0.336. Two-hop RAG, described in the next section, scores 0.464.

## Where does the gap come from?

Because the gap is large, I went through the baseline failures in the recorded runs.

PG-Doctor applies the version filter in the query, before the model reads any rows. Unfiltered RAG has to pick the asked release's line out of eight near-identical chunks. Filtering retrieval to one release fixes that and breaks other questions: on v1's default-change items the filtered baseline scores 0 of 6 where unfiltered scores 6 of 6, because the evidence for a change is in the other releases.

PG-Doctor also binds names before generating a query and abstains when it has doubts. On v2 every PG-Doctor miss is an abstention. The RAG systems lose mostly by declining answerable questions for which retrieval failed. On the v1 dev set (40 answerable), turning off binding and its pre-checks drops accuracy from 0.900 to 0.550. Setting the repair budget to zero only drops it to 0.875, which is within noise at that size.

Part of the gap comes from how the comparison is set up. The answer step receives the ontology's description of each aspect, while the RAG prompt has no mapping from `PGC_*` contexts to actions like "restart". Some of the context gap (0.96 against 0.36 on v2) is therefore due to the prompts. PG-Doctor also spends several model calls per question against the baselines' one. The benchmark's question types are the graph's own aspects, generated from graph statements. v2 changes the wording and the subjects but keeps the same types, and no human wrote these questions.

The resolved-default sets need a larger discount. For 14 of 40 v3 items and 12 of 26 v4 items, every gold source is a header file that defines a macro. Those files were in the graph but absent from the RAG corpus, and the RAG prompt forbade outside knowledge. Eleven of text RAG's fifteen wrong answers on v4 are the bare symbol copied from the excerpt. Closed book beats text RAG on v4 (0.250 to 0.083) because it can use its memory of common macros.

To give the baseline a fairer chance, I built the two-hop RAG after seeing these results. It searches a corpus extended with symbol-definition chunks (59,770 chunks) and follows symbols named in the first retrieval to their definitions. On v4 it reaches 0.292. Nine of its eleven wrong answers are still a bare enum symbol: given `"replica"` next to `WAL_LEVEL_REPLICA` in twelve excerpts, the model copies the symbol. On v2 the second hop lowers accuracy from 0.550 to 0.464. PG-Doctor avoids this step because the graph stores one resolved row per fact.

These results support a limited claim. PG-Doctor beats single-shot BM25 retrieval over the GUC, errcodes and notes sources, closed-book answering, and one-shot text-to-SPARQL, with the same model, on graph-generated questions, with the caveats above. I have not run dense or hybrid retrieval, documentation-based RAG, a retrieval agent with a matched number of calls, or a per-parameter release table. Those are the next experiments. The server checks involve no model and no benchmark, so these caveats do not apply to them. The graph agrees with five real servers on existence and context completely, and predicts one real upgrade exactly.

Old names still fail. There are only three mapped old names in `guc.c`, all three are in the test sets, and the agent gets the parameter right but cannot ground the answer. A worked example in the query prompt is the likely fix, but I have no held-out old names left to measure it on.

## Why I built it this way

The pattern applies beyond PostgreSQL. Translate a question into a formal query over a versioned graph, check the query before it runs, answer only from returned rows with their evidence attached, and abstain with a named reason when the evidence is missing. APIs and enterprise data models also change between versions, and deployed systems drift from their documentation. The expensive mistakes there are confident answers at the wrong version, values from the wrong release, and citations to lines that do not say what is claimed. Storing validity in the data and restricting the model to returned evidence removes those failures by design.

## Code and numbers

The system, graph build, benchmark and diagnostics are in [the pg-doctor repository](https://github.com/Faycall1l/pg-doctor). `docs/REPORT.md` there is the short version of this post. `docs/research/EXPERIMENTS.md` records every run with its commit, including the failure analysis summarised above, the ablations and the two-hop baseline. The graph rebuilds deterministically from the pinned manifest in `data/releases.json`, with the same triples and the same citations.

```sh
uv sync --extra dev
uv run python -m pgdoctor.build --corpus data/build/corpus.jsonl
set -a && source .env && set +a   # any OpenAI-compatible endpoint
uv run python -m pgdoctor.agent "Does max_connections need a restart?" --version 15.4
uv run python -m pgdoctor.diagnostics upgrade --csv settings.csv --target 18.0
```
