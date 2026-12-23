# switchboard

Text in, action out. Apps will register the actions they support, and switchboard
will turn a sentence into one of them. An optional "planner" pack will add tasks
and reminders.

**Status:** skeleton. Only the result format exists; there is no parsing yet.

## Result format

`ActionResult` is a typed [pydantic](https://docs.pydantic.dev) model.

| Field | Type | Meaning |
|---|---|---|
| `action` | string | Which action to run, e.g. `add_task` |
| `title` | string | What it is about |
| `due_at` | datetime with timezone, or null | When it is due |
| `has_time` | bool | False when only a date was given |
| `reminder_offsets_min` | list of integers | Minutes before `due_at` to remind |
| `duration_min` | integer or null | How long it takes |
| `confidence` | number from 0 to 1 | How sure the parser is |
| `raw_text` | string | The original sentence |

## Develop

Needs Python 3.12 or newer, in a virtual environment.

```
python -m pip install -e ".[dev]"
python -m pytest
```

## Licence

MIT
