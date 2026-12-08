---
title: "Memory in the Age of AI Agents, Part VI: Token-Level Memory"
description: "Explicit discrete memory, from flat logs to hierarchical agent memory."
date: 2026-12-08
tags: ["memory", "survey", "agents", "series"]
---

Part V closed the retrieval pipeline. Part VI returns to form. The previous installments asked how memories are made, revised, and read. Here the question is what the remembered units are, how they are laid out, and which structure a given retrieval pipeline can exploit.

The source remains Hu et al. (2026), released under CC BY 4.0 via [arXiv:2512.13564](https://arxiv.org/abs/2512.13564). Section numbers follow the original. This installment follows Section 3.1. The taxonomy is not a list of products. It is a claim about topology, with different retrieval, update, and forgetting problems at each level.

Token-level memory stores information as persistent discrete units that can be inspected, written, retrieved, reorganised, and revised outside model parameters. The word token is broad. It includes text tokens, text chunks, dialogue turns, documents, profiles, summaries, tables, visual tokens, audio frames, and multimodal units. What matters is not that the unit is small. What matters is that it remains explicit.

Token-level memory is transparent. A human can inspect what is stored, delete a bad entry, patch a stale fact, or trace which records were retrieved. That makes it easier to debug than parametric or latent memory. It is also the most common agent-memory form in practice. But explicit storage does not guarantee correct retrieval, correct updating, or correct answering. A noisy store can be searched perfectly and still return the wrong evidence.

![Figure 3 from Hu et al.: flat memory stores independent units, planar memory adds single-layer graph or tree links, hierarchical memory adds cross-layer links](/blog/memory-part6/fig3-token-level-memory.png)
*Figure 3 from Hu et al. (2026), CC BY 4.0. Flat memory has no explicit inter-unit topology; planar memory adds graph or tree structure in one layer; hierarchical memory adds multi-level links across granularity.*

Three structural forms recur. Flat memory has no explicit inter-unit topology. Planar memory has a single-layer graph, tree, table, or other structured layout. Hierarchical memory has several levels with links between them. The progression is not just bigger stores. It changes what questions can be answered cheaply.

## 1. Flat memory, 1D

Flat memory accumulates discrete units without modelling semantic or relational dependencies among them. Units may be chunks, snippets, trajectories, experience pools, user profiles, vector representations, or multimodal records. Relationships can be recovered later by similarity search, lexical matching, reranking, or model reasoning, but the store itself does not encode them.

The strength is simplicity. A new observation can be appended. A bad observation can often be removed. Retrieval can start as lexical search, dense vector search, hybrid search, or recency filtering. Small deployments can work without schema design. Part V's query construction and post-processing steps matter precisely because flat stores put the burden on retrieval rather than on memory organisation.

Flat memory also exposes its limits. Similar units compete. Duplicates accumulate. Contradictory claims sit side by side. Old and new facts both match. Retrieval can find text without finding the relation needed for the answer. The store can answer who said what only if that information was written into the unit. If provenance, speaker, stance, scope, or time was dropped at write time, retrieval cannot reconstruct it.

Representative flat systems in the survey include MemGPT, SCM, MemoryBank, Mem0, Reflexion, ExpeL, ReasoningBank, and Memento. Their shared structure is not that they answer identical questions. It is that memory is a pool of records, not an explicit network. In MemGPT, virtual memory pages move between main and external contexts. In Mem0, summaries and original dialogue are stored. In Reflexion, trajectories and feedback are retained. In ReasoningBank, transferable reasoning-strategy items are extracted from experience.

Evaluation cannot stop at recall. Flat memory needs duplicate rate, stale rate, contradiction rate, retrieval precision, answer faithfulness, and write/read cost. A larger pool can improve recall while making selection harder. The honest question is whether the right unit reaches the answer without too much noise, and whether an update can replace what was already there.

![Original diagram: flat memory holds independent units, planar memory links units in one layer, hierarchical memory links units across layers](/blog/memory-part6/token-level-memory.svg)
*Original diagram adapted from the Figure 3 taxonomy in Hu et al. (2026), CC BY 4.0.*

## 2. Planar memory, 2D

Planar memory adds explicit structure inside one layer. Units are linked by a graph, tree, table, or similar layout. There are relationships, but no vertical abstraction across layers. The memory is no longer a bag. It is a map.

The main gain is relational retrieval. A query can move from one entity to another, from a claim to its source, from a preference to a contradiction, from a procedure to its preconditions. Multi-hop questions need structure that pure chunk similarity often misses. Conflict checking becomes possible when two claims share subject, predicate, scope, and time. Entity resolution becomes a real problem because two names may denote one entity, or one name may hide two.

The cost is maintenance. Every write can require extraction, entity resolution, relation typing, deduplication, conflict checking, and propagation to neighbouring nodes. A wrong edge is not just a wrong record. It steers retrieval. A wrong merge corrupts a neighbourhood. A stale relation can outlive the fact that produced it. Schema drift appears when relation types proliferate without discipline.

Representative planar systems include ChemAgent, AgentKB, Conv Agent, UFO2, and graph-memory variants. ChemAgent stores structured sub-tasks and principles. AgentKB stores five-tuple experience nodes. Conv Agent combines chains-of-tables and vector entries. UFO2 keeps system documentation and interaction records. The important shared point is that relations are first-class, not recovered freshly at query time.

Planar evaluation needs relation accuracy, entity-resolution accuracy, multi-hop answer accuracy, update propagation, and graph noise. It should test not only whether retrieval finds a relevant passage, but whether it finds the passage connected to the correct entity, claim, role, time, and source. It should also test what happens when a node or edge is removed.

## 3. Hierarchical memory, 3D

Hierarchical memory adds multi-level structure with inter-layer links. It is not merely a tree inside one plane. Lower layers preserve raw or fine-grained units. Higher layers hold summaries, abstractions, profiles, procedures, workflows, or domain schemas. Links move information upward through compression and downward through expansion.

The typical pattern is raw documents plus synthesized questions and answers. Another is episodes plus facts plus profiles. Another is task traces plus reusable skills plus workflows. Another is domain knowledge plus session memory plus task state. Hierarchy lets retrieval start coarse and descend to evidence. It also lets update operations revise an abstraction when a lower-level detail changes.

The practical gain is scale. A long-running agent cannot read every chunk. Hierarchy offers routing. It can select a domain, then a session, then an episode, then a source. It can answer from a summary while retaining raw evidence for checking. It can keep procedural memory separate from factual memory. It can mix granularity when a question needs both overview and detail.

The costs are consistency and drift. Summaries can contradict raw sources. Facts can lose conditions. Profiles can absorb one-off details. Orphan raw documents can remain unreachable. Links between layers can point to revised content. A change at one level may require re-compressing or re-indexing another. Hierarchical memory needs governance over which layer is canonical and which layer is only a view.

Representative hierarchical systems include H-MEM, MemOS, LightMem, and MemGPT-style layered context. H-MEM routes coarse to fine across memory layers. MemOS schedules different memory types and lifecycle operations. LightMem filters, organises, and consolidates memory in stages. MemGPT separates main context from external context and pages information between them. Again, the exact modules differ. The invariant is cross-layer organisation.

Evaluation needs routing accuracy, granularity match, cross-layer consistency, raw-to-summary drift, expansion recall, contradiction checking, and cost scaling. The hard cases are questions that need a high-level answer checked against low-level evidence, and updates that require a summary to change because a source changed. A hierarchy that retrieves faster but drifts further has not helped.

## What each structure buys

Flat memory buys appendability and simplicity. It does not buy relational coherence. Planar memory buys relational retrieval and conflict checks inside one layer. It does not buy abstraction across granularity. Hierarchical memory buys routing, compression, mixed granularity, and cross-layer reasoning. It costs harder maintenance.

The choice depends on the task. Short conversation memory can live in flat recent messages. Personalisation may need flat facts plus hierarchical profiles. Research agents need raw source, extracted claims, synthesised notes, and cited answers. Coding agents need episodic traces, repo facts, procedural skills, and task state. Legal or medical agents need stricter scope, version, provenance, and conflict handling, which flat pools cannot enforce by themselves. The survey's claim is not that hierarchical memory always wins. It is that topological complexity changes what can be retrieved, checked, and revised.

A useful test is not only whether a question can be answered. It is whether a wrong memory can be found, explained, corrected, removed, or re-routed. Flat memory can patch one record. Planar memory must patch links. Hierarchical memory must keep summaries, source, and abstractions coherent.

Token-level memory does not just store more. It chooses what can later be reached, checked, revised, and forgotten.

## References

1. Hu et al. (2026). *Memory in the Age of AI Agents: A Survey. Forms, Functions and Dynamics.* [arXiv:2512.13564](https://arxiv.org/abs/2512.13564), CC BY 4.0. Figure 3 reproduced in place.
2. Packer et al. (2023). *MemGPT: Towards LLMs as Operating Systems.* [arXiv:2310.08560](https://arxiv.org/abs/2310.08560).
3. Zhong et al. (2024). *MemoryBank: Enhancing Large Language Models with Long-Term Memory.* [arXiv:2305.10250](https://arxiv.org/abs/2305.10250).
4. Chhikara et al. (2025). *Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory.* [arXiv:2504.19413](https://arxiv.org/abs/2504.19413).
5. Shinn et al. (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning.* [arXiv:2303.11366](https://arxiv.org/abs/2303.11366).
6. Ouyang et al. (2025). *ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory.* [arXiv:2509.25140](https://arxiv.org/abs/2509.25140).
7. Zhao et al. (2024). *ExpeL: LLM Agents Are Experiential Learners.* [arXiv:2308.10144](https://arxiv.org/abs/2308.10144).
8. Zhou et al. (2025). *Memento: Fine-tuning LLM Agents without Fine-tuning LLMs.* [arXiv:2508.16153](https://arxiv.org/abs/2508.16153).
9. Fang et al. (2025). *LightMem: Lightweight and Efficient Memory-Augmented Generation.* [arXiv:2510.18866](https://arxiv.org/abs/2510.18866).
10. Li et al. (2025). *MemOS: An Operating System for Memory-Augmented Generation in Large Language Models.* [arXiv:2505.22101](https://arxiv.org/abs/2505.22101).
11. Sun and Zeng (2025). *Hierarchical Memory for High-Efficiency Long-Term Reasoning in LLM Agents.* [arXiv:2507.22925](https://arxiv.org/abs/2507.22925).
12. Hu et al. (2026). *Memory in the Age of AI Agents: A Survey. Forms, Functions and Dynamics.* Additional token-level entries in Table 1.
