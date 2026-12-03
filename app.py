import os
from datetime import date

import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns

import db

st.set_page_config(page_title="Expenses Dashboard", page_icon="💰", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&display=swap');

html, body, [class*="css"], h1, h2, h3, h4, p {
    font-family: 'Amiri', serif;
}

[data-testid="stMetric"] {
    background-color: #F5E6D8;
    border-radius: 12px;
    padding: 14px 18px;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
}
</style>
""", unsafe_allow_html=True)

CATEGORY_NAMES = {
    "Food": "🍽️ أكل",
    "Transport": "🚌 مواصلات",
    "Study": "📚 دراسة",
    "Entertainment": "🎬 ترفيه",
    "Shopping": "🛍️ تسوق",
}

db.init_db()

if "user" not in st.session_state:
    st.session_state.user = None
if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = "login"
if "flash" not in st.session_state:
    st.session_state.flash = None

# ---------------- شاشة تسجيل الدخول / إنشاء الحساب ----------------
if st.session_state.user is None:
    st.markdown("""
    <style>
    [data-testid="stForm"] {
        background-color: white;
        border: 1px solid #E8C4A8;
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
    }
    [data-testid="stForm"] button {
        width: 100%;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    _, middle, _ = st.columns([1, 1.3, 1])

    with middle:
        st.markdown(
            "<h2 style='text-align: center;'>🔐 مرحباً بيكي في لوحة المصاريف</h2>",
            unsafe_allow_html=True,
        )

        # ----- وضع تسجيل الدخول -----
        if st.session_state.auth_mode == "login":
            st.markdown(
                "<p style='text-align: center;'>سجّلي الدخول لمتابعة مصاريفك</p>",
                unsafe_allow_html=True,
            )
            if st.session_state.flash:
                st.success(st.session_state.flash)
                st.session_state.flash = None

            with st.form("login_form"):
                login_user = st.text_input("اسم المستخدم")
                login_pass = st.text_input("كلمة المرور", type="password")
                login_submit = st.form_submit_button("تسجيل الدخول")
            if login_submit:
                if db.check_login(login_user.strip(), login_pass):
                    st.session_state.user = login_user.strip()
                    st.rerun()
                else:
                    st.error("اسم المستخدم أو كلمة المرور غير صحيحة.")

            st.markdown(
                "<p style='text-align: center;'>ليس لديك حساب؟</p>",
                unsafe_allow_html=True,
            )
            _, c, _ = st.columns([1, 2, 1])
            with c:
                if st.button("إنشاء حساب جديد", key="go_register", type="tertiary"):
                    st.session_state.auth_mode = "register"
                    st.rerun()

        # ----- وضع إنشاء حساب -----
        else:
            st.markdown(
                "<p style='text-align: center;'>أنشئي حسابك وابدئي تسجيل مصاريفك</p>",
                unsafe_allow_html=True,
            )
            with st.form("register_form"):
                new_user = st.text_input("اسم المستخدم الجديد")
                new_pass = st.text_input("كلمة المرور (6 حروف على الأقل)", type="password")
                new_pass2 = st.text_input("أعيدي كتابة كلمة المرور", type="password")
                reg_submit = st.form_submit_button("إنشاء الحساب")
            if reg_submit:
                if not new_user.strip():
                    st.error("اكتبي اسم مستخدم.")
                elif len(new_pass) < 6:
                    st.error("كلمة المرور لازم تكون 6 حروف على الأقل.")
                elif new_pass != new_pass2:
                    st.error("كلمتا المرور غير متطابقتين.")
                elif db.register_user(new_user.strip(), new_pass):
                    st.session_state.flash = "تم إنشاء الحساب، سجّلي الدخول الآن."
                    st.session_state.auth_mode = "login"
                    st.rerun()
                else:
                    st.error("اسم المستخدم ده موجود قبل كده.")

            st.markdown(
                "<p style='text-align: center;'>لديك حساب بالفعل؟</p>",
                unsafe_allow_html=True,
            )
            _, c, _ = st.columns([1, 2, 1])
            with c:
                if st.button("تسجيل الدخول", key="go_login", type="tertiary"):
                    st.session_state.auth_mode = "login"
                    st.rerun()

    st.stop()

# ---------------- بعد تسجيل الدخول ----------------
user = st.session_state.user

st.sidebar.write(f"👤 {user}")
if st.sidebar.button("🚪 تسجيل الخروج", key="logout"):
    st.session_state.user = None
    st.rerun()

st.sidebar.markdown("---")

# ---------------- إضافة مصروف ----------------
st.sidebar.header("➕ إضافة مصروف")
with st.sidebar.form("add_expense_form", clear_on_submit=True):
    exp_date = st.date_input("التاريخ", value=date.today())
    exp_cat = st.selectbox(
        "الفئة",
        list(CATEGORY_NAMES.keys()),
        format_func=lambda c: CATEGORY_NAMES[c],
    )
    exp_amount = st.number_input("المبلغ (جنيه)", min_value=0.0, step=1.0)
    exp_note = st.text_input("ملاحظة (اختياري)")
    add_submit = st.form_submit_button("حفظ المصروف")

if add_submit:
    if exp_amount <= 0:
        st.sidebar.error("اكتبي مبلغ أكبر من صفر.")
    else:
        db.add_expense(user, exp_date, exp_cat, exp_amount, exp_note.strip())
        st.sidebar.success("تم حفظ المصروف ✅")

st.sidebar.markdown("---")

# ---------------- عنوان الصفحة ----------------
st.title("💰 لوحة متابعة مصاريفي الشهرية")
st.write("متابعة المصاريف اليومية والإحصاء الوصفي لها.")

# ---------------- تحميل مصاريف اليوزر من القاعدة ----------------
df = db.get_expenses(user)

if df.empty:
    st.info("لسه مفيش مصاريف مسجلة. ضيفي أول مصروف من القايمة الجانبية.")
    if os.path.exists("expenses.csv"):
        if st.button("📥 تحميل بيانات تجريبية", key="load_demo"):
            demo = pd.read_csv("expenses.csv")
            db.add_many(user, demo)
            st.rerun()
    st.stop()

# Sidebar (الفلاتر)
st.sidebar.header("⚙️ خيارات التصفية")

df["Month"] = df["Date"].dt.strftime("%Y-%m")

months = ["All"] + sorted(df["Month"].unique())
selected_month = st.sidebar.selectbox("اختاري الشهر", months)

categories = ["All"] + list(df["Category"].unique())
selected_cat = st.sidebar.selectbox("اختاري الفئة", categories)

filtered_df = df.copy()
if selected_month != "All":
    filtered_df = filtered_df[filtered_df["Month"] == selected_month]
if selected_cat != "All":
    filtered_df = filtered_df[filtered_df["Category"] == selected_cat]

# KPIs
st.markdown("### 📊 الملخص")
col1, col2, col3, col4 = st.columns(4)

count = len(filtered_df)
total = filtered_df["Amount"].sum()
avg = filtered_df["Amount"].mean() if count > 0 else 0
top_cat = filtered_df.groupby("Category")["Amount"].sum().idxmax() if count > 0 else "-"

col1.metric("عدد العمليات", count)
col2.metric("إجمالي المصروفات", f"{total:,.0f} جنيه")
col3.metric("متوسط المصروف", f"{avg:.1f} جنيه")
col4.metric("أكبر فئة صرفاً", top_cat)

# الإحصاء الوصفي
st.markdown("---")
st.subheader("📈 الإحصاء الوصفي والتوزيعات")

if not filtered_df.empty:
    amount = filtered_df["Amount"]
    q1 = amount.quantile(0.25)
    q3 = amount.quantile(0.75)

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("#### 🔹 النزعة المركزية")
        st.write(f"- المتوسط (Mean): {amount.mean():.2f}")
        st.write(f"- الوسيط (Median): {amount.median():.2f}")
        st.write(f"- المنوال (Mode): {amount.mode().iloc[0]}")

        st.markdown("#### 🔹 التشتت")
        st.write(f"- الانحراف المعياري (Std): {amount.std():.2f}")
        st.write(f"- المدى الربيعي (IQR): {q3 - q1:.2f}")

    with col_b:
        st.markdown("#### 🔹 مقارنة الفئات")
        summary = filtered_df.groupby("Category")["Amount"].agg(["count", "mean", "median", "std"])
        st.dataframe(summary.round(2))

    st.markdown("#### 📉 التوزيع والـ Outliers")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    sns.histplot(data=filtered_df, x="Amount", kde=len(filtered_df) > 2, bins=10, ax=axes[0], color="#C0714F")
    axes[0].set_title("Amount Distribution")
    sns.boxplot(data=filtered_df, x="Category", y="Amount", ax=axes[1], color="#E8C4A8")
    axes[1].set_title("Boxplot by Category")
    plt.tight_layout()
    st.pyplot(fig)

    # 1) المصاريف الشاذة (Outliers) بقاعدة IQR
    st.markdown("#### 🚨 المصاريف الشاذة (Outliers)")
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = filtered_df[(filtered_df["Amount"] < lower) | (filtered_df["Amount"] > upper)]
    st.write(f"الحدود الطبيعية: من {lower:.0f} إلى {upper:.0f} جنيه، وعدد المصاريف الشاذة: {len(outliers)}")
    if not outliers.empty:
        st.dataframe(outliers[["Date", "Category", "Amount"]])

    # 2) المصروف اليومي
    st.markdown("#### 📅 المصروف اليومي")
    daily = filtered_df.groupby("Date")["Amount"].sum()
    st.line_chart(daily)

    # 3) إجمالي كل فئة
    st.markdown("#### 🗂️ إجمالي كل فئة")
    cat_total = filtered_df.groupby("Category")["Amount"].sum()
    st.bar_chart(cat_total)

    # 4) نسبة كل فئة من الإجمالي (Pie)
    st.markdown("#### 🥧 نسبة كل فئة من الإجمالي")
    pie_colors = ["#C0714F", "#E8C4A8", "#D9A066", "#8C5A3C", "#F2D4B7"]
    fig2, ax2 = plt.subplots(figsize=(5, 5))
    ax2.pie(
        cat_total,
        labels=cat_total.index,
        autopct="%1.1f%%",
        startangle=90,
        colors=pie_colors[:len(cat_total)],
    )
    st.pyplot(fig2)

    # 5) إجمالي كل شهر
    st.markdown("#### 📆 إجمالي كل شهر")
    month_total = filtered_df.groupby("Month")["Amount"].sum()
    st.bar_chart(month_total)

    # 6) المصاريف عبر الزمن (الشاذة بالأحمر)
    st.markdown("#### 🔴 المصاريف عبر الزمن (الشاذة بالأحمر)")
    normal = filtered_df.drop(outliers.index)
    fig3, ax3 = plt.subplots(figsize=(12, 4))
    ax3.scatter(normal["Date"], normal["Amount"], color="#C0714F", alpha=0.7, label="Normal")
    ax3.scatter(outliers["Date"], outliers["Amount"], color="red", label="Outlier")
    ax3.set_xlabel("Date")
    ax3.set_ylabel("Amount")
    ax3.legend()
    fig3.autofmt_xdate()
    plt.tight_layout()
    st.pyplot(fig3)

    # ===== Aggregation و GroupBy =====
    st.markdown("---")
    st.subheader("🧮 Aggregation و GroupBy")

    # 1) أكتر من aggregation على نفس الفئة
    st.markdown("#### 1) أكتر من Aggregation لكل فئة")
    agg_table = (
        filtered_df.groupby("Category")
        .agg(
            Total=("Amount", "sum"),
            Average=("Amount", "mean"),
            Maximum=("Amount", "max"),
            Count=("Amount", "count"),
        )
        .round(1)
        .sort_values("Total", ascending=False)
    )
    st.dataframe(agg_table)

    # 2) المصروف حسب يوم الأسبوع
    st.markdown("#### 2) إجمالي المصروف حسب يوم الأسبوع")
    weekday = filtered_df.groupby(filtered_df["Date"].dt.day_name())["Amount"].sum()
    days_order = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    weekday = weekday.reindex([d for d in days_order if d in weekday.index])
    st.bar_chart(weekday)

    # 3) الإنفاق التراكمي
    st.markdown("#### 3) الإنفاق التراكمي (Cumulative Sum)")
    st.line_chart(daily.cumsum())

else:
    st.warning("لا توجد بيانات للفلتر الحالي.")

st.markdown("---")
if st.checkbox("📋 عرض السجل التفصيلي"):
    st.dataframe(filtered_df)
