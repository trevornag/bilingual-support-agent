# How search works here: BM25 vs. embeddings

When a customer asks a question, the app first has to find the right part of the TrevorShield policy documents. This step is called **retrieval**. This page explains the method we use (BM25), the main alternative (embeddings), and when it would make sense to switch. It assumes you've used neither.

**The short version:** BM25 matches *words*. Embeddings match *meaning*.

Line numbers refer to [app/retrieval.py](../app/retrieval.py) as of commit `f542b68`. The scores are real output from that version, rounded.

## Before any scoring: split into sections

We search sections, not whole documents, so the result is a short passage that answers the question. Each document is split at its `##` headings ([lines 170-180](../app/retrieval.py#L170-L180)). That gives 55 sections in English. French is searched separately, using only French sections.

## How BM25 scores a section

Take the question **"What is the collision deductible?"** After dropping filler words, two words matter: *collision* and *deductible*. BM25 gives each section points for each word, based on three ideas.

**1. Rare words are worth more** ([lines 165-167](../app/retrieval.py#L165-L167))

| Word | Sections containing it | Rarity weight |
|---|---|---|
| collision | 3 of 55 | 2.77 |
| deductible | 17 of 55 | 1.16 |

*Collision* narrows the search much more than *deductible* does, so it counts for more.

**2. Repeating a word helps, but less each time** ([line 159](../app/retrieval.py#L159), controlled by `K1` on [line 17](../app/retrieval.py#L17))

In the auto "Deductibles" section, *deductible* counts 12 times and earns 2.55 points. A single mention would have earned about 1.08. So 12 times the mentions gives only about 2.4 times the points, and a section can't win just by repeating a word.

**3. Long sections are held to a higher standard** ([line 157](../app/retrieval.py#L157), controlled by `B` on [line 18](../app/retrieval.py#L18))

A long section contains more words, so it matches more by chance. BM25 compares each section's length with the average and adjusts for it.

The points are then added up:

| Section | collision | deductible | Total |
|---|---|---|---|
| Auto Coverage > **Deductibles** | 3.76 | 2.55 | **6.31** |
| Auto Coverage > Plans | 2.46 | 1.81 | 4.27 |
| Filing a Claim > Reporting deadlines | 2.58 | 0 | 2.58 |

The top three sections are returned ([lines 162-163](../app/retrieval.py#L162-L163)), and the right one is first.

### Two additions of our own

These aren't part of standard BM25:

- **Headings count three times** ([line 20](../app/retrieval.py#L20) and [lines 105-106](../app/retrieval.py#L105-L106)). A word in a title says more about a section than one buried in its text. That's partly why *deductible* reaches 12 above.
- **A minimum match** ([line 22](../app/retrieval.py#L22), applied on [lines 149](../app/retrieval.py#L149) and [155-156](../app/retrieval.py#L155-L156)). A section must match at least 30% of the question's total rarity weight, or it's dropped. This lets the app say "I couldn't find that" instead of returning a poor match.

## Stopwords, stemming and synonyms

A computer sees *cancel* and *cancelling* as two unrelated words. These three steps clean up the text before BM25 runs.

| Step | What it does | TrevorShield example | Code |
|---|---|---|---|
| **Stopwords** | Ignores filler words | "What is the collision deductible?" becomes *collision*, *deductible* | [Lines 25-39](../app/retrieval.py#L25-L39) |
| **Stemming** | Groups forms of the same word | *cancel*, *cancelling* and *cancellation* all become `cance`; *résilier* and *résiliation* become `resil` | [Lines 193-201](../app/retrieval.py#L193-L201) |
| **Synonyms** | Links customers' words to the documents' words | *stolen* also matches *theft*; *crevaison* (flat tire) also matches *pneu crevé* | [Lines 42-79](../app/retrieval.py#L42-L79), used on [lines 138-141](../app/retrieval.py#L138-L141) |

Our stemming is crude: it trims a few endings and keeps the first five letters. That works in both languages with very little code, but it makes mistakes. *Policy* and *police* both become `polic`, so the search can't tell them apart.

## Why "I ran out of gas" fails

The answer is in the documents. The Roadside Assistance "Services included" section says:

> Fuel delivery: up to **10 litres** delivered; the customer pays for the fuel itself

But the customer said *gas* and the document says *fuel*. After stopwords, the search has three words:

| Word | Sections containing it | Weight |
|---|---|---|
| ran | 0 | 4.72 |
| out | 2, both about home insurance | 3.11 |
| gas | 0 | 4.72 |

The total weight is 12.55, so a section needs 30% of that, or **3.76**, to pass. The best any section can do is match *out*, for **3.11**. Nothing passes, so the app says it found nothing. That's the right behaviour when unsure, but it's still a miss.

**Wouldn't adding "gas = fuel" fix it?** Not by itself. The fuel section would then match with a weight of 3.11, but *ran* and *out* still count as important unmatched words, and the bar would be 3.28. We'd also need to treat *ran* and *out* as filler. That's the weakness of this approach: each fix covers one phrasing, and customers always find another.

## What embeddings would do differently

An **embedding model** turns a piece of text into a long list of numbers that represents its meaning. Think of it as a location on a map, where texts with similar meanings sit close together.

1. **Ahead of time:** turn each policy section into numbers and store them.
2. **For each question:** turn the question into numbers with the same model.
3. **Return the sections closest to the question.** No shared words are needed.

"I ran out of gas" and "Fuel delivery: up to 10 litres" share no useful words, but they're about the same situation, so an embedding model would probably place them close together. We haven't tested this here.

| | BM25 (what we use) | Embeddings |
|---|---|---|
| Matches | Words | Meaning |
| "I ran out of gas" → fuel delivery | Misses | Likely finds |
| Exact terms such as "Q-17" or "Prestige" | Strong | Can be weaker |
| French question, English document | Mostly no | Possible with a multilingual model |
| Why did this section win? | You can check the arithmetic | Hard to explain |
| Saying "nothing matches" | Easy when no words match | Something is always closest, so the cutoff needs careful tuning |
| Needs | Plain Python | A model: a paid service, or one you run yourself |
| Privacy | The search stays on the machine | With a hosted service, questions are sent to another company |

Embeddings aren't simply better. They fix the vocabulary problem and bring new costs.

## When to switch

BM25 suits this project today: 20 short documents, clear headings, no budget, and an easy-to-explain result. In a one-off check of 20 new questions, the right document came first for 15 and was in the top three for 18. That's a small sample, so treat it as a rough guide.

It would be time to add embeddings if:

- **Tests show that wording is the problem.** Many real questions fail because customers use different words, not because the answer is missing.
- **The synonym table keeps growing** and each new entry fixes only one question.
- **The documents grow** to hundreds, written by many people with different vocabulary.
- **Questions must match documents in another language.**

Try these in order, measuring each on the same set of questions:

1. **Let Claude rewrite the search.** Once the planned agent loop exists, Claude can turn "I ran out of gas" into "fuel delivery roadside" before searching. This needs an API key, but no new search system.
2. **Use both (hybrid search).** Run BM25 and embeddings, then combine the rankings. This keeps BM25's strength on exact terms and adds matching by meaning.
3. **Use embeddings alone** only if tests show that BM25 no longer adds anything.

## The 30-second version

> "Before the assistant answers, it has to find the right policy section. I used BM25, which scores sections by matching words, and rare words count more. It's free, fast and easy to explain, which suits 20 short documents. The weakness is vocabulary: a customer says 'gas', the document says 'fuel', and it misses. Embeddings compare meaning, so they'd probably catch that, but they add cost and are harder to explain. If testing showed wording was the problem, I'd combine the two."
