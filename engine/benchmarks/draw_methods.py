"""Experimental front-face draw classifiers. No runtime scoring dependencies."""

import math
import re
from collections import Counter

from app.card_intel.signals import extract_profile


def baseline(card):
    return any(
        s.channel == "draw" and s.direction == "provides" for s in extract_profile(card).signals
    )


def clean(text):
    return re.sub(r'\([^()]*\)|"[^"]*"', "", text.lower().replace("’", "'"))


def grammar(text):
    """Return a possible recipient, an exclusion or an abstention."""
    uncertain = False
    excluded = False
    for line in clean(text).splitlines():
        # Require a draw instruction after the subject, outside the trigger condition.
        for clause in re.split(r"\.\s+|; ", line):
            if not re.search(r"\bdraws?\b", clause):
                continue
            if re.search(r"\bwould draw\b|\bcan't draw\b|\binstead\b", clause):
                excluded = True
                continue
            body = re.sub(r"^(?:when(?:ever)?|at the beginning of|if) [^,]*,\s*", "", clause)
            if re.search(r"\btarget player draws?\b", body):
                return "target_player"
            if re.search(r"\beach player (?:[^.;]*?then )?draws\b", body):
                return "each_player"
            if "each player's draw step" in clause and re.search(r"\bthat player .*?draws\b", body):
                return "active_player"
            if re.search(r"(?:^|[:,•] |\bthen )(?:you (?:may )?)?draw (?!step\b)", body):
                return "controller"
            if re.search(r"\b(?:an|each|target) opponent draws\b", body):
                excluded = True
            else:
                uncertain = True
    if uncertain or re.search(r"\b(?:cycling|conniv\w*|loot)\b", text.lower()):
        return None
    return "excluded" if excluded else "absent"


def features(text):
    words = re.findall(r"[a-z']+|[:,.]", text.lower())
    return Counter(words + [a + " " + b for a, b in zip(words, words[1:], strict=False)])


class DrawNB:
    """Laplace-smoothed multinomial naive Bayes. No external model or network."""

    def __init__(self, examples):
        counts = {False: Counter(), True: Counter()}
        classes = Counter()
        for text, value in examples:
            classes[value] += 1
            counts[value].update(features(text))
        if not all(classes[k] for k in counts):
            raise ValueError("Both classes required")
        vocab = counts[False].keys() | counts[True].keys()
        self.prior = math.log(classes[True] / classes[False])
        norm = {k: counts[k].total() + len(vocab) for k in counts}
        self.weights = {
            term: math.log((counts[True][term] + 1) / norm[True])
            - math.log((counts[False][term] + 1) / norm[False])
            for term in vocab
        }

    def predict(self, text):
        return self.prior + sum(n * self.weights.get(t, 0) for t, n in features(text).items()) >= 0


def classify(card, text, model):
    recipient = grammar(text)
    rule = None if recipient is None else recipient not in {"excluded", "absent"}
    ml = model.predict(text)
    return dict(baseline=baseline(card), grammar=rule, ml=ml, hybrid=ml if rule is None else rule)
