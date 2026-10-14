# Setup guide

Get the project running on your computer. Needs Python 3.11 or newer and the **Python** and **Jupyter** extensions in VS Code.

## 1. Clone the repo

In VS Code: **Ctrl+Shift+P** (**Cmd+Shift+P** on Mac) → **Git: Clone** → paste the HTTPS link from the green **Code** button on GitHub.

## 2. Create the Python environment

Open a terminal in VS Code (**Terminal** → **New Terminal**) and run:

|         | Windows                  | Mac / Linux                 |
| ------- | ------------------------ | --------------------------- |
| Create  | `python -m venv .venv`   | `python3 -m venv .venv`     |
| Turn on | `.venv\Scripts\activate` | `source .venv/bin/activate` |

You should now see `(.venv)` at the start of the terminal line.

Then: **Ctrl+Shift+P** → **Python: Select Interpreter** → pick the one with `.venv`.

> **Windows:** if activating gives a "running scripts is disabled" error, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.
>
> **Linux:** if creating fails with a `venv` error, run `sudo apt install python3-venv` first.

## 3. Install the packages

```
pip install -r requirements.txt
```

## 4. Secret code (coming soon)

Maria shares the Sensor Logger secret code privately. It goes in a `.env` file, never in Git. Details follow when the sync script is ready.

## Every time you work

```
git pull
```

Check `(.venv)` is showing in the terminal. If not, turn it on (step 2).

If `requirements.txt` changed after pulling, run `pip install -r requirements.txt` again.

## Rules

- **Never edit raw data.** All cleaning happens in code.
- **Never commit anything from `data/` or `.venv/`.** If you see those in Source Control, stop
