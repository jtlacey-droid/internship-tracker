# Internship Tracker

A desktop application for organizing internship applications. It helps students keep track of companies, interviews, offers and follow-up dates in one place.

## Features

- Add, edit, search, filter and delete internship applications.
- Track applications across five statuses.
- View due follow-ups and reschedule them.
- See live dashboard totals, application-status charts, monthly trends and progress toward an adjustable application goal.
- Export applications to CSV for use in Excel.
- Save records locally using SQLite.

## Getting started

Requires Python 3.10+ with Tkinter (included in the standard Windows Python installation). No third-party Python packages are required.

Download or clone the repository, open the folder in PyCharm or a terminal, and run:

```bash
python gui_final.py
```

On Windows, `py gui_final.py` also works when the Python launcher is installed.

For the original command-line version:

```bash
python main.py
```

The application creates its own local database automatically. The default follow-up date is 14 days after applying; users can edit that date. Follow-up reminders are displayed within the application, not sent by email or as background notifications. The analytics goal is adjustable for the current analytics window.

## Project structure

- `gui_final.py` — Tkinter desktop interface and analytics
- `tracker.py` — SQLite storage and application logic
- `main.py` — command-line interface
- `test_tracker.py` — backend tests
- `test_gui.py` — desktop data-operation and chart-calculation tests

## Run tests

```bash
python -m unittest -v
```

## Privacy

The database and CSV exports are excluded from Git by default. Never upload your private application data, credentials, or personal contact information. The application does not require an internet connection.

## Future ideas

Interview notes, persistent application targets, and an optional reminder system.
