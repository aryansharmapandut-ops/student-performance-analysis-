import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Student Performance Analysis", page_icon="🎓", layout="wide")
PASS_MARKS = 40
REQUIRED = ["student_id","student_name","class","section","term","subject",
            "marks_obtained","max_marks","days_present","total_days"]

def sample_data():
    rows = [
        ("S001","Aarav","A","Java",78,88),("S001","Aarav","A","DBMS",72,88),("S001","Aarav","A","Python",81,88),
        ("S002","Diya","A","Java",65,92),("S002","Diya","A","DBMS",58,92),("S002","Diya","A","Python",69,92),
        ("S003","Kabir","A","Java",34,70),("S003","Kabir","A","DBMS",48,70),("S003","Kabir","A","Python",52,70),
        ("S004","Meera","B","Java",91,96),("S004","Meera","B","DBMS",87,96),("S004","Meera","B","Python",89,96),
        ("S005","Ishaan","B","Java",56,82),("S005","Ishaan","B","DBMS",61,82),("S005","Ishaan","B","Python",59,82),
        ("S006","Anaya","B","Java",43,75),("S006","Anaya","B","DBMS",39,75),("S006","Anaya","B","Python",47,75),
    ]
    return pd.DataFrame([{"student_id":a,"student_name":b,"class":"BCA","section":c,
        "term":"Semester 1","subject":d,"marks_obtained":e,"max_marks":100,
        "days_present":f,"total_days":100} for a,b,c,d,e,f in rows])

def analyze(raw):
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    data = raw[REQUIRED].copy()
    nums = ["marks_obtained","max_marks","days_present","total_days"]
    for col in nums:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    issues = pd.Series("", index=data.index, dtype="object")
    def flag(mask, msg):
        nonlocal issues
        issues.loc[mask.fillna(True)] = issues.loc[mask.fillna(True)].apply(
            lambda old: old + "; " + msg if old else msg)
    flag(data[REQUIRED].isna().any(axis=1), "Missing or invalid values")
    flag(data["max_marks"].le(0), "Invalid maximum marks")
    flag(data["marks_obtained"].lt(0), "Negative marks")
    flag(data["marks_obtained"] > data["max_marks"], "Marks exceed maximum marks")
    flag(data["total_days"].le(0), "Invalid total working days")
    flag(data["days_present"].lt(0), "Negative attendance")
    flag(data["days_present"] > data["total_days"], "Attendance exceeds working days")
    dup = data.duplicated(["student_id","subject","term"], keep="first")
    flag(dup, "Duplicate record")
    flagged = data[issues != ""].copy()
    flagged["validation_issue"] = issues[issues != ""]
    clean = data[issues == ""].copy()
    if clean.empty:
        return clean, flagged, pd.DataFrame(), pd.DataFrame()
    clean["percentage"] = (clean["marks_obtained"] / clean["max_marks"] * 100).round(2)
    clean["attendance_percentage"] = (clean["days_present"] / clean["total_days"] * 100).round(2)
    clean["status"] = clean["percentage"].apply(lambda x: "Pass" if x >= PASS_MARKS else "Fail")
    students = clean.groupby(["student_id","student_name","class","section","term"], as_index=False).agg(
        average_percentage=("percentage","mean"), average_attendance=("attendance_percentage","mean"),
        total_subjects=("subject","nunique"), passed_subjects=("status",lambda x:(x=="Pass").sum()),
        failed_subjects=("status",lambda x:(x=="Fail").sum()))
    students[["average_percentage","average_attendance"]] = students[["average_percentage","average_attendance"]].round(2)
    students["overall_status"] = students["failed_subjects"].apply(lambda x:"Pass" if x==0 else "Needs Review")
    subjects = clean.groupby("subject", as_index=False).agg(
        average_marks=("percentage","mean"), highest_marks=("percentage","max"),
        lowest_marks=("percentage","min"), total_students=("student_id","nunique"),
        pass_count=("status",lambda x:(x=="Pass").sum()), fail_count=("status",lambda x:(x=="Fail").sum()))
    return clean, flagged, students, subjects

st.title("🎓 Student Performance Analysis")
st.caption("A working student-results dashboard using your Python + Pandas analysis logic.")

if "records" not in st.session_state:
    st.session_state.records = sample_data()

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload student CSV or Excel file", type=["csv","xlsx"])
    if uploaded:
        try:
            st.session_state.records = pd.read_csv(uploaded) if uploaded.name.endswith(".csv") else pd.read_excel(uploaded)
            st.success("File loaded for this session.")
        except Exception as e:
            st.error(f"Could not read file: {e}")
    if st.button("Restore sample data"):
        st.session_state.records = sample_data()
        st.rerun()
    st.info("Use the sample data or upload your own file with the required columns.")

records = st.session_state.records.copy()
try:
    clean, flagged, students, subjects = analyze(records)
except Exception as e:
    st.error(str(e))
    st.stop()

tab1, tab2, tab3, tab4 = st.tabs(["Overview Dashboard","Student Records","Add a Record","Reports"])

with tab1:
    if clean.empty:
        st.warning("No valid records available. Check the uploaded data.")
    else:
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Total students", clean.student_id.nunique())
        c2.metric("Average score", f"{clean.percentage.mean():.1f}%")
        c3.metric("Pass rate", f"{(clean.status.eq('Pass').mean()*100):.1f}%")
        c4.metric("Average attendance", f"{clean.attendance_percentage.mean():.1f}%")
        left,right = st.columns(2)
        with left:
            st.subheader("Subject-wise average")
            st.plotly_chart(px.bar(subjects, x="subject", y="average_marks", color="subject",
                labels={"average_marks":"Average score (%)","subject":"Subject"}), use_container_width=True)
        with right:
            st.subheader("Pass / fail records")
            counts = clean.status.value_counts().rename_axis("Status").reset_index(name="Records")
            st.plotly_chart(px.pie(counts, names="Status", values="Records", hole=.45), use_container_width=True)
        st.subheader("Student performance")
        st.dataframe(students, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Student result records")
    search = st.text_input("Search by student name or ID")
    view = clean.copy()
    if search:
        view = view[view.student_name.astype(str).str.contains(search, case=False, na=False) |
                    view.student_id.astype(str).str.contains(search, case=False, na=False)]
    st.dataframe(view, use_container_width=True, hide_index=True)
    st.caption(f"{len(view)} valid records shown. Invalid records: {len(flagged)}")

with tab3:
    st.subheader("Enter a student subject result")
    with st.form("add_record_form"):
        a,b,c = st.columns(3)
        sid = a.text_input("Student ID", placeholder="S007")
        name = b.text_input("Student name")
        cls = c.text_input("Class", value="BCA")
        d,e,f = st.columns(3)
        section = d.selectbox("Section", ["A","B","C","D"])
        term = e.text_input("Term", value="Semester 1")
        subject = f.text_input("Subject", placeholder="Java")
        g,h,i,j = st.columns(4)
        marks = g.number_input("Marks obtained", min_value=0.0, value=70.0)
        maximum = h.number_input("Maximum marks", min_value=1.0, value=100.0)
        present = i.number_input("Days present", min_value=0, value=80)
        total = j.number_input("Total working days", min_value=1, value=100)
        submitted = st.form_submit_button("Add student result")
    if submitted:
        if not all([sid.strip(), name.strip(), subject.strip()]):
            st.error("Please enter Student ID, student name and subject.")
        elif marks > maximum or present > total:
            st.error("Marks or attendance cannot exceed their maximum values.")
        else:
            new = pd.DataFrame([{"student_id":sid.strip(),"student_name":name.strip(),"class":cls,
                "section":section,"term":term,"subject":subject.strip(),"marks_obtained":marks,
                "max_marks":maximum,"days_present":present,"total_days":total}])
            st.session_state.records = pd.concat([st.session_state.records, new], ignore_index=True)
            st.success("Record added for this session.")
            st.rerun()

with tab4:
    st.subheader("Download reports")
    st.download_button("Download current records (CSV)", records.to_csv(index=False).encode("utf-8"),
                       "student_records.csv", "text/csv")
    st.download_button("Download cleaned results (CSV)", clean.to_csv(index=False).encode("utf-8"),
                       "cleaned_student_data.csv", "text/csv")
    st.download_button("Download student summary (CSV)", students.to_csv(index=False).encode("utf-8"),
                       "student_summary.csv", "text/csv")
    st.download_button("Download subject summary (CSV)", subjects.to_csv(index=False).encode("utf-8"),
                       "subject_summary.csv", "text/csv")
    st.download_button("Download invalid records (CSV)", flagged.to_csv(index=False).encode("utf-8"),
                       "flagged_records.csv", "text/csv")
    if not flagged.empty:
        st.warning("Some rows failed validation. Review the issue column before using the data.")
        st.dataframe(flagged, use_container_width=True, hide_index=True)

st.divider()
st.caption("Academic demo: uploaded/added changes are held in the current app session. For permanent shared online storage, connect a database.")
