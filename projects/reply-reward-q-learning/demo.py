"""Run a synthetic feedback loop and print its strategy scorecard."""
from pathlib import Path
from tempfile import TemporaryDirectory
from reward_policy import Policy

def display():
    with TemporaryDirectory() as d:
        p = Policy(Path(d) / "demo.sqlite")
        state = "learning"
        cookies = penalties = 0
        try:
            for i in range(1, 5):
                action = p.choose(state)
                outcome = "success" if action == "example" else "failure"
                event = dict(id=f"{i:032x}", state=state, action=action,
                             outcome=outcome, next_state=None, terminal=True)
                result = p.learn(event)
                if outcome == "success":
                    cookies += 1
                else:
                    penalties += 1
                label = "COOKIE +1" if result["reward"] > 0 else "PENI EATEN -1"
                print(f"{i}. {action:7s} -> {label:10s} | Q={result['q']:+.3f} | next: {p.choose(state)}")
            print(f"Cookie jar: {cookies} | Peni eaten: {penalties} | Preferred action: {p.choose(state)}")
        finally:
            p.close()

if __name__ == "__main__":
    display()
