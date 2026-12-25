# switchboard

Text in, action out. Apps register the actions they support, and switchboard turns
a sentence into one of them. The optional `planner` pack adds tasks and reminders.

```python
from datetime import datetime
from zoneinfo import ZoneInfo

from switchboard import Switchboard, planner

board = Switchboard()
planner.register(board)

now = datetime.now(ZoneInfo("Asia/Kolkata"))
result = board.handle("dbms lab tomorrow 4 pm, remind me 30 min before", now)
print(result.title, result.due_at, result.reminder_offsets_min)
```

You pass in the current time, with its timezone, so the same input always gives the
same answer. On Windows, `ZoneInfo` needs the `tzdata` package.

## Add your own action

A parser is a function that takes the text and the current time. It returns an
`ActionResult`, or `None` if the text is not for it. Register it with
`board.register("my_action", my_parser)`. The most confident answer wins.

## Result format

`ActionResult` is a typed [pydantic](https://docs.pydantic.dev) model.

| Field | Type | Meaning |
|---|---|---|
| `action` | string | Which action to run, e.g. `add_task` |
| `title` | string | What it is about |
| `due_at` | datetime with timezone, or null | When it is due. The planner returns UTC |
| `has_time` | bool | False when only a date was given |
| `reminder_offsets_min` | list of integers | Minutes before `due_at` to remind. 0 means at that moment |
| `no_reminder` | bool | True when the sentence says not to remind, like "don't remind me" |
| `duration_min` | integer or null | How long it takes |
| `repeat_days` | list of integers | Weekdays it repeats on, 0 is Monday and 6 is Sunday. Empty when it doesn't repeat. `due_at` is the first time |
| `confidence` | number from 0 to 1 | How sure the parser is |
| `raw_text` | string | The original sentence |

When `has_time` is false, `due_at` is midnight at the start of that day in the
caller's timezone, converted to UTC. Convert it back before showing the date: 8 January
in India is stored as 7 January 18:30 UTC.

## What the planner understands

| Kind | Examples |
|---|---|
| Days | `today`, `tomorrow`, `friday`, `next monday`, `25 dec`, `25/12`, `5-1-2027`, `on the 5th`, `in 3 days` |
| Times | `4 pm`, `16:30`, `at 4`, `noon`, `half past 7`, `in 20 minutes`, `in 30 seconds` |
| Reminders | `remind me 30 min before`, `at least half an hour before`, `with a 10 min reminder` |
| Timers | `set a timer for 10 minutes`, `5 min timer for pasta`, `set an alarm for 6 am` |
| Length | `for 2 hours`, `2 to 4 pm`, `from 9:30 to 11 am` |
| Repeats | `every monday`, `every mon, wed and fri`, `every mon wed fri`, `mondays`, `daily`, `every morning`, `on weekdays`, `every weekend` |

Confidence is 0.95 when nothing was guessed, and drops with each guess. These count
as guesses:

- **No am or pm.** `at 4` means the next 4 o'clock between 07:00 and 22:00.
- **`next friday`.** It means the Friday of next week, but people disagree.
- **More than one day without `every`.** `gym mon wed fri` repeats every week.
- **`midnight`.** It means the end of that day.
- **A reminder with no time to count back from.** The reminder is kept, and
  `has_time` is false so the app can ask for a time.
- **A time that has already passed**, or words it could not use.

For a range, `due_at` is the start and `duration_min` the time until the end.

Numeric dates are day first. Other repeats (`every month`, `every 2 weeks`) are not
supported; they come back with a lower confidence.

## Develop

Needs Python 3.12 or newer, in a virtual environment.

```
python -m pip install -e ".[dev]"
python -m pytest
```

## Licence

MIT
