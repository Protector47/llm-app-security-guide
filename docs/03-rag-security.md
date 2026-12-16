# RAG security

Controls: LLM-10 to LLM-16.

Most RAG incidents I have seen were not clever. They were a vector index that ignored document permissions. Fix authorization first, then worry about poisoning.

## Retrieval authorization

The retriever must return only chunks the caller could open in the source system (LLM-10). That means:

1. At ingestion, copy the source document's tenant and ACL (users and groups) onto every chunk.
2. At query time, filter by tenant and ACL inside the vector store query.
3. After results return, check again in code. Drop any chunk with missing tenant or ACL. Fail closed.
4. Never ask the model to "only use documents the user can see".

Step 3 looks redundant. It is there because step 2 is a query string that someone will eventually get wrong.

```python
from llmguardref.retrieval import Principal, filter_chunks

principal = Principal(user_id=session.user_id, tenant_id=session.tenant_id,
                      groups=frozenset(session.groups))
result = filter_chunks(principal, candidates, limit=8)
for chunk_id, reason in result.dropped:
    log.info("retrieval_drop", chunk_id=chunk_id, reason=reason)
```

Log drops. A steady stream of "other tenant" drops means the query side filter is broken.

## Tenant isolation in the store

Prefer one namespace, collection, or index per tenant, chosen from the authenticated session (LLM-11). If you must share an index, put every query behind one wrapper that adds the tenant filter, and block direct client use with a lint rule or code owner review. The tenant must never come from a request parameter.

## Keeping ACLs in sync

Permissions change in the source system and the index does not hear about it (LLM-12). Set an SLA for propagation, for example 15 minutes for ACL changes and deletions. Use change feeds or webhooks where the source has them and a nightly full reconciliation either way. Publish lag as a metric and alert on it.

Test it: unshare a seeded document from a test user and time how long until retrieval stops returning it.

## Who can write to your sources

Every ingestion source has a write population (LLM-13). A public website crawl: the internet. A company wiki: every employee and every compromised employee account. A ticketing system: customers. Chunks from these sources are untrusted and carry a trust label into the prompt wrapper.

For answers where being wrong is costly (security policy, HR policy, prices, legal), restrict retrieval to sources with a small, known write population.

## Ingestion hygiene

At ingestion (LLM-14):

- Extract visible text only. Drop scripts, styles, `display:none` and `hidden` elements, HTML comments, and office document comments unless you need them.
- Drop document metadata fields you do not retrieve on.
- Strip control and invisible characters (see LLM-09).
- Store a content hash and a pointer to the original. Incident responders need to see exactly what was indexed.

This does not stop a visible malicious paragraph. It stops the content a human reviewer would never notice.

## Citations

Return source references with every answer and log chunk IDs per response (LLM-15). Citations let users spot answers built on the wrong document. Chunk ID logs let you find every conversation that used a poisoned document (see LLM-54). Citation links go to the source system, which authorizes the click.

## Embeddings are data

Embeddings can be partially inverted back to text. Classify the vector store at the level of its most sensitive source and apply the same encryption, region, retention, and access rules (LLM-16). Delete vectors when the source document is deleted. Only the retrieval service identity should have read access.

## Checklist

- [ ] Chunks carry tenant, ACL, trust label, source hash
- [ ] Query side filter plus code side `filter_chunks` with fail closed behavior
- [ ] Tenant from session only
- [ ] ACL sync SLA, metric, and alert
- [ ] Ingestion source inventory with write populations
- [ ] Citations returned, chunk IDs logged
- [ ] Vector store classified and access restricted
