"""
logic/knowledge_base.py
Owner: Javeria (Logic / Knowledge Base module)

This file holds:
  1. The facts and rules of the campus knowledge base (DEMONSTRATION DATA).
  2. A small forward-chaining engine that derives new facts from the rules.
  3. The ask() function that answers a query and explains the proof.

How a fact looks:   ("Teaches", "DrKhan", "AI")   means Teaches(DrKhan, AI)
How a rule looks:   {"name": "R3", "if": [("Teaches", "?x", "AI")],
                     "then": ("Instructor", "?x", "AI")}
A word that starts with "?" is a variable (it can match any value).

Answer statuses returned by ask():
  proven         -> the query follows from the facts and rules
  not_proven     -> nothing proves it (open-world: NOT the same as false)
  proven_false   -> the knowledge base explicitly says it is false
  inconsistent   -> the knowledge base contradicts itself
  invalid_query  -> the query text is not written correctly
"""


def get_default_facts():
    """
    Returns the list of given facts (DEMONSTRATION DATA, not official
    university data). Change or extend this list to match your lab rules.
    """
    return [
        ("Teaches", "DrKhan", "AI"),
        ("Student", "Ali"),
        ("Student", "Sara"),
        ("Student", "Hamza"),
        ("Staff", "Bilal"),
        ("Enrolled", "Ali", "AI"),
        ("Completed", "Ali", "ProgrammingFundamentals"),
    ]


def get_default_negative_facts():
    """
    Returns facts that are explicitly FALSE in the knowledge base
    (DEMONSTRATION DATA). Example: Hamza's lab access was removed.
    """
    return [
        ("UsesLab", "Hamza", "Lab1"),
    ]


def get_default_rules():
    """
    Returns the list of if-then rules (DEMONSTRATION DATA).
    R1-R4 follow the FOL diagram of the project handout.
    R5-R9 are extra demo rules so every request category can be tested.
    """
    return [
        {"name": "R1",
         "if": [("Student", "?x"), ("Completed", "?x", "ProgrammingFundamentals")],
         "then": ("Eligible", "?x", "AI")},
        {"name": "R2",
         "if": [("Enrolled", "?x", "AI")],
         "then": ("UsesLab", "?x", "Lab1")},
        {"name": "R3",
         "if": [("Teaches", "?x", "AI")],
         "then": ("Instructor", "?x", "AI")},
        {"name": "R4",
         "if": [("Instructor", "?x", "AI")],
         "then": ("UsesLab", "?x", "Lab1")},
        {"name": "R5",
         "if": [("Student", "?x")],
         "then": ("CampusMember", "?x")},
        {"name": "R6",
         "if": [("Instructor", "?x", "AI")],
         "then": ("CampusMember", "?x")},
        {"name": "R7",
         "if": [("Staff", "?x")],
         "then": ("CampusMember", "?x")},
        {"name": "R8",
         "if": [("CampusMember", "?x")],
         "then": ("CanRequestMaintenance", "?x")},
        {"name": "R9",
         "if": [("Instructor", "?x", "AI")],
         "then": ("Eligible", "?x", "AI")},
    ]


def build_knowledge_base(facts=None, negative_facts=None, rules=None):
    """
    Builds the knowledge base dictionary. If a part is not given,
    the default demo data is used.
    """
    if facts is None:
        facts = get_default_facts()
    if negative_facts is None:
        negative_facts = get_default_negative_facts()
    if rules is None:
        rules = get_default_rules()
    return {
        "facts": set(facts),
        "negative_facts": set(negative_facts),
        "rules": list(rules),
    }


def fact_to_text(fact):
    """
    Converts a fact tuple into readable text.
    Example: ("UsesLab", "Ali", "Lab1") becomes "UsesLab(Ali, Lab1)".
    """
    return fact[0] + "(" + ", ".join(fact[1:]) + ")"


def parse_query(query_text):
    """
    Converts query text such as "UsesLab(DrKhan, Lab1)" into a fact tuple.
    Raises ValueError if the text is not a valid query.
    """
    if not isinstance(query_text, str):
        raise ValueError("Query must be text like UsesLab(DrKhan, Lab1).")

    text = query_text.strip()
    if text == "" or "(" not in text or not text.endswith(")"):
        raise ValueError("Query must look like Predicate(arg1, arg2).")

    predicate, rest = text.split("(", 1)
    predicate = predicate.strip()
    arguments_text = rest[:-1]

    if predicate == "" or "(" in arguments_text or ")" in arguments_text:
        raise ValueError("Query has a wrong bracket or an empty predicate name.")

    arguments = [part.strip() for part in arguments_text.split(",")]
    for argument in arguments:
        if argument == "":
            raise ValueError("Query has an empty argument.")
        if argument.startswith("?"):
            raise ValueError("Variables (?x) are not allowed in a query.")

    return tuple([predicate] + arguments)


def build_name_map(knowledge_base):
    """
    Builds a dictionary that maps lowercase names (no spaces) to the exact
    spelling used in the knowledge base, e.g. "drkhan" -> "DrKhan".
    This lets "ali" or "Dr Khan" match "Ali" and "DrKhan".
    """
    name_map = {}
    all_facts = set(knowledge_base["facts"]) | set(knowledge_base["negative_facts"])
    for rule in knowledge_base["rules"]:
        all_facts.update(rule["if"])
        all_facts.add(rule["then"])
    for fact in all_facts:
        for word in fact:
            if not word.startswith("?"):
                name_map[word.replace(" ", "").lower()] = word
    return name_map


def fix_spelling_of_fact(fact, name_map):
    """
    Replaces every word of the fact with the knowledge-base spelling
    when a match is found. Unknown words stay unchanged.
    """
    fixed_words = []
    for word in fact:
        key = word.replace(" ", "").lower()
        fixed_words.append(name_map.get(key, word))
    return tuple(fixed_words)


def match_pattern(pattern, fact, bindings):
    """
    Tries to match a rule pattern (may contain ?variables) with one fact.
    Returns the updated bindings dictionary, or None if they do not match.
    """
    if len(pattern) != len(fact):
        return None

    new_bindings = dict(bindings)
    for pattern_word, fact_word in zip(pattern, fact):
        if pattern_word.startswith("?"):
            if pattern_word in new_bindings:
                if new_bindings[pattern_word] != fact_word:
                    return None
            else:
                new_bindings[pattern_word] = fact_word
        elif pattern_word != fact_word:
            return None
    return new_bindings


def find_bindings(conditions, facts, bindings):
    """
    Finds every way to satisfy ALL conditions of a rule using the facts.
    Returns a list of bindings dictionaries (empty list = rule cannot fire).
    """
    if len(conditions) == 0:
        return [bindings]

    results = []
    first_condition = conditions[0]
    remaining_conditions = conditions[1:]
    for fact in sorted(facts):
        new_bindings = match_pattern(first_condition, fact, bindings)
        if new_bindings is not None:
            results.extend(find_bindings(remaining_conditions, facts, new_bindings))
    return results


def substitute(pattern, bindings):
    """
    Replaces the ?variables of a pattern by their values.
    Example: ("UsesLab", "?x", "Lab1") with {"?x": "Ali"} -> ("UsesLab", "Ali", "Lab1")
    """
    return tuple(bindings.get(word, word) for word in pattern)


def run_forward_chaining(knowledge_base):
    """
    Applies the rules again and again until no new fact can be derived.
    Returns (all_facts, proofs). proofs[fact] = (rule_name, premises_list)
    for every derived fact, so we can explain how it was proven.
    """
    all_facts = set(knowledge_base["facts"])
    proofs = {}

    something_new = True
    while something_new:
        something_new = False
        for rule in knowledge_base["rules"]:
            all_bindings = find_bindings(rule["if"], all_facts, {})
            for bindings in all_bindings:
                new_fact = substitute(rule["then"], bindings)
                if new_fact not in all_facts:
                    premises = [substitute(cond, bindings) for cond in rule["if"]]
                    all_facts.add(new_fact)
                    proofs[new_fact] = (rule["name"], premises)
                    something_new = True
    return all_facts, proofs


def find_conflicts(knowledge_base, all_facts):
    """
    Returns the list of facts that are both proven/true AND listed as false.
    An empty list means the knowledge base is consistent.
    """
    conflicts = []
    for negative_fact in sorted(knowledge_base["negative_facts"]):
        if negative_fact in all_facts:
            conflicts.append(negative_fact)
    return conflicts


def explain_fact(fact, knowledge_base, proofs, steps, already_explained):
    """
    Adds readable proof steps for 'fact' to the list 'steps'.
    Premises are explained first, so the steps read from start to finish.
    """
    if fact in already_explained:
        return
    already_explained.add(fact)

    if fact in knowledge_base["facts"]:
        steps.append(fact_to_text(fact) + "  [given fact]")
        return

    rule_name, premises = proofs[fact]
    for premise in premises:
        explain_fact(premise, knowledge_base, proofs, steps, already_explained)
    premise_text = " and ".join(fact_to_text(p) for p in premises)
    steps.append(fact_to_text(fact) + "  [by " + rule_name + " from " + premise_text + "]")


def ask(knowledge_base, query_text):
    """
    Answers a query using the knowledge base.
    Returns a dictionary with: query, status, entailed (True/False),
    proof_steps (list of text) and message (one readable sentence).
    """
    # Step 1: read the query text
    try:
        query_fact = parse_query(query_text)
    except ValueError as error:
        return {"query": str(query_text), "status": "invalid_query",
                "entailed": False, "proof_steps": [],
                "message": "Invalid query: " + str(error)}

    name_map = build_name_map(knowledge_base)
    query_fact = fix_spelling_of_fact(query_fact, name_map)
    query_name = fact_to_text(query_fact)

    # Step 2: derive everything the rules allow
    all_facts, proofs = run_forward_chaining(knowledge_base)

    # Step 3: stop if the knowledge base contradicts itself
    conflicts = find_conflicts(knowledge_base, all_facts)
    if len(conflicts) > 0:
        conflict_text = ", ".join(fact_to_text(c) for c in conflicts)
        return {"query": query_name, "status": "inconsistent",
                "entailed": False, "proof_steps": [],
                "message": "Knowledge base is inconsistent: " + conflict_text
                           + " is both true and false."}

    # Step 4: decide the answer
    if query_fact in all_facts:
        steps = []
        explain_fact(query_fact, knowledge_base, proofs, steps, set())
        return {"query": query_name, "status": "proven",
                "entailed": True, "proof_steps": steps,
                "message": query_name + " is proven."}

    if query_fact in knowledge_base["negative_facts"]:
        return {"query": query_name, "status": "proven_false",
                "entailed": False, "proof_steps": [],
                "message": query_name + " is explicitly marked as false."}

    return {"query": query_name, "status": "not_proven",
            "entailed": False, "proof_steps": [],
            "message": query_name + " cannot be proven from the knowledge base."}