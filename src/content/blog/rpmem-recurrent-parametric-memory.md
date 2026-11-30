---
title: "RPMem: Learning Long-Term Recurrent Parametric Memory Across Sessions for LLM Agents"
description: "Compiles agent sessions into recurrent parametric memory as LoRA updates."
date: 2026-11-30
tags: ["memory", "agents", "context", "tools"]
---

## RPMem: Learning Long-Term Recurrent Parametric Memory Across Sessions for LLM Agents

Most agent memory keeps history as text and feeds the relevant parts back into the context window. [RPMem](https://arxiv.org/abs/2609.23466) takes a different route. It compiles each session into a fixed-size parametric memory, updates that memory recurrently across sessions, and decodes it into LoRA parameters for a frozen language model. The result is long-term memory without replaying the conversation history at inference time. It is an arXiv preprint from 20 September 2026, revised 22 September 2026.

![RPMem architecture: single-session compilation, cross-session consolidation, and inference-time LoRA decoding](/blog/rpmem/fig1-architecture.png)
*Figure 1 from Zhao et al. (2026). Single-session compilation trains a Perceiver resampler and LoRA decoder with frozen context encoder and backbone; cross-session consolidation trains only a recurrent gate; inference decodes accumulated memory into backbone-specific LoRA parameters.*

The design has two parts. First, a session encoder turns a conversation or task trajectory into a latent memory. Second, a recurrent consolidation gate decides how much of the new session to write and how much previous memory to retain. The resulting state is mapped to LoRA weights for the reader model. Base model parameters are not updated; the external memory is applied as an adapter. RPMem calls the reusable memory lifecycle independent of backbone replacement, with a backbone-specific decoder when the reader changes.

![Data efficiency of consolidation adaptation on PERMA Clean SD](/blog/rpmem/fig-c2-data-efficiency.png)
*Figure C.2 from Zhao et al. (2026). Curves report held-out users, with user-level bootstrap 95% confidence intervals; the horizontal reference marks Full Context at 76.47%.*

The results are strongest on cross-session memory. In Table 1, with Qwen3-8B on PERMA's four core settings, RPMem reaches 85.52%, compared with 72.54% for Full Context, 80.20% for Metis-9B, 60.35% for Parametric SFT and 55.54% for RAG with BGE-M3. On PersonaMem-v2, RPMem scores 40.22% on Self and 43.61% on Current. On PrefEval, it scores 69.81, 72.41 and 74.81 on 10, 70 and 300. Against no-context and full-context baselines, the advantage is clear, but the paper's own baseline set matters: it also compares against Mem0, LightMem, rolling summaries, Gold State and its own Metis variant.

The trade-off is not free. RPMem needs offline session-compiler training and a task-supervised consolidation gate; it is not a drop-in retrieval index. The memory is compact, but less inspectable than text memory. What it buys is a fixed-size state updated by forward computation, no history replay, and no growing prompt. General capability is mostly retained: on MMLU, GSM8K and IFEval, the reported RPMem numbers stay close to the base model. The honest reading is narrower than "replace memory with LoRA": it is a recurrent parametric layer for sessions, evaluated on its own benchmarks, with gains measured against named baselines.

Source: [RPMem: Learning Long-Term Recurrent Parametric Memory Across Sessions for LLM Agents, arXiv:2609.23466](https://arxiv.org/abs/2609.23466). Figures 1 and C.2 reproduced from the paper.

:)
