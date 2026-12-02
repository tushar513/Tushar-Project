# JalSathi - Smart Water & Community Resource Management System

B.Tech CSE mini project (Python 3, Streamlit, SQLite, HTML/CSS).
Implements the system described in the project report: role-based login, tank level
monitoring with Low/Critical alerts and stale-reading detection, consumption logs with
daily/weekly charts, leakage complaint ticketing with an audit trail, tanker request
workflow, and society administration.

## Run the demo

Windows:  double-click `run.bat`   (or: `python -m venv venv`, `venv\Scripts\activate`,
          `pip install -r requirements.txt`, `streamlit run app.py`)
Linux:    `./run.sh`

The browser opens at http://localhost:8501. The database (`data/jalsathi.db`) and a clearly
labelled **simulated** demo society are created automatically on first start.

| Role | E-mail | Password |
|------|--------|----------|
| Administrator | admin@jalsathi.demo | Admin@123 |
| Resident | resident@jalsathi.demo | Resident@123 |

## 5-minute demonstration script

1. **Resident** login -> Resident Dashboard: two Low-level alerts (Overhead Tank A 22 %, Sump 24 %),
   tank cards with source and timestamp, progress bars.
2. Report / Track Leaks -> submit a complaint (e.g. Pipe Leakage, "Block C Terrace", description >= 10
   characters) -> note the reference code `JAL-YYYY-NNNN`; open "Ticket History" to see the audit trail.
3. Tanker Requests -> create a 5,000 L request for tomorrow (a past date is rejected).
4. Consumption Overview -> Daily / Weekly view of the 28-day simulated data.
5. Sign out, log in as **Administrator** -> Admin Dashboard: KPIs, alerts with *Acknowledge*,
   tank freshness table, tanker queue.
6. Tank Management -> select Overhead Tank A, record 8 % -> Critical alert appears;
   record 70 % -> alert clears. Try 120 % (rejected) and "Generate Simulated Reading".
7. Complaints Queue -> move the new ticket Submitted -> Acknowledged -> Resolved with an audit note
   (illegal jumps are not offered).
8. Tanker Coordination -> advance a request Pending -> Approved -> Scheduled -> Delivered.
9. Society Setup -> register a resident, add a tank, change thresholds, "Reload demo data".

## Tests

    python -m unittest discover -s tests -t . -v

(With real Streamlit installed the UI smoke tests are skipped; they use a stand-in for Streamlit.
The unit and database integration tests run either way.)

## Folder structure

    app.py                    entry point, login, role-based navigation
    requirements.txt          streamlit, pandas
    .streamlit/config.toml    theme; hides Streamlit's automatic page list
    database/                 schema.sql (9 tables), db.py (helpers + demo seeding)
    services/                 auth.py, validation.py, alert_rules.py, iot_gateway.py, ui.py
    pages/                    resident_dashboard, admin_dashboard, tank_management, consumption,
                              complaints, tanker_requests, society_admin
    assets/styles.css         status badges and banner styling
    tests/                    unit, integration and page smoke tests
    data/jalsathi.db          created automatically

## Note on data

All tank levels, consumption figures and tickets are **simulated, illustrative classroom data**
taken from the report (Appendix D). They are labelled Simulated in the database and UI.
