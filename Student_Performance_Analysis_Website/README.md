# Student Performance Analysis Website

## Run on your laptop
1. Install Python.
2. Open this folder in VS Code.
3. Open Terminal and run:
   `python -m pip install -r requirements.txt`
4. Start the website:
   `python -m streamlit run app.py`
5. Streamlit will open the app in your browser.

## Deploy for a public teacher-facing link
1. Create a GitHub repository and upload `app.py`, `requirements.txt`, and this README.
2. Open Streamlit Community Cloud and sign in with GitHub.
3. Choose **Create app**, select the repository and `app.py`, then deploy.
4. Share the generated `streamlit.app` link with your teacher.

Do not upload passwords, private student information, or API keys to GitHub.

## Data columns
student_id, student_name, class, section, term, subject, marks_obtained,
max_marks, days_present, total_days

Note: this version supports uploading CSV/Excel, adding result rows, analysis,
charts, validation and downloadable reports. Changes are session-based. For
permanent online multi-user records, add a database in a later version.
