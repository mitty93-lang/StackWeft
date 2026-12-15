# DeskPhrase v0.1.0

Use typed phrases to read the clock, find today's date, or save a bounded one-shot timer in a local queue. A trained intent model proposes a route, but independent syntax and timer bounds control accepted actions. Preview is the default. The queue stores only timer ID, duration, due date and cancellation state, never the original phrase.

    python deskphrase.py route verified-run/weights.json 'what time is it'
    python deskphrase.py route verified-run/weights.json 'set a timer for four minutes'
    python deskphrase.py route verified-run/weights.json 'set a timer for four minutes' --apply timers.sqlite
    python deskphrase.py list timers.sqlite
    python deskphrase.py cancel timers.sqlite <timer-id>

Requires Python 3.10 or newer and no packages. The local grammar supports current date/time in the supplied offset (UTC by default), and explicit whole seconds, minutes or hours up to 24 hours. The tool records due times; it does not deliver background notifications. Supply a fixed offset-bearing timestamp with --now to replay a plan. Unsupported requests exit 1 without writing a store. Invalid input or corrupted storage exits 2. Cancel changes only the requested timer ID. Reapply an identical duration at the same fixed instant for the same ID and one persisted event.

StackWeft SW-30-03, [Home Assistant Assist](https://www.home-assistant.io/voice_control/) SWO-0496, narrow local phrase classification/action subset. No microphone, appliance control, messages, external schedules or full Assist compatibility.

[Model card](MODEL-CARD.md) · [Data and reproduction](PROVENANCE.md)
