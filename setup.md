# Setup guide

Get the project running on your computer. Needs Python 3.11 or newer and the **Python** and **Jupyter** extensions in VS Code.

## 1. Clone the repo

In VS Code: **Ctrl+Shift+P** (**Cmd+Shift+P** on Mac) → **Git: Clone** → paste the HTTPS link from the green **Code** button on GitHub.

## 2. Create the Python environment

Open a terminal in VS Code and run:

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

## 4. Get the data

Create a file called `.env` in the repo folder with the study ID and secret code (Maria shares them privately):

```
SENSOR_LOGGER_STUDY_ID=study-id
SENSOR_LOGGER_SECRET=secret-code

# Only MAC adds this. the path should be whatever path you have to the raw folder:
RAW_DATA_DIR=/Users/name/Library/CloudStorage/OneDrive-ITU/jym-rp-bike-road-data/raw
```

Check that `.env` is greyed out in VS Code and does **not** show in Source Control. Then download the data:

```
python src/sync.py
```

Zips land in `data/raw`, with `recordings.csv` listing each recording's original name. Running it again only fetches new recordings.

## Every time you work

```
git pull
python src/sync.py
```

Check `(.venv)` is showing in the terminal. If not, turn it on (step 2).

If `requirements.txt` changed after pulling, run `pip install -r requirements.txt` again.

## Rules

- **Never edit raw data.** All cleaning happens in code.
- **Never commit anything from `data/` or `.venv/`.** If you see those in Source Control, stop and ask.
