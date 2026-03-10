# Money in UK Politics — Interactive Dashboard

An interactive Dash dashboard exploring the flow of money through UK politics, built from the Westminster Accounts SQLite database.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Place the database

Ensure `sky-westminster-files.db` is in the `data/` directory:

```
westminster-dashboard/
├── app.py
├── data/
│   └── sky-westminster-files.db
├── requirements.txt
└── README.md
```

### 3. Run locally

```bash
python app.py
```

Then open [http://127.0.0.1:8050](http://127.0.0.1:8050) in your browser.

## Deployment on Render

1. Push this folder to a GitHub repository
2. Create a free account on [render.com](https://render.com)
3. Connect the repo as a **Web Service**
4. Set build command: `pip install -r requirements.txt`
5. Set start command: `gunicorn app:server`

## Dashboard Pages

| Tab | What it shows |
|-----|---------------|
| **MP Payments** | Top MPs by total payments received, colour-coded by party. Searchable table of all entity–MP payment pairs. |
| **Donor Analysis** | Single-party vs multi-party donor breakdown. Top entities by total donated. Adjustable % threshold for big donors. |
| **Party Donations by Year** | Grouped bar chart of party donations 2020–2022. Histogram of individual donation sizes faceted by party. |

## Data Source

[The Westminster Accounts](https://news.sky.com/story/the-westminster-accounts-12786091) — SQLite database extracted by Simon Willison.
