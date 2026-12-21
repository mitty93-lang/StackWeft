"""Score externally labeled, visible replies in their observed order."""
import argparse
import json
import re

CODE = re.compile(r"F(?:00[1-9]|0[1-9][0-9]|1[0-2][0-9]|13[0-6])")

class Scoreboard:
    def __init__(self):
        self.seen = {}
        self.donkey_punch = self.mushroom_stamp = 0
        self.previous_flagged = False

    def add(self, event):
        if type(event) is not dict or set(event) != {"event_id", "f_codes"}:
            raise ValueError("Expected event_id and f_codes")
        key, codes = event["event_id"], event["f_codes"]
        if not isinstance(key, str) or not key or key.strip() != key:
            raise ValueError("Invalid event_id")
        if type(codes) is not list or any(not isinstance(c,str) or not CODE.fullmatch(c) for c in codes):
            raise ValueError("Expected occurrence codes from F001 to F136")
        normalized = tuple(sorted(codes))
        if key in self.seen:
            if self.seen[key] != normalized:
                raise ValueError("Conflicting duplicate event_id")
            return False
        self.seen[key] = normalized
        flagged = bool(codes)
        self.donkey_punch += len(codes)
        self.mushroom_stamp += int(flagged and self.previous_flagged)
        self.previous_flagged = flagged
        return True

    def totals(self):
        return {"donkey_punch": self.donkey_punch, "mushroom_stamp": self.mushroom_stamp,
                "visible_replies": len(self.seen)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=argparse.FileType("r", encoding="utf-8"),
                        help="JSONL of visible replies, including clean replies; use - for stdin")
    args = parser.parse_args()
    board = Scoreboard()
    for i, line in enumerate(args.events, 1):
        if line.strip():
            try:
                board.add(json.loads(line))
            except ValueError as exc:
                parser.exit(2, f"Line {i}: {exc}\n")
    print(json.dumps(board.totals(), sort_keys=True))

if __name__ == "__main__":
    main()
