"""Two disagreeing witnesses. Reproduce with Python 3.9+ (standard library)."""
from collections import Counter
from random import Random


def schedule(seed):
    """Balanced probe deck. Only the scorer sees the correct door."""
    deck = []
    for shift in ("day", "night"):
        for door_a in (0, 1):
            for trial in range(8):
                reports = (door_a, 1 - door_a)
                usual_witness = 0 if shift == "day" else 1
                correct_witness = usual_witness if trial < 6 else 1 - usual_witness
                deck.append((shift, reports, reports[correct_witness]))
    Random(seed).shuffle(deck)
    return deck


def verified_history(deck, audited_shifts):
    return [(s, reports, truth) for s, reports, truth in deck if s in audited_shifts]


def row(history):
    return tuple(sum(reports[w] == truth for _, reports, truth in history) for w in (0, 1))


def build_table(history):
    return {s: row([event for event in history if event[0] == s]) for s in ("day", "night")}


def decide(votes, reports):
    # Tie always selects witness A, equally often pointing to either door.
    return reports[int(votes[1] > votes[0])]


def score(label, probes, predictions):
    assert len(predictions) == len(probes)
    hits = Counter()
    totals = Counter()
    for (shift, _, truth), choice in zip(probes, predictions):
        hits[shift] += choice == truth
        totals[shift] += 1
    print(f"{label:24} day={hits['day']}/{totals['day']} night={hits['night']}/{totals['night']}"
          f" total={sum(hits.values())}/{len(probes)}")


def choices(table, deck):
    return [decide(table[s], reports) for s, reports, _ in deck]


def main():
    train, probe = schedule(1130), schedule(1201)
    history = verified_history(train, {"day", "night"})
    table = build_table(history)
    print("Verified correct reports by shift, columns A/B:", table)
    selected = choices(table, probe)
    score("stored table", probe, selected)
    recomputed = [decide(row([e for e in history if e[0] == s]), r) for s, r, _ in probe]
    assert recomputed == selected
    score("regroup full history", probe, recomputed)
    print("Identical door choices, table vs full history:", len(selected))
    score("pool both shifts", probe, [decide(row(history), r) for _, r, _ in probe])
    score("swap stored rows", probe, choices({"day": table["night"], "night": table["day"]}, probe))

    print("\nAfter training: two worlds, same reports. Only day is verified for the traveler.")
    current = schedule(1202)
    changed = [(s, r, 1 - truth if s == "night" else truth) for s, r, truth in current]
    def visible_transcript(deck, predictions):
        return [(s, r, p, truth if s == "day" else None)
                for (s, r, truth), p in zip(deck, predictions)]

    def play(deck):
        # Choose first; append only if independently verified, after the choice.
        past = list(history)
        predictions = []
        for shift, reports, truth in deck:
            predictions.append(decide(build_table(past)[shift], reports))
            if shift == "day":
                past.append((shift, reports, truth))
        return predictions

    first, second = play(current), play(changed)
    assert visible_transcript(current, first) == visible_transcript(changed, second)
    print("Identical visible rounds (shift, reports, choice, available verification):", len(current))
    score("unchanged world", current, first)
    score("night reversed", changed, second)


if __name__ == "__main__":
    main()
