# Full-text search: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/search

---

System Design

14 of 63 lessons read

· 140 XP

22%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   5/11
  1. [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling)
  2. [Indexes](https://whitebox.ac/system-design/concepts/indexes)
  3. [Transactions and isolation](https://whitebox.ac/system-design/concepts/transactions)
  4. [Storage engines](https://whitebox.ac/system-design/concepts/storage-engines)
  5. [Full-text search](https://whitebox.ac/system-design/concepts/search)
  6. [Replication](https://whitebox.ac/system-design/concepts/replication)
  7. [Sharding](https://whitebox.ac/system-design/concepts/sharding)
  8. [Consistency models](https://whitebox.ac/system-design/concepts/consistency-models)
  9. [Choosing SQL or NoSQL](https://whitebox.ac/system-design/concepts/sql-vs-nosql)
  10. [Distributed transactions](https://whitebox.ac/system-design/concepts/distributed-transactions)
  11. [Consensus and leader election](https://whitebox.ac/system-design/concepts/consensus)
3. 3  Messaging and streams   0/11
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Data](https://whitebox.ac/system-design/roadmap)

Lesson 5 of 11

# Full-text search

Build an inverted index from analyzed text, rank matches with BM25, keep it synced with the source database, and decide when a search engine pays off.

2,825 words · 13 min read   Ultra Premium Useful background: [Indexes](https://whitebox.ac/system-design/concepts/indexes), [Storage engines](https://whitebox.ac/system-design/concepts/storage-engines)

## An inverted index maps each word to the documents that contain it

*Full-text search* finds the documents that contain the words of a query and ranks them by how well they match. A shopper types "running shoes", and the store should list "Trail running shoes with a grippy sole" first, followed by other listings that mention running or shoes, within tens of milliseconds across millions of products.

An ordinary database index on the title column cannot do this. A B-tree orders whole values, so it can find titles that start with "Running" but not titles that contain "running" in the middle. `WHERE title LIKE '%running shoes%'` reads every row, still misses "Running shoe laces" because its characters differ, and has no notion of one match being better than another.

Search engines turn the relationship around. Instead of storing, for each document, the words it contains, an *inverted index* stores, for each word, the list of documents that contain it. That list is a *postings list*, and each entry, a posting, records a document id and usually how often and where the word occurs in it. Answering a query becomes a lookup of a few postings lists, whose length depends on how common the query's words are rather than on the size of the collection.

Input

query "running shoes" over 6 product listings

Output

run: listings 1, 2, 4, 6; shoe: listings 1, 2, 5 (twice in 5); 7 postings read; ranked 1, 2, 5, 4, 6

## Follow a search box from a scan to an index that keeps up

What does it take to move search out of the database, and how does the second copy stay right? The scenario below follows a store's search box from a LIKE scan to a search engine fed through a queue, in six steps. Step through it with Next, or press Play all.

Its numbers come from a small model. Shoppers send 40 searches a second, and sellers and the stock system change 200 listings a second. During a scan the database compares 20 million titles a second. The search engine reads 100 million postings a second, and a search reads 200,000 of them. Committing a change takes the database 0.5 ms, and indexing a changed listing takes the search engine the same. One indexer handles 500 changes a second, and the search engine refreshes what searches can see once a second. A store slows as it fills: a request's time there is its idle time divided by (1 - load). Past 100% load it turns away what it cannot finish, and the requests it keeps wait behind a full queue. Index lag is how long after a change commits a search can find it, and Lost updates counts the changes that will never reach the index.

The inverted index made a search read 200,000 postings where the scan read 10,000,000 titles. The cost was a second copy of the catalog, and a copy is only as good as what feeds it. Written by the application, the index lost 24,000 changes in one 2-minute restart, and nothing sent them again. Fed from the database through a queue, the same restart left it behind for 80 seconds after the engine came back, and then correct.

The rest of this lesson opens the two boxes the scenario kept shut. First the index itself: how text becomes the terms it stores and how matches are ranked. Then the refresh and the pipeline that decide how far it runs behind the database.

## An analyzer turns text into the terms the index stores

Text passes through an *analyzer* before it reaches the index. Elasticsearch describes three stages: zero or more character filters clean the raw text, exactly one tokenizer splits it into tokens, and zero or more token filters change, remove or add tokens. A typical English analyzer splits on spaces and punctuation, lowercases, removes very common words and reduces each word to a stem.

Take the listing "Socks for running and hiking, pack of five". Splitting gives eight tokens. Lowercasing lets "Socks" match a query for "socks". Removing the stop words "for", "and" and "of" leaves five. Stemming maps "socks" to `sock`, "running" to `run` and "hiking" to `hike`, so the stored terms are `sock`, `run`, `hike`, `pack` and `five`. Martin Porter's 1980 algorithm is the classic English stemmer; his own page now recommends the later Snowball version, often called Porter2, for practical work.

The query passes through *the same analyzer*. "Running shoes" becomes `run` and `shoe`, exactly the terms stored for the listings. If the index stemmed and the query did not, `running` would match nothing. For the same reason, changing an analyzer means rebuilding the index: the stored terms were produced by the old rules.

Each step trades finding more documents against finding the right ones. Stemming lets "shoes" match "shoe", but an aggressive stemmer can merge unrelated words, as Porter's does with "universe" and "university". Removing stop words shrinks the index but breaks a phrase search for "to be or not to be". Product search usually adds synonyms, so that "sneakers" finds running shoes, and fuzzy matching, which also accepts terms within one or two edits of a mistyped query term.

## A query merges sorted postings lists

Postings lists are kept sorted by document id. An OR query, which accepts any term, walks all the lists together and collects every document id it meets. An AND query, which needs every term, intersects them: it advances a pointer in each list and emits a document only when every pointer rests on it. Intersecting lists of lengths m and n takes O(m + n) steps, skip pointers let the walk jump over long stretches that cannot match, and starting from the shortest list, usually the rarest term's, keeps the work small.

Phrase queries such as "running shoes" in that order need positions as well. The index stores where each term occurs in the document, and the phrase matches when `shoe` sits at position p + 1 wherever `run` sits at position p. Positions make the index larger, so fields that never need phrase search can leave them out.

The work grows with the number of postings read, not with the number of documents. In a store with 10 million listings, a query reads the postings for its few terms, perhaps a few hundred thousand entries for common words, while a substring scan reads all 10 million titles and compares each one character by character.

## BM25 rewards rare terms, repeated terms and short fields

Matching decides which documents are candidates, and ranking decides their order. *BM25*, the default similarity in Lucene and so in Elasticsearch, OpenSearch and Solr, adds up one score per query term. Each term's score multiplies how rare the term is across the collection by how strongly it appears in this document.

Text

```
score(D, Q) = sum over terms t in Q of              IDF(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * |D| / avgdl))IDF(t) = ln(1 + (N - n + 0.5) / (n + 0.5))
```

BM25 as Lucene computes it. tf counts the term in document D, |D| is D's length in terms, avgdl the average length, N the number of documents and n the number that contain t.

Three ideas sit inside the formula. *Rarity*: `shoe` occurs in 3 of the 6 listings in the example below, so its IDF is ln 2, about 0.693, while `run` occurs in 4 and gets 0.442; a rare word says more about what the user wants. *Saturation*: the term-frequency factor grows with tf but never passes k1 + 1, so a listing cannot rise to the top by repeating "shoes" ten times; with Lucene's default k1 = 1.2, the second occurrence adds less than the first. *Length normalization*: with the default b = 0.75, a term counts for less in a document longer than average, because a match in a three-word title says more than the same match in a long description.

Worked through for "running shoes": listing 1 has 5 terms, the average here, and scores 0.442 + 0.693 = 1.135. Listing 2 also contains both terms but has 6, so it scores a little less, 1.049. Listing 5 contains `shoe` twice and no `run`; saturation holds its score to 0.902, well below twice the 0.641 that a single occurrence earns in a listing of that length. Production ranking adds further signals, such as a heavier weight for the title field, popularity and freshness, and many systems re-rank the top few hundred BM25 results with a learned model.

## Analyze, look up and rank six listings

Which listings does a query reach, how many postings does it read, and why does each result land where it does? Try the example queries or your own, and switch analyzer steps off to see which matches depend on them.

Search query

running shoes

shoes for hiking

pack

Analyzer steps

Lowercase

Remove stop words

Stem words

#### Query terms after analysis

`run``shoe`

| Term | IDF | Listing × count |
|---|---|---|
| `run` | 0.442 | #1×1 #2×1 #4×1 #6×1 |
| `shoe` | 0.693 | #1×1 #2×1 #5×2 |

#### Ranked by BM25

1. #1 Trail running shoes with a grippy sole1.135run 0.442 + shoe 0.693
2. #2 Running shoe laces, flat, pack of three1.049run 0.408 + shoe 0.641
3. #5 Shoe rack that holds twelve pairs of shoes0.902shoe 0.902
4. #4 Lightweight running jacket0.528run 0.528
5. #6 Socks for running and hiking, pack of five0.442run 0.442

Postings read

7

Listings scored

5 of 6

A substring scan reads

6 rows

WHERE title ILIKE '%running shoes%' matches #1.

Analyzed listings

- #1 Trail running shoes with a grippy sole`trail``run``shoe``grippy``sole`
- #2 Running shoe laces, flat, pack of three`run``shoe``lace``flat``pack``three`
- #3 Waterproof hiking boots for rocky trails`waterproof``hike``boot``rocky``trail`
- #4 Lightweight running jacket`lightweight``run``jacket`
- #5 Shoe rack that holds twelve pairs of shoes`shoe``rack``hold``twelve``pair``shoe`
- #6 Socks for running and hiking, pack of five`sock``run``hike``pack``five`

BM25 uses k1 = 1.2 and b = 0.75, Lucene's defaults. Average listing length: 5.00 terms.

With all three steps on, "running shoes" reads 7 postings and ranks listing 1 first, while the substring scan reads all six rows and matches only listing 1, in no order. Without stemming, `shoes` no longer matches the `shoe` in listing 2, which falls to last place behind the shoe rack. Without lowercasing, the capital R in "Running shoe laces" no longer matches `run`. Keeping stop words makes "for" a query term, which lifts the two listings that contain it. A search for "pack" isolates length normalization: both matching listings contain the word once, and the shorter one ranks first.

## The index is written in immutable segments and refreshed

Inserting into sorted postings lists in place for every new document would be slow, so Lucene writes the index in *segments*. New documents collect in an in-memory buffer, and a *refresh* writes that buffer out as a new, small, immutable segment that searches can see. A search reads every segment and combines the results, and background merges join small segments into larger ones, the same strategy an LSM tree uses for its sorted files. Deleting a document only marks it deleted in its segment; the space comes back when a merge rewrites that segment. An update is a delete followed by a new copy.

This makes search *near real-time*. Elasticsearch refreshes each shard every second by default (every 5 seconds on Elastic's serverless offering), so a product saved now appears in results up to a second later. A shard that has received no search for 30 seconds skips scheduled refreshes until it is searched again. A writer that must see its own change can index with `refresh=wait_for`, which waits for the next scheduled refresh. Forcing a refresh after every write instead creates a tiny segment each time, and those segments cost work at indexing, search and merge time.

The refresh interval is a freshness setting with a price. For a large bulk load, Elastic's guidance is to disable refresh by setting the interval to -1 and to turn it back on when the load finishes; indexes that are searched regularly can raise it to around 30 seconds to reduce refresh work.

## The database stays the source of truth, and the index follows it

In most products the search index is a *derived copy*. Prices, stock and descriptions live in the database, and the index holds one document per product shaped for search: title, description, brand name, category path, price and an in-stock flag. When the database changes, an indexing pipeline rebuilds the affected documents.

Writing the database and then the search engine from the same request (a dual write) loses updates whenever the process stops between the two writes or the search cluster is unavailable. A sturdier pipeline starts from committed changes: a transactional outbox row, or change data capture from the database's log, feeds a queue that indexers consume. That pipeline delivers at least once and can deliver out of order, so each document carries a version, such as the row's update counter, and the index rejects a write older than the version it holds. Elasticsearch supports this with external versioning.

Keep a full rebuild path too. A new analyzer, a changed field mapping or a pipeline bug all require reindexing every document. Build the new index beside the old one, replay the changes that arrived during the build, then point the index alias at the new index so searches move over in one step.

Large indexes are split into shards by document. A query goes to every shard, each shard returns its best matches, and a coordinating node merges them into one ranking. By default each shard computes IDF from its own documents, so scores can drift when shards hold skewed contents; Elasticsearch's `dfs_query_then_fetch` search type collects collection-wide term statistics first, at the cost of an extra round trip.

## When the database is enough, and when a search engine pays off

PostgreSQL has full-text search built in. `to_tsvector` analyzes text into a `tsvector` of stemmed terms, `to_tsquery` and its variants analyze the query, and a GIN index, the preferred index type for text search, maps each term to the rows that contain it: an inverted index inside the database.

SQL

```
ALTER TABLE products  ADD COLUMN search tsvector  GENERATED ALWAYS AS (    to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))  ) STORED;CREATE INDEX products_search ON products USING GIN (search);SELECT id, titleFROM productsWHERE search @@ websearch_to_tsquery('english', 'running shoes')ORDER BY ts_rank(search, websearch_to_tsquery('english', 'running shoes')) DESCLIMIT 20;
```

Full-text search inside PostgreSQL: an analyzed column, a GIN index and a ranked query.

Its ranking functions, `ts_rank` and `ts_rank_cd`, use only each document's own statistics and no collection-wide IDF, so they are not BM25; BM25 in PostgreSQL comes from extensions. For substring and typo-tolerant matching on short fields such as names, the `pg_trgm` extension's trigram indexes can serve `LIKE '%term%'`, which a B-tree cannot. Staying in the database keeps one system to run, makes the index change in the same transaction as the row, and allows joins with the rest of the data. That fits an admin search box, a help center with a few thousand articles, or the first version of product search.

A dedicated engine such as Elasticsearch, OpenSearch or Solr pays for its operating cost when search is a product feature in its own right: BM25 with per-field weights, typo tolerance, synonyms, faceted counts such as "Brand: Nike (120)", autocomplete and highlighted snippets, or query volume and index size that should scale separately from the transactional database. The price is a second cluster to run, a pipeline to keep it fresh, and results that trail the database by the refresh interval plus the pipeline's delay.

What stays true

Queries and documents are analyzed by the same rules, and every term a document produces has a posting for that document.

Ranking quality can vary; these two properties decide whether a relevant document can be found at all. A changed analyzer or a lost indexing event breaks them without any error, which is why analyzer changes need a full reindex and why the pipeline replays from a durable log.

## Search designs that miss results or fall behind

1. Search a large table with `LIKE '%term%'`. The issueEach query reads all 10 million titles, misses "shoe" when the user typed "shoes", and returns matches in no useful order. The fixUse full-text search with an analyzer and an inverted index, or trigram indexes for substring matching on short fields.
2. Change the analyzer without reindexing. The issueNew listings are stemmed and old ones are not, so "running" finds this week's listings and misses the 2 million indexed before the change. The fixBuild a new index with the new analyzer, backfill it, and switch the alias.
3. Write the database and the index from the same request. The issueThe process stops after the price update commits, and the index shows the old price until someone edits the product again. The fixFeed the index from committed changes through an outbox or change data capture, with versioned writes.
4. Force a refresh after every write. The issueA bulk import of 1 million products creates a tiny segment per document, and merging them slows both indexing and search. The fixKeep the default interval, use `refresh=wait_for` where a user must see their own change, and disable refresh during bulk loads.
5. Treat the search index as the source of truth. The issueA shard is lost or a mapping change needs a rebuild, and no complete copy of the documents exists to rebuild from. The fixKeep the database authoritative and make the index reproducible from it.

## Search beside the database

### Related topics

- [Indexes →](https://whitebox.ac/system-design/concepts/indexes)B-tree indexes serve exact and prefix lookups; an inverted index serves words inside text.
- [Storage engines →](https://whitebox.ac/system-design/concepts/storage-engines)Immutable segments and background merges follow the LSM tree's write strategy.
- [Change data capture →](https://whitebox.ac/system-design/concepts/cdc)Committed database changes feed the indexing pipeline, including deletes.
- [Transactional outbox →](https://whitebox.ac/system-design/concepts/transactional-outbox)Publish an index update in the same transaction as the row that changed.
- [Embeddings and vector indexes →](https://whitebox.ac/system-design/concepts/embeddings)Vector search finds documents by meaning; hybrid search combines it with BM25.

## Further reading

- [lucene.apache.org Apache Lucene: BM25Similarity The scoring function, its default k1 and b, and the IDF formula Lucene uses. lucene.apache.org (opens in a new tab)](https://lucene.apache.org/core/10_5_2/core/org/apache/lucene/search/similarities/BM25Similarity.html)
- [doi.org Robertson and Zaragoza: The Probabilistic Relevance Framework: BM25 and Beyond Where BM25 comes from, written by its authors. doi.org (opens in a new tab)](https://doi.org/10.1561/1500000019)
- [elastic.co Elasticsearch: Anatomy of an analyzer Character filters, the tokenizer and token filters. elastic.co (opens in a new tab)](https://www.elastic.co/docs/manage-data/data-store/text-analysis/anatomy-of-an-analyzer)
- [elastic.co Elasticsearch: Near real-time search Segments, refresh and why a new document appears after a short delay. elastic.co (opens in a new tab)](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search)
- [elastic.co Elasticsearch: The refresh parameter When to use wait_for, and why forced refreshes create many small segments. elastic.co (opens in a new tab)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/refresh-parameter)
- [postgresql.org PostgreSQL: Preferred index types for text search GIN and GiST indexes on tsvector columns. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/textsearch-indexes.html)
- [postgresql.org PostgreSQL: pg_trgm Trigram indexes for LIKE, ILIKE and similarity searches. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/pgtrgm.html)
- [tartarus.org Martin Porter: The Porter stemming algorithm The original English stemmer and a pointer to its Snowball successor. tartarus.org (opens in a new tab)](https://tartarus.org/martin/PorterStemmer/)

Read

Previous lesson:Storage engines

Next lesson:Replication

0

## Comments

No comments yet.

Post

## On this page

1. [Inverted indexes](https://whitebox.ac/system-design/concepts/search#concept)
2. [From a scan to an index](https://whitebox.ac/system-design/concepts/search#scan-to-index)
3. [Analysis and terms](https://whitebox.ac/system-design/concepts/search#analysis)
4. [Answering a query](https://whitebox.ac/system-design/concepts/search#query)
5. [Ranking with BM25](https://whitebox.ac/system-design/concepts/search#bm25)
6. [Search the listings](https://whitebox.ac/system-design/concepts/search#lab)
7. [Segments and refresh](https://whitebox.ac/system-design/concepts/search#segments)
8. [Keeping the index fresh](https://whitebox.ac/system-design/concepts/search#pipeline)
9. [Search engine or database](https://whitebox.ac/system-design/concepts/search#engine-or-db)
10. [What stays true](https://whitebox.ac/system-design/concepts/search#invariant)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/search#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/search#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/search#reading)
