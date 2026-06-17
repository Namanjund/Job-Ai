import pandas as pd
import os
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# -----------------------------
# TEXT CLEANING
# -----------------------------
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'[^\w\s,]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


# -----------------------------
# LOAD DATA SAFELY
# -----------------------------
def load_data():
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    file_path = None

    for root, dirs, files in os.walk(BASE_DIR):
        if "job_dataset.csv" in files:
            file_path = os.path.join(root, "final_job_dataset.csv")
            print("✅ FOUND FILE:", file_path)
            break

    if not file_path:
        print("❌ CSV file not found")
        return None

    # 👇 THIS LINE
    df = pd.read_csv(file_path, sep=None, engine="python")

    # 🔥 ADD HERE (IMPORTANT)
    print("🔍 DEBUG DATA START")
    print(df.head(3))
    print("🔍 DEBUG DATA END")

    # clean columns
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    print("✅ FINAL COLUMNS:", df.columns.tolist())

    return df

    # =============================
    # 🔥 CASE 1: SINGLE COLUMN
    # =============================
    if len(df.columns) == 1:
        print("⚠️ Fixing single-column CSV")

        fixed = df.iloc[:, 0].astype(str).str.split(r'[,\t]', expand=True)

        if fixed.shape[1] >= 5:
            fixed = fixed.iloc[:, :5]
            fixed.columns = ["job_title", "company", "location", "skills", "experience"]
            df = fixed
        else:
            print("❌ Could not fix CSV format")
            return None

    # =============================
    # 🔥 CASE 2: MERGED COLUMN
    # =============================
    if "job_title_company" in df.columns:
        print("⚠️ Fixing merged job_title + company")

        # ✅ split from RIGHT (IMPORTANT)
        split_cols = df["job_title_company"].astype(str).str.rsplit(" ", n=1, expand=True)

        df["job_title"] = split_cols[0]
        df["company"] = split_cols[1]

        df.drop(columns=["job_title_company"], inplace=True)

    # =============================
    # 🔥 FINAL SAFETY CHECK
    # =============================
    required = ["job_title", "company", "location", "skills"]

    for col in required:
        if col not in df.columns:
            print(f"❌ Missing column: {col}")
            return None

    return df


# -----------------------------
# MAIN RECOMMENDER
# -----------------------------
def recommend_jobs(user_skills, location=""):
    df = load_data()

    if df is None:
        return []

    # -----------------------------
    # CLEAN DATA
    # -----------------------------
    df["skills"] = df["skills"].fillna("")
    df["location"] = df["location"].fillna("")
    df["experience"] = df.get("experience", "").fillna("")

    df["skills_clean"] = df["skills"].apply(clean_text)

    user_text = clean_text(user_skills)

    # -----------------------------
    # TF-IDF SIMILARITY
    # -----------------------------
    job_text = df["skills_clean"].tolist()

    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf = vectorizer.fit_transform(job_text + [user_text])

    similarity = cosine_similarity(tfidf[-1], tfidf[:-1])[0]

    df["score"] = similarity

    # -----------------------------
    # 🔥 SMART BOOSTING
    # -----------------------------

    # ✅ 1. LOCATION BOOST
    if location:
        df["location_match"] = df["location"].str.contains(location, case=False, na=False)
        df.loc[df["location_match"], "score"] += 0.2

    # ✅ 2. EXACT SKILL MATCH BOOST
    user_skills_list = [s.strip() for s in user_skills.lower().split(",")]

    def skill_match_boost(job_skills):
        job_skills = job_skills.lower()
        match_count = sum(1 for skill in user_skills_list if skill in job_skills)
        return match_count * 0.1

    df["score"] += df["skills"].apply(skill_match_boost)

    # ✅ 3. EXPERIENCE BOOST (basic)
    if "experience" in df.columns:
        df["exp_boost"] = df["experience"].apply(lambda x: 0.05 if "0-2" in str(x) else 0)
        df["score"] += df["exp_boost"]

    # -----------------------------
    # SORT & RETURN
    # -----------------------------
    result = df.sort_values("score", ascending=False).head(10)

    return result.to_dict("records")    