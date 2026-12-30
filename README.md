# ontology_check

The checks an enterprise ontology needs before anyone builds on it.

An ontology is what every agent, dashboard and integration reads from. When it has an
entity with no key, a relationship pointing at something nobody defined, or an
inheritance loop, the errors do not show up in the ontology. They show up months later in
a report that cannot be reconciled, and by then the loop is load bearing.

## Run it

```bash
python3 ontology_check.py ontology.json
python3 ontology_check.py --selftest
```

Input shape:

```json
{"entities": [{"name": "Invoice", "key": "invoice_id", "steward": "finance",
               "properties": ["amount_paise"], "parent": "Document"}],
 "relationships": [{"from": "Invoice", "to": "Customer", "cardinality": "many-to-one"}]}
```

## What it flags

- an entity declared more than once
- an entity with no key, so nothing can reference it reliably
- an entity with no steward, so nobody owns a change to it
- a property declared twice on the same entity
- an entity inheriting from one that is not defined
- a relationship that starts or ends at an undefined entity
- a relationship that points at itself
- a cardinality that is not one of the four
- an entity in no relationship at all, standing alone
- an inheritance loop, printed as the chain that closes it

## Limits

It checks structure, not meaning: it cannot tell you that "Customer" and "Client" are the
same thing, or that a cardinality is wrong for the business. It reads a JSON description
of the ontology rather than a live graph database, so it belongs in the pipeline that
publishes the ontology, not in a query.

Python 3 standard library only.

Deepak Adhikari - https://deepak-ai369.github.io
