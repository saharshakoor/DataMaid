
datamaid/
├── app.py              ← Flask server + routes
├── cleaner.py          ← Pandas cleaning logic
├── describer.py        ← Dataset description/stats
├── requirements.txt    ← Python dependencies
├── templates/
│   └── index.html      ← The single HTML page
├── static/
│   ├── style.css       ← All styling
│   └── main.js         ← Frontend interactivity
├── uploads/            ← Auto-created: raw CSVs stored here
└── cleaned/            ← Auto-created: cleaned CSVs stored here

 1. Install dependencies
pip install -r requirements.txt
2. Run the server
python app.py

