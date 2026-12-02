# Hosting JalSathi online (free) - Streamlit Community Cloud

1. Create a free GitHub account and a new **public** repository named `jalsathi`.
2. Upload ALL files of this folder to it (keep the folders `database`, `services`, `pages`,
   `assets`, `.streamlit`, `tests`). On github.com: Add file -> Upload files -> drag the contents.
   The `.gitignore` already skips the local database and the virtual environment.
3. Go to https://share.streamlit.io and sign in with GitHub.
4. Click **Create app** -> "Deploy a public app from GitHub".
   - Repository: `<your-username>/jalsathi`
   - Branch: `main`
   - Main file path: `app.py`
   - (Advanced settings) Python version: 3.11 or 3.12
5. Click **Deploy**. After 2-3 minutes you get a public link like
   `https://<your-app-name>.streamlit.app` - share it or show it in the viva from any device.

Notes
- The SQLite database is created on first start with the simulated demo data. On Streamlit Cloud
  the file system is temporary, so data you add is lost when the app restarts or sleeps; the demo
  data is re-created automatically. Use Society Setup -> "Reload demo data" to reset during a demo.
- Free apps go to sleep after some days without visitors; open the link once before the viva
  (press "Yes, get this app back up" if shown).
- Alternatives: Hugging Face Spaces (choose the Streamlit SDK) or Render/Railway with the start
  command `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`.
