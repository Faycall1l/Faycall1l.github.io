---
title: "Memory-R1: Enhancing Large Language Model Agents to Manage and Utilize Memories via Reinforcement Learning"
description: "Trains two agents to manage and use memories with reinforcement learning."
date: 2026-12-07
tags: ["memory", "agents", "retrieval", "tools"]
---

## Memory-R1: Enhancing Large Language Model Agents to Manage and Utilize Memories via Reinforcement Learning

Most agent-memory systems use fixed heuristics. They retrieve some entries, append them to the prompt, and hope the memory manager does not corrupt the store. [Memory-R1](https://arxiv.org/abs/2508.19828) makes both sides learned. A Memory Manager chooses `ADD`, `UPDATE`, `DELETE`, or `NOOP` for each new dialogue turn, and an Answer Agent distills retrieved memories down to what the question needs. Both are trained with outcome-driven reinforcement learning, using PPO or GRPO, rather than supervised labels for every memory operation.

![Memory-R1 Figure 1, a vanilla memory manager misreads two dogs adopted across sessions as DELETE+ADD, while Memory-R1 issues one UPDATE and answers two dogs](/blog/memory-r1/fig1-memory-manager.png)
*Figure 1 from Yan et al. (2026). A vanilla manager fragments memory with `DELETE+ADD`; Memory-R1 consolidates with `UPDATE`, and the Answer Agent distils 60 retrieved memories to the relevant one.*

The example is the failure mode in miniature. A user mentions adopting one dog in one session and another in a later session. A naive system treats the second fact as contradiction and overwrites the first. Memory-R1 instead updates the stored memory to say Andrew adopted two dogs, Buddy and Scout. Retrieval still matters; what changes is that memory construction and answering are trained policies, not separate hand-written rules. The Memory Manager sees extracted information and the current memory bank, outputs an operation and updated content, and is rewarded by the final answer quality. The Answer Agent is trained separately for stability, then retrieves relevant entries by similarity and applies a learned memory-distillation policy before answering.

![Memory-R1 Figure 4, performance gains increase when the Answer Agent is paired with a stronger Memory Manager](/blog/memory-r1/fig4-results.png)
*Figure 4 from Yan et al. (2026). RL fine-tuning of both agents improves answer quality, and stronger memory management compounds answer-agent gains.*

The paper reports strong LoCoMo results. On LLaMA-3.1-8B-Instruct, Memory-R1-GRPO reaches 45.02 overall F1, 37.51 BLEU-1 and 62.74 LLM-as-a-Judge, compared with Mem0 at 30.41, 22.22 and 45.68 in Table 1. It also reports zero-shot transfer to MSC and LongMemEval after training only on LoCoMo. The careful reading is not that every memory system should be reinforcement-learned. 

Where it falls short is now clearer. Learned memory operations can still store noise, consolidate a false fact, overwrite something needed, or retrieve the wrong memory; better operation selection does not by itself prove factual correctness. Retrieval remains similarity-based, not evidence-verifying. The claim is not full self-correction; extraction still has to work, and outcome rewards can reward answers without guaranteeing faithful memory contents. Training uses separate Memory Manager and Answer Agent stages rather than an end-to-end agent. The paper itself says evaluation is dialogue-centric, not multimodal, and leaves end-to-end multi-agent coordination and richer environments open. Results are strongest on LoCoMo with transfer to other dialogue benchmarks, not proof on tool-rich, web, embodied, or coding agents.

Source, [Memory-R1, arXiv 2508.19828](https://arxiv.org/abs/2508.19828). Figures 1 and 4 reproduced from the paper.

:)
