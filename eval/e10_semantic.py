"""E10: preregistered deterministic semantic-channel fixtures, not model rewrites."""
import random

import common as C
from semantic import semantic_facts, semantic_decode, symbols


def run():
    rng = random.Random(824)
    key = bytes(range(32))
    books = [semantic_facts(key, f'holdout-{i}') for i in range(24)]
    neutral = [text for _, text in C.corpus()[:4]]
    hits, false_matches, neutral_matches = {}, 0, 0
    for kind in ('verbatim', 'four erasures', 'two errors', 'reordered format and one error and one erasure'):
        hits[kind] = 0
        for i, book in enumerate(books):
            facts = list(book)
            wrong = next(b for b in books if all(a != c for a, c in zip(book, b)))
            if kind == 'four erasures':
                facts = facts[::2]
            elif kind == 'two errors':
                facts[2], facts[5] = wrong[2], wrong[5]
            elif kind != 'verbatim':
                facts[3] = wrong[3]
                facts.pop(4)
                facts = [f.replace('The ', 'Recorded: the ').replace('before', '→').replace('VGX-', 'VGX ') for f in facts]
                rng.shuffle(facts)
            obs = symbols(' '.join(facts))
            hits[kind] += semantic_decode(obs, [book])['matched']
            false_matches += sum(semantic_decode(obs, [b])['matched'] for j, b in enumerate(books) if j != i)
    neutral_matches = sum(semantic_decode(symbols(text), [book])['matched'] for text in neutral for book in books)
    passed = all(v == 24 for v in hits.values()) and not (false_matches or neutral_matches)
    return C.result('E10', 'Semantic decoder', '24/24 in each deterministic row; no off-diagonal or neutral matches',
                    ', '.join(f'{k} {v}/24' for k,v in hits.items()), passed,
                    'Fixed synthetic codewords and bundled unrelated prose; not a population error estimate.',
                    hits=hits, trials_each=24, off_diagonal=({'matches': false_matches, 'checks': 24*23*len(hits)}),
                    neutral={'matches': neutral_matches, 'checks': 24*len(neutral)})
