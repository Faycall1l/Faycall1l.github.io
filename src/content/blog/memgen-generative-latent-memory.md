---
title: "MemGen"
description: "Generative latent memory triggered and woven during agent reasoning."
date: 2026-12-10
tags: ["memory", "agents", "retrieval", "tools"]
---

## MemGen

Because I am unemployed, here is another walkthrough for a memory system based on **generative latent memory**. Most agent-memory systems keep experience outside the model, as text, graphs, summaries, or retrieved cases. [MemGen](https://arxiv.org/abs/2509.24704) tries a different route. A frozen reasoning LLM generates a response, while a learned **memory trigger** decides when to insert memory and a learned **memory weaver** constructs a compact latent token sequence from the current state. The memory is not retrieved first at task onset; it can appear at critical moments inside reasoning. Prior experience can augment the model, but it does not need an external memory database or a retrieval prompt. MemGen is `MemGen: Weaving Generative Latent Memory for Self-Evolving Agents`, accepted at ICLR 2026, with code at `https://github.com/KANABOON1/MemGen`.

![MemGen Figure 2: a trigger monitors reasoning, invokes or skips memory, and a weaver inserts latent memory tokens](/blog/memgen/fig2-overview.png)
*Figure 2 from Zhang, Fu, and Yan (2026). Trigger decides `INVOKE` or `SKIP`; weaver synthesises latent memory tokens for the reasoner.*

The trigger is trained with reinforcement learning to invoke memory only when it helps and avoid spurious or unnecessary insertions. A reward-adaptive penalty discourages extra activations while preserving critical ones. The weaver can use accumulated agent experience and optional external information, then reconstruct it as machine-native memory. The paper reports that, without explicit supervision, MemGen develops planning memory, procedural memory, and working memory. It evaluates nine datasets across web search, embodied action, maths reasoning, scientific reasoning, and coding, against twelve baselines.

![MemGen Figure 3: generalisation study trained on ALFWorld or TriviaQA and evaluated on other datasets](/blog/memgen/fig3-generalization.png)
*Figure 3 from Zhang, Fu, and Yan (2026). MemGen-SFT trained on ALFWorld or TriviaQA, evaluated on ALFWorld, TriviaQA, ScienceWorld, and FEVER.*

The reported numbers are paper results, not a fresh reproduction. On SmolLM3-3B, `MemGenGRPO` reaches 63.60 on ALFWorld versus 55.35 for GRPO, and 83.47 on GSM8K versus 80.03 for GRPO in Table 1. On Qwen3-8B, `MemGenGRPO` reaches 90.60 on ALFWorld versus 85.60 for GRPO, and 93.20 on GSM8K versus 92.30 for GRPO. The abstract reports MemGenGRPO exceeding GRPO by up to 13.44 points and outperforming ExpeL and AWM by up to 38.22 points. Figure 3 reports transfer results. But these are claims against named baselines under the paper's protocol, not proof against every memory system.

Where it falls short is the part worth testing. Latent memory is efficient, but it is not inspectable in the way text memory is. A wrong latent insertion may be harder to diagnose. The trigger can miss needed memory or insert noise; it adds inference overhead. The paper says extra memory invocations can disrupt reasoning, and the trigger must trade task gains against computation. Its reported transfer tests do not by themselves test correction mid-task, contradictory tool outputs, memory poisoning, session isolation, provenance, read-your-writes, or capability preservation. It uses a frozen reasoner, but not every base model will benefit. Released checkpoint coverage and matched-cost comparisons still need checking. The practical test should compare no memory, full context, RAG or textual memory, MemGenSFT, and MemGenGRPO on real agent traces, with task success, steps, stale-answer rate, hallucination, poisoning, no-op accuracy, token cost, latency, memory cost, and capability preservation.

Source, [MemGen, arXiv:2509.24704](https://arxiv.org/abs/2509.24704), CC BY 4.0. Figures 2 and 3 reproduced from the paper.
