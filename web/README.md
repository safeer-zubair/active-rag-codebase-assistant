# Codebase Assistant: web interface

## Run it

    pip install flask markdown-it-py
    python web/server.py

Then open http://127.0.0.1:5000. It uses the same `.env` file and the same
index as the rest of the project.

To look around without an index, a model or an API key:

    python web/server.py --demo

## How it fits together

| File | What it does |
| --- | --- |
| `server.py` | The web server. Three addresses: status, open a repository, ask |
| `repositories.py` | Downloads, chunks and indexes a repository from a link |
| `results.py` | Turns the pipeline's result into what the page shows |
| `progress_tap.py` | Reports each step of the pipeline while it runs |
| `demo.py`, `demo_data.json` | Saved answers for demo mode |
| `static/index.html` | The menu bar, windows and dialogs |
| `static/style.css` | The classic Mac OS look. Colours and fonts are at the top |
| `static/windows.js` | Dragging, collapsing, menus and alert boxes |
| `static/app.js` | Asking questions and showing the answers |

Repositories opened from a link are kept in `data/repos/`. The original
`data/requests` and `data/chroma_db`, which the evaluation uses, stay separate.

The title font is Jersey 10, used under the SIL Open Font License
(`static/fonts/OFL.txt`).
