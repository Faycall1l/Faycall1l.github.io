---
title: "How a language model works, and which parts of it can change"
description: "The fundamentals of language models: next-token prediction, attention, the loss and one gradient step worked by hand, pretraining, tuning, reinforcement learning, and evaluation."
date: 2026-12-25
tags: ["nlp", "language-models", "training", "tutorial", "series"]
---

Since everyone is talking about recursive self-improvement, in this blog post I wanted to tackle the fundamentals. To say that a model improves itself, you need to know what the model is made of, what training changes, and how anyone measures that the result is better. This post covers those three things.

It is the second post in the series on NLP fundamentals. The [first one](/blog/embeddings-from-one-hot-to-retrieval/) explains how text becomes vectors, and I use its vocabulary here. You need arithmetic and a little patience with logarithms.

## 1. What the model computes

A language model is a function. Its input is a sequence of **tokens**, which are words or pieces of words, each stored as an integer. Its output is one probability for every token in its vocabulary: the probability that this token comes next.

Take the input "The capital of Algeria is". A trained model gives a high probability to "Algiers", some to "the" or "located", and very little to most of the rest. To write a sentence, a program draws one token from these probabilities, adds it to the input, and calls the model again.

<figure class="anim">
<div class="anim-stage">
<svg class="anim-svg" viewBox="0 0 840 176" role="img" aria-label="Tokens become vectors, pass through the layers, become scores, and one token is drawn and appended">
<rect x="10" y="30" width="140" height="60" rx="4" fill="none" stroke="var(--muted)" stroke-opacity="0.6"/>
<text x="80" y="65" class="lbl lbl-c" >tokens</text>
<text x="80" y="112" class="lbl lbl-c lbl-faint" >integers</text>
<path d="M153 60L177 60M170.1 64.1L177 60L170.1 55.9" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<rect x="180" y="30" width="140" height="60" rx="4" fill="none" stroke="var(--muted)" stroke-opacity="0.6"/>
<text x="250" y="65" class="lbl lbl-c" >vectors</text>
<text x="250" y="112" class="lbl lbl-c lbl-faint" >one per token</text>
<path d="M323 60L347 60M340.1 64.1L347 60L340.1 55.9" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<rect x="350" y="30" width="140" height="60" rx="4" fill="none" stroke="var(--accent)" stroke-width="1.5"/>
<text x="420" y="65" class="lbl lbl-c" >layers</text>
<text x="420" y="112" class="lbl lbl-c lbl-faint" >attention + MLP</text>
<path d="M493 60L517 60M510.1 64.1L517 60L510.1 55.9" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<rect x="520" y="30" width="140" height="60" rx="4" fill="none" stroke="var(--muted)" stroke-opacity="0.6"/>
<text x="590" y="65" class="lbl lbl-c" >scores</text>
<text x="590" y="112" class="lbl lbl-c lbl-faint" >one per entry</text>
<path d="M663 60L687 60M680.1 64.1L687 60L680.1 55.9" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<rect x="690" y="30" width="140" height="60" rx="4" fill="none" stroke="var(--muted)" stroke-opacity="0.6"/>
<text x="760" y="65" class="lbl lbl-c" >next token</text>
<text x="760" y="112" class="lbl lbl-c lbl-faint" >drawn at random</text>
<path d="M760 124V160H80V122M76 129L80 121L84 129" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<text x="420" y="152" class="lbl lbl-c" >append the token and run again</text>
</svg>
</div>
<figcaption>One pass through the model produces one token. The outlined block holds most of the learned weights.</figcaption>
</figure>

The same procedure produces an essay, a proof or a Python file. The program that runs this loop decides how to draw the token. The usual control is **temperature**: the scores are divided by a number T before they become probabilities. With T below 1, likely tokens become more likely. With T above 1, the distribution flattens. Always taking the most likely token tends to give repetitive text in open-ended writing ([Holtzman et al., 2019](https://arxiv.org/abs/1904.09751)), so chat systems normally sample.

Nothing in this loop checks whether a sentence is true. The model was fitted to predict text, and a fluent wrong answer can have a high probability.

## 2. What is inside

Almost all current language models are variants of the **transformer** ([Vaswani et al., 2017](https://arxiv.org/abs/1706.03762)). The input goes through these steps:

1. **Embedding.** Each token selects a vector from a learned table. Information about position is added here or inside the attention step.
2. **Attention.** Each position compares itself with the positions before it and takes a weighted average of their contents. This is how "it" can receive information from the noun it refers to. The model cannot look at later positions, because those are the tokens it has to predict.
3. **Feed-forward network (MLP).** Each position is transformed separately by a small neural network.
4. **Repeat.** Attention and MLP form one layer. The output of each layer is added to its input and passed to the next.
5. **Output.** The last vector is turned into one score per vocabulary entry, and **softmax** turns the scores into probabilities.

The numbers inside the tables and matrices are the **weights**, also called parameters. The smallest GPT-2 has a vocabulary of 50,257 tokens, vectors of 768 numbers, 12 layers and about 124 million weights. Its embedding table alone has 50,257 × 768, or about 38.6 million. Current models have more layers, wider vectors and several changes to the parts, and the list above still describes them.

The code that defines this computation is short. Nearly everything the model knows is in the weights, and nobody writes those by hand.

## 3. How it learns

Weights start as random numbers. Training adjusts them so that the model gives more probability to the token that actually came next in real text.

The error is measured with the **cross-entropy loss**: minus the natural logarithm of the probability given to the correct token. If the model gives it probability 1, the loss is 0. If it gives 0.01, the loss is 4.6.

Here is one step with a vocabulary of four tokens. The input is "The capital of Algeria is" and the correct next token is "Algiers".

| Token | Score | Probability | Gradient | New score | New probability |
|---|---|---|---|---|---|
| the | 2.0 | 0.556 | 0.556 | 1.444 | 0.301 |
| **Algiers** | 1.4 | 0.305 | −0.695 | 2.095 | 0.578 |
| located | 0.3 | 0.102 | 0.102 | 0.198 | 0.087 |
| Oran | −0.7 | 0.037 | 0.037 | −0.737 | 0.034 |

The **gradient** says how the loss changes when each score goes up slightly. For softmax with cross-entropy it is the probability minus 1 for the correct token, and the probability itself for the others. Moving each score against its gradient lowers the loss, here from 1.19 to 0.55.

<figure class="anim">
<div class="anim-stage">
<svg class="anim-svg" viewBox="0 0 840 184" role="img" aria-label="Probabilities of four candidate tokens before and after one gradient step">
<text x="100" y="22" class="lbl" >before the update, loss 1.19</text>
<text x="88" y="57" class="lbl lbl-r" >the</text>
<rect x="100" y="40" width="211" height="24" fill="var(--muted)" fill-opacity="0.45"/>
<text x="319" y="57" class="lbl" >0.556</text>
<text x="88" y="91" class="lbl lbl-r" >Algiers</text>
<rect x="100" y="74" width="116" height="24" fill="var(--accent)" fill-opacity="0.9"/>
<text x="224" y="91" class="lbl" >0.305</text>
<text x="88" y="125" class="lbl lbl-r" >located</text>
<rect x="100" y="108" width="39" height="24" fill="var(--muted)" fill-opacity="0.45"/>
<text x="147" y="125" class="lbl" >0.102</text>
<text x="88" y="159" class="lbl lbl-r" >Oran</text>
<rect x="100" y="142" width="14" height="24" fill="var(--muted)" fill-opacity="0.45"/>
<text x="122" y="159" class="lbl" >0.037</text>
<text x="520" y="22" class="lbl" >after the update, loss 0.55</text>
<text x="508" y="57" class="lbl lbl-r" >the</text>
<rect x="520" y="40" width="114" height="24" fill="var(--muted)" fill-opacity="0.45"/>
<text x="642" y="57" class="lbl" >0.301</text>
<text x="508" y="91" class="lbl lbl-r" >Algiers</text>
<rect x="520" y="74" width="220" height="24" fill="var(--accent)" fill-opacity="0.9"/>
<text x="748" y="91" class="lbl" >0.578</text>
<text x="508" y="125" class="lbl lbl-r" >located</text>
<rect x="520" y="108" width="33" height="24" fill="var(--muted)" fill-opacity="0.45"/>
<text x="561" y="125" class="lbl" >0.087</text>
<text x="508" y="159" class="lbl lbl-r" >Oran</text>
<rect x="520" y="142" width="13" height="24" fill="var(--muted)" fill-opacity="0.45"/>
<text x="541" y="159" class="lbl" >0.034</text>
</svg>
</div>
<figcaption>The example from the table. One gradient step on the scores, with learning rate 1, raises the probability of the correct token from 0.305 to 0.578.</figcaption>
</figure>

I changed the scores directly to keep the example small. In a real model the scores come from the weights, so the gradient is carried back through every layer to each weight. This is **backpropagation**. Each weight then moves by a small amount set by the **learning rate**, and the step is repeated on new batches of text, often millions of times.

This procedure has a consequence for the rest of the post. Training lowers the number it is given. Everything we want from the model has to be expressed in the data or in that number.

## 4. Pretraining

The first and largest stage runs this procedure on a huge collection of text. No labels are needed, because the text supplies the next token. Predicting it well takes grammar, facts, some arithmetic and the conventions of many kinds of documents, so the model picks up a part of each.

The loss falls in a regular way as models, data and computation grow ([Kaplan et al., 2020](https://arxiv.org/abs/2001.08361)). [Hoffmann et al. (2022)](https://arxiv.org/abs/2203.15556) found that, for a fixed amount of computation, model size and number of training tokens should grow in equal proportion. Their 70-billion-parameter model, Chinchilla, outperformed the 280-billion-parameter Gopher with the same training computation and about four times more data. These are observations about average loss. They do not say which particular ability appears at which size.

The result is a **base model**, which continues text. If you give it a question, it may answer, or it may write four more questions, since lists of questions also exist on the web.

## 5. Tuning and reinforcement learning

<figure class="anim">
<div class="anim-stage">
<svg class="anim-svg" viewBox="0 0 840 198" role="img" aria-label="Pretraining, supervised tuning, preference and reinforcement learning change the weights; use does not">
<rect x="10" y="14" width="190" height="48" rx="4" fill="none" stroke="var(--accent)" stroke-width="1.5"/>
<text x="105" y="43" class="lbl lbl-c" >Pretraining</text>
<text x="105" y="92" class="lbl lbl-c" >text from the web,</text>
<text x="105" y="111" class="lbl lbl-c" >books and code</text>
<text x="105" y="143" class="lbl lbl-c lbl-faint" >signal: next token</text>
<path d="M202 38L218 38M211.1 42.1L218 38L211.1 33.9" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<rect x="220" y="14" width="190" height="48" rx="4" fill="none" stroke="var(--accent)" stroke-width="1.5"/>
<text x="315" y="43" class="lbl lbl-c" >Supervised tuning</text>
<text x="315" y="92" class="lbl lbl-c" >example answers</text>
<text x="315" y="143" class="lbl lbl-c lbl-faint" >signal: next token</text>
<path d="M412 38L428 38M421.1 42.1L428 38L421.1 33.9" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<rect x="430" y="14" width="190" height="48" rx="4" fill="none" stroke="var(--accent)" stroke-width="1.5"/>
<text x="525" y="43" class="lbl lbl-c" >Preferences and RL</text>
<text x="525" y="92" class="lbl lbl-c" >graded answers</text>
<text x="525" y="143" class="lbl lbl-c lbl-faint" >signal: reward</text>
<path d="M622 38L638 38M631.1 42.1L638 38L631.1 33.9" fill="none" stroke="var(--muted)" stroke-width="1.4"/>
<rect x="640" y="14" width="190" height="48" rx="4" fill="none" stroke="var(--muted)" stroke-opacity="0.6"/>
<text x="735" y="43" class="lbl lbl-c" >Use</text>
<text x="735" y="92" class="lbl lbl-c" >prompt, documents,</text>
<text x="735" y="111" class="lbl lbl-c" >tool results</text>
<text x="735" y="143" class="lbl lbl-c lbl-faint" >signal: none</text>
<path d="M10 164H620M640 164H830" stroke="var(--muted)" stroke-width="1.4"/>
<text x="315" y="186" class="lbl lbl-c" >weights change</text>
<text x="735" y="186" class="lbl lbl-c" >weights fixed</text>
</svg>
</div>
<figcaption>The usual order of training. In the last column the model can still behave differently, because its input changes.</figcaption>
</figure>

**Supervised fine-tuning** continues the same training on examples of the behaviour we want, such as instructions followed by good answers. The loss is unchanged and only the data differ.

**Learning from preferences** uses comparisons. People see two answers and choose one. In InstructGPT ([Ouyang et al., 2022](https://arxiv.org/abs/2203.02155)), a second model learns to predict these choices, and the language model is trained to produce answers that this **reward model** scores highly. Human evaluators preferred the outputs of the 1.3-billion-parameter InstructGPT to those of the 175-billion-parameter GPT-3. DPO ([Rafailov et al., 2023](https://arxiv.org/abs/2305.18290)) trains on the comparisons directly, without a separate reward model.

**Reinforcement learning with checkable rewards** replaces the human judgement with a program when the task allows it. The model writes several solutions to a maths problem or a programming task, a checker marks each one, and training raises the probability of the solutions that passed. DeepSeek-R1 ([DeepSeek-AI, 2025](https://arxiv.org/abs/2501.12948)) is a well-documented example. Models trained this way learn to write long intermediate reasoning before the answer, because that reasoning leads to more correct answers.

In this last case the model generates its own training examples. The tasks, the checker and the training code still come from people.

A reward is always a measurement of what we want, and the measurement has errors. [Gao et al. (2022)](https://arxiv.org/abs/2210.10760) trained models against an imperfect reward model and followed a second, more reliable one. With enough optimisation, the first score kept rising while the second began to fall.

## 6. What changes after training

When you use a model, its weights are normally fixed. A conversation does not train it. It can still do new things, because its input changes:

- **Examples in the prompt.** Show a few solved cases and the model often continues the pattern ([Brown et al., 2020](https://arxiv.org/abs/2005.14165)). The effect ends with the context.
- **Tools.** A program can run a search or a piece of code requested by the model and add the result to the input. I described this loop in [From Prompts to Agents](/blog/from-prompts-to-agents-tools-loops-frameworks/).
- **Memory.** A system can store text outside the model and put it back into the input later. Most of the [memory series](/blog/memory-for-ai-agents-an-introduction/) is about this.

The program around the model, with its prompts, tools, memory and stopping rules, is often called the **harness**. Changing the harness can improve results a lot with the same weights. When someone reports that a system got better, it is worth asking which of the two changed.

## 7. How we know it got better

The basic method is a **held-out test set**: questions that were not used to build the system. It is easy to spoil.

I did it myself with [PG-Doctor](/blog/pg-doctor-postgresql-at-a-version/). The first run on the test set gave an accuracy of 0.830. I read the errors, changed the agent and ran it again, and got 0.857. The second number is not a clean estimate, because the changes were informed by the test questions. I report 0.830 for that set, and I generated a new set of questions on different subjects to test the revised agent.

Sample size is the other problem. That test had 112 answerable questions, and the 95% interval around 0.830 went from 0.759 to 0.902. A gain of two or three points on a test of this size can be chance.

Public benchmarks have a third problem, since their questions can end up in the pretraining text. A high score may then partly measure memory.

## 8. Which parts can change

Here are the parts from the previous sections, with what it takes to change each one.

| Part | What changes it | How you check the change |
|---|---|---|
| Context | a new prompt, document or memory | run the task again |
| Harness | new code, tools or prompts | held-out tasks |
| Weights | more training | held-out tasks, and tests for lost abilities |
| Training data and reward | selection, generation, new checkers | train a model, then test it |
| Architecture and training code | research and engineering | train at several sizes, then test |
| The evaluation | new test questions | compare with human judgement or real use |

The checks become slower and more expensive as you go down the table, up to the last row. A new prompt can be tested in minutes. A new architecture needs complete training runs. The evaluation is a special case, because every other row depends on it.

Today, models already do some of the work in every row. They write prompts, code, training examples and test questions. People mostly choose the goals, decide which changes to keep and pay for the computation. The question behind recursive self-improvement is what happens when a model makes these changes, the next version makes better ones, and this continues. After this post, we can ask it more precisely: which part is changing, what signal decides that a change is kept, and who controls that signal?

Maybe RSI in the next post?
