"""Deterministic v7 lexical retrieval; standard library only, also run in Docker.

The container reads this module as trusted source. Never import repository code.
BM25 is a bounded ranking heuristic, not proof that a snippet explains an issue.
"""

from collections import Counter
import hashlib
import math
import re


_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_COMMON = set("the and for that this with from when then have should would could "
              "there their python pytest test tests code file line error exception "
              "traceback return result expected actual self none true false import "
              "assert def class pass raise using issue report bug please thanks "
              "does not was are can will also into some after before installed "
              "version packages site users session platform collected".split())


def tokens(text):
    # Keep whole identifiers as well as snake_case / camelCase components.
    result = []
    for word in _TOKEN.findall(text):
        split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", word)
        parts = [word.lower().strip("_")] + split.lower().split("_")
        result.extend(dict.fromkeys(part for part in parts if 3 <= len(part) <= 40
                                    and part not in _COMMON))
    return result


def query_terms(statement):
    """Use the whole bounded public report, prioritizing explicit code identifiers."""
    counts = Counter(tokens(statement))
    explicit = Counter()
    for code in re.findall(r"`([^`\n]{1,200})`", statement):
        explicit.update(tokens(code))
    # Dunders, qualified/snake-case names, and long CLI flags survive prose.
    for word in re.findall(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b|__\w+__|--[a-z][a-z0-9-]+", statement):
        explicit.update(tokens(word))
    lead = set(tokens(statement[:2000]))
    ranked = sorted(counts, key=lambda term: (
        -(4 * min(explicit[term], 3) + min(counts[term], 3) + (term in lead)),
        term))
    return ranked[:24]


def query_symbols(statement):
    """Prefer explicit identifier references over surrounding report prose."""
    symbols = []
    for value in re.findall(r"`([^`\n]{1,200})`", statement):
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{2,39}", value):
            symbol = value.lower().strip("_")
            if 3 <= len(symbol) <= 40 and symbol not in _COMMON and symbol not in symbols:
                symbols.append(symbol)
    return symbols[:8]


def is_test(path):
    return path.startswith(("tests/", "testing/", "test_")) or "/test_" in path


def _snippet(source, terms, weights, options):
    lines = source.splitlines()
    if not lines:
        return ""
    scores = []
    for line in lines:
        present = set(tokens(line))
        score = sum(weights[term] for term in terms if term in present)
        score += 8 * sum(option in line for option in options)
        if line.lstrip().startswith(("import ", "from ")):
            score *= .2
        scores.append(score)
    # Anchor on actual matching evidence; a window's leading filler must not
    # consume the byte budget before the matching line is reached.
    center = max(range(len(lines)), key=lambda i: (
        scores[i], sum(scores[max(0, i-4):i+21]), -i))
    start = center
    preceding_bytes = 0
    for index in range(center - 1, max(-1, center - 5), -1):
        preceding_bytes += len(f"{index + 1}: {lines[index]}\n".encode("utf-8"))
        if preceding_bytes > 500:
            break
        start = index
    selected = []
    size = 0
    for index in range(start, min(len(lines), start + 25)):
        numbered = f"{index + 1}: {lines[index]}"
        remaining = 1800 - size - bool(selected)
        encoded = numbered.encode("utf-8")
        if len(encoded) > remaining:
            if index <= center and remaining > 40:
                marker = " ... [line truncated]"
                numbered = encoded[:remaining - len(marker)].decode("utf-8", "ignore") + marker
                selected.append(numbered)
            break
        selected.append(numbered)
        size += len(encoded) + (len(selected) > 1)
    return "\n".join(selected)


def rank_context(blobs, terms, hints, options, symbols=()):
    """Rank an exact-commit corpus, returning <=2 source files and <=1 test.

    Corpus limits are checked by the container before this pure function runs.
    No patch, fixed revision, generated candidate, or model query is used.
    """
    documents = {path: Counter(tokens(blob.decode("utf-8", "replace")))
                 for path, blob in sorted(blobs.items())}
    count = len(documents)
    if not count:
        return []
    lengths = {path: sum(doc.values()) for path, doc in documents.items()}
    average = sum(lengths.values()) / count or 1
    weights = {term: math.log1p((count - sum(term in doc for doc in documents.values()) + .5)
                               / (sum(term in doc for doc in documents.values()) + .5))
               for term in terms}
    # Explicit identifiers are strong issue-side evidence, without needing
    # an LLM localization call or any fixed-revision information.
    for term in weights:
        if term in symbols:
            weights[term] *= 4
    scores = {}
    for path, doc in documents.items():
        length = lengths[path]
        score = sum(weights[term] * doc[term] * 2.2
                    / (doc[term] + 1.2 * (.25 + .75 * length / average))
                    for term in terms if doc[term])
        score += 40 * sum(path.lower().endswith(hint.lower()) for hint in hints)
        path_terms = set(tokens(path))
        score += 2 * sum(weights[term] for term in terms if term in path_terms)
        source = blobs[path].decode("utf-8", "replace")
        score += 8 * sum(option in source for option in options)
        score += 6 * sum(bool(re.search(
            r"^\s*(?:async\s+)?(?:def|class)\s+_*" + re.escape(symbol) + r"_*\s*[( :]",
            source, flags=re.MULTILINE | re.IGNORECASE)) for symbol in symbols)
        scores[path] = score
    ranked = sorted((path for path in documents if scores[path] > 0),
                    key=lambda path: (-scores[path], path))
    selected = [path for path in ranked if not is_test(path)][:2]
    selected += [path for path in ranked if is_test(path)][:1]
    return [{"path": path, "blob_sha256": hashlib.sha256(blobs[path]).hexdigest(),
             "snippet": _snippet(blobs[path].decode("utf-8", "replace"), terms, weights, options)}
            for path in selected]
