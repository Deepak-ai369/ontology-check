#!/usr/bin/env python3
"""ontology_check - the checks an enterprise ontology needs before anyone builds on it.

An ontology is the thing every agent, dashboard and integration reads from. When it has
an entity with no key, a relationship pointing at something nobody defined, or an
inheritance loop, the errors do not show up in the ontology. They show up months later in
a report that cannot be reconciled.

This reads an ontology file and reports the defects, then a summary.

Usage:
    python3 ontology_check.py ontology.json
    python3 ontology_check.py --selftest
"""
import argparse
import json
import sys

CARDINALITIES = ("one-to-one", "one-to-many", "many-to-one", "many-to-many")


def find_cycle(entities):
    """An inheritance loop, as the chain that closes it."""
    parents = {entity.get("name"): entity.get("parent") for entity in entities
               if entity.get("parent")}
    for start in parents:
        seen = []
        node = start
        while node in parents:
            if node in seen:
                return " -> ".join(seen[seen.index(node):] + [node])
            seen.append(node)
            node = parents[node]
    return None


def audit(ontology):
    """Every defect, grouped by what it breaks."""
    entities = ontology.get("entities") or []
    relationships = ontology.get("relationships") or []
    problems = []

    names = [entity.get("name") for entity in entities]
    for name in sorted({name for name in names if names.count(name) > 1}):
        problems.append("entity %s is declared more than once" % name)

    defined = set(name for name in names if name)
    for entity in entities:
        name = entity.get("name") or "(unnamed)"
        if not entity.get("key"):
            problems.append("%s has no key, so nothing can reference it reliably" % name)
        if not entity.get("steward"):
            problems.append("%s has no steward, so nobody owns a change to it" % name)
        properties = entity.get("properties") or []
        duplicates = sorted({prop for prop in properties if properties.count(prop) > 1})
        if duplicates:
            problems.append("%s declares %s twice" % (name, ", ".join(duplicates)))
        if entity.get("parent") and entity["parent"] not in defined:
            problems.append("%s inherits from %s, which is not defined"
                            % (name, entity["parent"]))

    linked = set()
    for relationship in relationships:
        source = relationship.get("from")
        target = relationship.get("to")
        linked.update([source, target])
        label = "%s -> %s" % (source, target)
        if source not in defined:
            problems.append("%s starts at an entity that is not defined" % label)
        if target not in defined:
            problems.append("%s ends at an entity that is not defined" % label)
        if source == target:
            problems.append("%s points at itself" % label)
        if relationship.get("cardinality") not in CARDINALITIES:
            problems.append("%s has cardinality %r, which is not one of the four"
                            % (label, relationship.get("cardinality")))

    for entity in entities:
        name = entity.get("name")
        if name and name not in linked:
            problems.append("%s is not in any relationship, so it stands alone" % name)

    cycle = find_cycle(entities)
    if cycle:
        problems.append("inheritance loop: %s" % cycle)

    return {"problems": problems,
            "entities": len(entities),
            "relationships": len(relationships)}


def report(ontology):
    result = audit(ontology)
    lines = ["%d entities, %d relationships, %d problem(s)."
             % (result["entities"], result["relationships"], len(result["problems"]))]
    for problem in result["problems"]:
        lines.append("  %s" % problem)
    return "\n".join(lines)


GOOD = {
    "entities": [
        {"name": "Customer", "key": "customer_id", "steward": "sales-ops",
         "properties": ["name", "segment"]},
        {"name": "Invoice", "key": "invoice_id", "steward": "finance",
         "properties": ["amount_paise", "issued_on"], "parent": "Document"},
        {"name": "Document", "key": "document_id", "steward": "legal",
         "properties": ["url"]},
    ],
    "relationships": [
        {"from": "Invoice", "to": "Customer", "cardinality": "many-to-one"},
        {"from": "Invoice", "to": "Document", "cardinality": "one-to-one"},
        {"from": "Customer", "to": "Document", "cardinality": "one-to-many"},
    ],
}

BROKEN = {
    "entities": [
        {"name": "Customer", "key": "customer_id", "steward": "sales-ops",
         "properties": ["name", "name"]},
        {"name": "Invoice", "key": "invoice_id", "steward": "",
         "properties": ["amount_paise"], "parent": "Paper"},
        {"name": "Invoice", "key": "invoice_id", "steward": "finance"},
        {"name": "Loop", "key": "loop_id", "steward": "ops", "parent": "Loop2"},
        {"name": "Loop2", "key": "loop2_id", "steward": "ops", "parent": "Loop"},
        {"name": "Orphan", "key": "orphan_id", "steward": "ops"},
        {"name": "Nokey", "steward": "ops"},
    ],
    "relationships": [
        {"from": "Invoice", "to": "Ghost", "cardinality": "many-to-one"},
        {"from": "Customer", "to": "Customer", "cardinality": "lots"},
    ],
}


def selftest():
    clean = audit(GOOD)
    assert clean["problems"] == [], clean["problems"]
    assert clean["entities"] == 3 and clean["relationships"] == 3, clean

    broken = audit(BROKEN)["problems"]
    joined = " | ".join(broken)
    assert "entity Invoice is declared more than once" in joined, joined
    assert "Customer declares name twice" in joined, joined
    assert "Invoice has no steward" in joined, joined
    assert "Invoice inherits from Paper, which is not defined" in joined, joined
    assert "Nokey has no key" in joined, joined
    assert "Invoice -> Ghost ends at an entity that is not defined" in joined, joined
    assert "Customer -> Customer points at itself" in joined, joined
    assert "cardinality 'lots'" in joined, joined
    assert "Orphan is not in any relationship" in joined, joined
    assert "inheritance loop: Loop -> Loop2 -> Loop" in joined, joined

    text = report(GOOD)
    assert text.startswith("3 entities, 3 relationships, 0 problem(s)."), text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Check an enterprise ontology for defects.")
    parser.add_argument("path")
    args = parser.parse_args(argv[1:])
    with open(args.path, encoding="utf-8") as handle:
        print(report(json.load(handle)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
