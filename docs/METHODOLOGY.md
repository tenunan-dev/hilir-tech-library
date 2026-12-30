# HILIR TechLib: methodology

How HILIR TechLib collects, checks, ranks and compares information on energy and industrial technologies.

*Checked against the working app on 30 December 2026.*

## 1. What kind of data this is

TechLib is a library, not a calculator. The figures in it were **read from published pages**. TechLib does not calculate costs or efficiencies, and it does not convert or average them.

```mermaid
flowchart TD
  A[Public source found] --> B[Read its terms of use]
  B --> C[Read the page]
  C --> D[Write the record in our own words]
  D --> E{Figure found with a source?}
  E -->|Yes| F[Record figure, basis, year, link]
  E -->|No| G[Record the gap and why]
  F --> H[Searchable library]
  G --> H
```

## 2. How a record is made

| Rule | What it means for you |
|---|---|
| A page must have been read | Nothing is recorded from memory |
| Every figure has a source link | You can open the page it came from |
| Cost figures carry a year and a basis | Such as plant type, capacity or capture rate. If the source gives no year, the record says so |
| Missing facts are listed as gaps | With the reason, and where to look next |
| Licence and reuse labels are recorded | Every collected text can be searched and read inside the library; a human decides what is published or shared outside it |

**Record types:** technologies, suppliers, equipment, projects, products, materials, drawings, standards, sources and terms.

The wider **technology register** is an indicative list. An entry with no technology card has not been checked.

## 3. Reading the figures

- **Do not compare two costs before you check their basis.** One may be for equipment only and another for a whole plant, in different years.
- **Maturity** is the status that the sources report, such as commercial or pilot.
- **Suppliers' claims are claims.** They are recorded with their source and not tested.
- **Status changes.** "Under construction" was true on the date of the source.

## 4. How search ranks results

**Question answered:** why did this result come first?

```mermaid
flowchart TD
  A[Your words] --> B[Add equal terms, such as carbon and CO2]
  B --> C[Keyword ranking]
  A --> D[Ranking by meaning]
  B --> E[Ranking for rare words, such as product codes]
  C --> F[Combine the rankings]
  D --> F
  E --> F
  F --> G[Small boost for technology cards and for the region]
```

**Keyword ranking.** Records that cover more of your ideas come first. Within that, BM25 (Robertson and Zaragoza, 2009) scores each record. A word counts more when it is rare in the library, and more when it is in the title:

$$\text{score} = \sum_{t}\text{IDF}(t)\cdot\frac{f_t\,(k_1+1)}{f_t+k_1\left(1-b+b\,\dfrac{L}{\bar L}\right)}$$

$f_t$ is how often the word appears and $L/\bar L$ is the length of the record compared with the average.

**Ranking by meaning.** A language model turns text into a list of numbers. Texts with similar meaning have similar numbers. Closeness is the cosine of the angle between them:

$$\cos\theta = \frac{\mathbf q\cdot\mathbf d}{\lVert\mathbf q\rVert\,\lVert\mathbf d\rVert}$$

The model is small (384 numbers per text) and runs inside the library service, so no external embedding service is called for a search; repeated questions reuse the same query numbers. If the meaning ranking is unavailable, results come from keyword and rare-word ranking alone.

**Combining them.** Reciprocal rank fusion (Cormack et al., 2009) adds the positions from each ranking:

$$\text{fused score} = \sum_{\text{rankings}}\frac1{60+\text{position}}$$

Technology cards are then multiplied by 1.3. Records on Southeast Asia are multiplied by 1.25 and on Asia Pacific by 1.15, because the library serves this region.

**What the order means.** It shows how well a record matches your words. It does not show quality, and it is not a recommendation.

## 5. How technologies are compared

A comparison puts the recorded facts side by side, with their sources. It is ordered by maturity and then by name. No score is calculated and no winner is chosen.

## 6. Limits

- The library is a selection, weighted toward Southeast Asia and Asia Pacific. A missing supplier or plant does not mean that it does not exist.
- Figures come from different years, sizes and places.
- Links can break after a page was read.

## 7. Sources

1. Every record names its own sources, with links.
2. Robertson, S. and Zaragoza, H. (2009), "The probabilistic relevance framework: BM25 and beyond", *Foundations and Trends in Information Retrieval* 3(4), 333–389.
3. Cormack, G. V., Clarke, C. L. A. and Büttcher, S. (2009), "Reciprocal rank fusion outperforms Condorcet and individual rank learning methods", *Proceedings of SIGIR*, 758–759.
