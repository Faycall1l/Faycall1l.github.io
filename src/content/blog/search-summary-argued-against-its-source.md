---
title: "Search summaries can invert attribution"
description: "Google's AI overview told Shaun that Walker Connor argues the nation is primordial. His article argues the opposite. Why retrieval found the right text and still got the side wrong."
date: 2026-11-03
tags: ["retrieval", "nlp", "rag", "essay"]
---

In [Suicide of a Nation](https://youtu.be/iL3gpxD6_rs), [Shaun](https://www.youtube.com/@Shaun_vids) looks up Walker Connor's 2004 article "The Timelessness of Nations". Google's AI overview summarises it like this:

> Connor argues that the concept of the nation is inherently primordial and psychologically ancient. He challenges modernist academic views [...] arguing that national identity predates modern state-building.

<div class="img-scroll">
<img src="/blog/search-summary/overview.jpg" alt="Google's AI overview asserting that Walker Connor argues the nation is inherently primordial and that national identity predates modern state-building, followed by a key takeaways list" />
</div>

*The overview as it appeared on the results page (screenshot from Shaun's video).*

This is backwards. Connor is a modernist: he holds that mass national consciousness is recent. The abstract's first sentence says so:

> Anthony Smith has criticized my conclusion that most of the peoples currently recognized as constituting nations acquired national consciousness only in the late nineteenth or early twentieth centuries.

<div class="img-scroll">
<img src="/blog/search-summary/paper.jpg" alt="First page of Connor's article in Nations and Nationalism, showing the abstract that begins 'Anthony Smith has criticized my conclusion'" />
</div>

*First page of the article (screenshot from the same video).*

Smith disputed the late dating. The article is Connor's reply. The overview took the position Connor was answering and put it under his name. Shaun caught it only because he had just read Connor.

Connor's position has been in print since 1990. In "When is a nation?" he argues that European nations are far younger than their founding stories claim: national consciousness is something a mass population acquires, and illiterate, unrecorded masses leave no date for when that happened. Weber's *Peasants into Frenchmen* pushes the date for France as late as the First World War. Smith replies that cultural continuities predate the modern state, and the article quotes him accusing Connor of "radical modernism". The 2004 article answers Smith point by point and restates the late dating. Then it adds a turn:

> while in factual/chronological history a nation may be of recent vintage, in the popular perception of its members, it is 'eternal', 'beyond time', 'timeless'. And it is not facts but perceptions of facts that shape attitudes and behavior.

<div class="img-scroll">
<img src="/blog/search-summary/passage.jpg" alt="The closing passage as the video displays it, opening mid-sentence at 'nation emerged so difficult' and ending at 'perceptions of facts that shape attitudes and behavior'" />
</div>

*The closing passage as it appears in the article.*

The "timelessness" in the title belongs to the members' perception, not to the historical record. A nation can be recent and still feel eternal.

```mermaid
flowchart TB
    subgraph Exchange["The exchange, as printed"]
        direction TB
        S["<b>Smith's criticism</b><br/><span style='font-size:14px'>nations rest on old ethnic continuities; the late dating is mistaken</span>"]
        C["<b>Connor's conclusion</b><br/><span style='font-size:14px'>mass national consciousness is a late 19th and early 20th century acquisition</span>"]
        R["<b>The 2004 rejoinder</b><br/><span style='font-size:14px'>quotes Smith at length, rebuts him point by point, restates the conclusion</span>"]
        S --> R
        C --> R
    end
    O["<b>What the overview reported</b><br/><span style='font-size:14px'>Connor argues the nation is primordial and challenges modernism</span>"]
    R -->|"passages extracted without speaker or role"| O
    classDef inverted fill:#f8e3e3,stroke:#b54848,color:#3f1414
    class O inverted
```

Why did it happen? I have no access to Google's retrieval logs, so these causes are inferred from the article's structure. Each can be checked against the printed text.

The first cause is structural. A rejoinder quotes its opponent, so the article contains sentences asserting that nations are primordial. They are Smith's, quoted so Connor can rebut them. Dense similarity treats an opponent's claim and the author's claim as near-identical content, because both discuss the same subject in the same words. Who is speaking is structure, and content retrieval discards it. (The [embeddings tutorial](/blog/embeddings-from-one-hot-to-retrieval/) builds similarity as distance between meanings; it has no slot for who holds a view.)

<div class="img-scroll">
<img src="/blog/search-summary/smith.jpg" alt="A long passage from the article quoting Smith's argument, discussing mass participation, women's suffrage, and 'such a radical modernism', with 'Walker Connor' and 'radical modernism' underlined in red" />
</div>

*The article quoting Smith at length (screenshot from the video).*

The title does the rest. "The Timelessness of Nations" sounds like a claim that nations are old. Inside the paper it is a claim about perception.

Connor's own vocabulary half-matches the error. Elsewhere he argues the ethnonational bond is subconscious and nonrational. "Psychologically ancient" is half true of that. The overview turned it into a claim about chronology: the bond feels old, so the nation is old. His closing sentence exists to block that step. The mistake predates the model: Conversi's obituary of Connor notes it is "surprising to see him sometimes designated as a 'primordialist' author".

The pipeline found the right article, the right author and year, on-topic passages, and wrote fluent prose with a correct citation. Every signal was green. Nothing was ever asked who holds which view.

```mermaid
flowchart LR
    Q["<b>Query</b><br/><span style='font-size:14px'>article title</span>"] --> RT["<b>Retrieve</b><br/><span style='font-size:14px'>right document, on-topic spans</span>"] --> SC["<b>Summarise</b><br/><span style='font-size:14px'>fluent synthesis, correct citation</span>"] --> OUT["<b>Output</b><br/><span style='font-size:14px'>opposite conclusion, no error raised</span>"]
    classDef ok fill:#e6f0e0,stroke:#6a994e,color:#1f2f17
    classDef bad fill:#f8e3e3,stroke:#b54848,color:#3f1414
    class Q,RT,SC ok
    class OUT bad
```

Nothing downstream could catch it, and three research areas name the missing step. The first is quote attribution: recovering who said quoted text, because the words alone do not identify the holder of the view.

<div class="img-scroll">
<img src="/blog/search-summary/quote-attribution-science.png" alt="Table 3 of Elson and McKeown: sample outputs from Dickens, Flaubert, Chekhov and others, with extracted speaker names in bold" />
</div>

*Table 3, [Automatic Attribution of Quoted Speech in Literary Narrative](https://cdn.aaai.org/ojs/7720/7720-13-11250-1-2-20201228.pdf), Elson and McKeown (2010).*

The second is stance detection: separating what a text says from which side its speaker takes. Here the needed decision is simpler: does the passage assert a claim, quote it, or rebut it?

<div class="img-scroll">
<img src="/blog/search-summary/stance-detection-science.png" alt="Figure 1 of Stance Detection: a text and a target go into stance detection, which outputs Favor, Against or Neither" />
</div>

*Figure 1, [Stance Detection: A Survey](https://repository.bilkent.edu.tr/bitstreams/21fdfcb5-85df-46ba-a8aa-4041a331f055/download), Küçük and Can (2020).*

The third is attribution evaluation. Measuring attribution is not the same as checking correctness. A fluent answer can cite real text while carrying it as the wrong person's assertion.

<div class="img-scroll">
<img src="/blog/search-summary/attribution-science.png" alt="Figure 1 of Measuring Attribution: examples E1 to E7 of utterances in context and their explicatures, including cases with no interpretable explicature" />
</div>

*Figure 1, [Measuring Attribution in Natural Language Generation Models](https://arxiv.org/pdf/2112.12870.pdf), Rashkin et al. (2023).*

RAG work makes the same point: a citation can be correct while the attribution is unfaithful.

<div class="img-scroll">
<img src="/blog/search-summary/correctness-faithfulness-science.png" alt="Figure 1 of Correctness is not Faithfulness: four answer scenarios for the capital of Germany: faithful citation, citing related context, correct but unfaithful, incorrect citation" />
</div>

*Figure 1, [Correctness is not Faithfulness in Retrieval Augmented Generation Attributions](https://staff.fnwi.uva.nl/m.derijke/wp-content/papercite-data/pdf/wallat-2025-correctness.pdf), Wallat et al. (2025).*

The paper then measures it. It inserts claims into unrelated documents and checks whether the model cites them. The green bars are the cases where it did. Up to 57% of such insertions were post-rationalized: the citation looked right, the model had not relied on it.

<div class="img-scroll">
<img src="/blog/search-summary/post-rationalization-results.png" alt="Figure 6 of Correctness is not Faithfulness: bar chart of total cases, original statement found, and adversarial document cited, for random, relevant uncited, and cited-for-other-reasons documents" />
</div>

*Figure 6, same paper: post-rationalization results. The highlighted series counts cases where the model cited the injected document.*

Content-only evaluation misses this too. Recall, relevance and citation correctness all pass. The [retrieval evaluation post](/blog/retrieval-agents-can-trust-hybrid-rewriting-eval/) scores recall, citations and abstention; the [GroundMem report](/blog/groundmem-layered-agent-memory-evidence-links/) scores whether evidence reaches the answer. Neither asks whether a passage asserts a claim or reports it in order to reject it.

The same failure appears in agent memory. Store "Connor argues that nations are primordial" as a memory. It passes every content check: right document, right topic, words present. It fails only when asked whose assertion it is. No passage has Connor making the claim.

GroundMem already requires an evidence link for every stored proposition and rejects claims the passage cannot support. The addition this case needs: the link must record who spoke and how (asserted, quoted, rebutted). Without roles, every rebuttal in a corpus becomes a possible endorsement, and the more disagreement the corpus holds, the more misattributions come out.

What would a system need to avoid this? At write time it should record who spoke and whether they asserted, quoted or rebutted, instead of reconstructing that when the answer is composed. Ranking has to look at stance as well as similarity, because the passage that best refutes a claim looks just like the one that makes it. When passages cannot establish who holds a view, the output should say so or attribute it ("Smith's position, as Connor quotes it"); the overview did neither. And it should lead with the source's own framing: the article's first sentence names the exchange, which makes it the cheapest check available.

The reader still has to open the source. Shaun's check took one paragraph because he had read the author.

This is one overview, captured in one video. Nothing here re-measures a system, and no benchmark in the linked reports was run on this case. I am not claiming any model believes anything. The criticism concerns the output: a view attributed to the speaker who rejects it, delivered with a citation that invites trust.

## References

1. Connor, W. (2004). The timelessness of nations. *Nations and Nationalism*, 10(1-2), 35-47. https://doi.org/10.1111/j.1354-5078.2004.00153.x
2. Connor, W. (1990). When is a nation? *Ethnic and Racial Studies*, 13(1), 92-103. https://doi.org/10.1080/01419870.1990.9993663
3. Connor, W. (1993). Beyond reason: The nature of the ethnonational bond. *Ethnic and Racial Studies*, 16(3), 373-389. https://doi.org/10.1080/01419870.1993.9993788
4. Smith, A. D. (1998). *Nationalism and Modernism: A Critical Survey of Recent Theories of Nations and Nationalism.* Routledge.
5. Weber, E. (1976). *Peasants into Frenchmen: The Modernization of Rural France, 1870-1914.* Stanford University Press.
6. Conversi, D. (2017). Walker Connor (1926-2017), pioneer in the study of nationalism. *Nations and Nationalism*, 23(3), 437-440. https://doi.org/10.1111/nana.12331
7. Shaun. *Suicide of a Nation* (video). YouTube, 2026. https://youtu.be/iL3gpxD6_rs
8. Elson, D. K., & McKeown, K. (2010). Automatic attribution of quoted speech in literary narrative. *Proceedings of AAAI 2010*. https://ojs.aaai.org/index.php/AAAI/article/view/4773
9. Measuring attribution in natural language generation models. (2023). *Computational Linguistics*, 49(4). https://doi.org/10.1162/coli_a_00486
10. Küçük, D., & Can, F. (2020). Stance detection: A survey. *ACM Computing Surveys*, 53(1), 1-37. https://doi.org/10.1145/3369026
11. Correctness is not faithfulness in retrieval augmented generation attributions. (2025). *SIGIR ICTIR*. https://doi.org/10.1145/3731120.3744592
