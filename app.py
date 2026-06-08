import streamlit as st
import pandas as pd
import os

# إعدادات الصفحة
st.set_page_config(page_title="نظام المخازن الذكي", layout="wide")

# ملفات البيانات
INVENTORY_FILE = "inventory_data.csv"
USERS_FILE = "users_data.csv"

# دالة لتهيئة الملفات والتأكد من وجود حساب المسؤول
def init_files():
    if not os.path.exists(USERS_FILE):
        # حفظ الحساب الافتراضي كنصوص صريحة لتجنب مشاكل المقارنة
        pd.DataFrame([{"username": "admin", "password": "123"}]).to_csv(USERS_FILE, index=False, encoding='utf-8-sig')
    if not os.path.exists(INVENTORY_FILE):
        pd.DataFrame(columns=["كود الصنف", "اسم الصنف", "الكمية", "آخر تحديث بواسطة"]).to_csv(INVENTORY_FILE, index=False, encoding='utf-8-sig')

init_files()

# تأمين حالة الجلسة (Session State)
if 'auth' not in st.session_state:
    st.session_state.auth = False
if 'user' not in st.session_state:
    st.session_state.user = ""

# --- واجهة تسجيل الدخول ---
if not st.session_state.auth:
    st.title("🔐 تسجيل الدخول للنظام")
    st.write("يرجى إدخال بيانات الحساب للوصول إلى لوحة تحكم المخازن.")
    
    user_input = st.text_input("اسم المستخدم").strip()
    pw_input = st.text_input("كلمة المرور", type="password").strip()
    
    if st.button("تسجيل الدخول", use_container_width=True):
        # قراءة ملف المستخدمين مع تحويل كل الأعمدة لنصوص لضمان المطابقة
        u_df = pd.read_csv(USERS_FILE, dtype=str)
        
        # التحقق من وجود المطابقة
        match = u_df[(u_df['username'] == user_input) & (u_df['password'] == pw_input)]
        
        if not match.empty:
            st.session_state.auth = True
            st.session_state.user = user_input
            st.success("🎉 تم التحقق بنجاح! جاري توجيهك للمخزن...")
            st.rerun()
        else:
            st.error("❌ اسم المستخدم أو كلمة المرور غير صحيحة. جرب: admin / 123")

# --- واجهة المخزن بعد الدخول الناجح ---
else:
    st.sidebar.title(f"👤 المستخدم: {st.session_state.user}")
    menu = ["📦 عرض المخزن", "➕ إضافة صنف", "🔄 وارد وصادر", "👥 إدارة المستخدمين"]
    choice = st.sidebar.selectbox("القائمة الرئيسية", menu)

    if st.sidebar.button("تسجيل الخروج"):
        st.session_state.auth = False
        st.session_state.user = ""
        st.rerun()

    # قراءة بيانات المخزن
    df = pd.read_csv(INVENTORY_FILE, dtype={"كود الصنف": str})

    if choice == "📦 عرض المخزن":
        st.header("📊 حالة المخزن الحالية")
        if df.empty:
            st.info("📦 المخزن فارغ حالياً. اذهب إلى صفحة 'إضافة صنف' لبدء التخزين.")
        else:
            st.dataframe(df, use_container_width=True)

    elif choice == "➕ إضافة صنف":
        st.header("➕ إضافة صنف جديد للمخزن")
        c1, c2 = st.columns(2)
        item_id = c1.text_input("كود الصنف (ID)")
        item_name = c2.text_input("اسم الصنف")
        qty = st.number_input("الكمية الابتدائية", min_value=0, step=1)
        
        if st.button("حفظ الصنف في المخزن"):
            if item_id and item_name:
                if item_id in df["كود الصنف"].values:
                    st.warning("⚠️ كود الصنف هذا موجود مسبقاً، يمكنك تعديل كميته من صفحة (وارد وصادر).")
                else:
                    new_data = pd.DataFrame([{"كود الصنف": item_id, "اسم الصنف": item_name, "الكمية": qty, "آخر تحديث بواسطة": st.session_state.user}])
                    df = pd.concat([df, new_data], ignore_index=True)
                    df.to_csv(INVENTORY_FILE, index=False, encoding='utf-8-sig')
                    st.success(f"✅ تم إضافة الصنف ({item_name}) بنجاح!")
            else:
                st.error("❌ يرجى ملء جميع الحقول المطلوبة.")

    elif choice == "🔄 وارد وصادر":
        st.header("🔄 حركة المخزون (وارد / صادر)")
        if df.empty:
            st.warning("⚠️ لا توجد أصناف في المخزن لتعديلها. أضف صنفاً أولاً.")
        else:
            item_list = df['اسم الصنف'].unique()
            selected_item = st.selectbox("اختر الصنف المراد تعديله", item_list)
            
            current_qty = df[df['اسم الصنف'] == selected_item]['الكمية'].values[0]
            st.info(f"💡 الكمية المتوفرة حالياً من هذا الصنف هي: {current_qty}")
            
            action = st.radio("نوع العملية", ["وارد (إضافة للشحنة)", "صادر (سحب من المخزن)"])
            amount = st.number_input("الكمية المراد تعديلها", min_value=1, step=1)
            
            if st.button("تأكيد العملية تحديث البيانات"):
                idx = df[df['اسم الصنف'] == selected_item].index[0]
                if "وارد" in action:
                    df.at[idx, 'الكمية'] += amount
                    st.success("✅ تم إضافة الكمية بنجاح!")
                else:
                    if amount > current_qty:
                        st.error("❌ خطأ: الكمية المراد سحبها أكبر من المتوفر في المخزن!")
                    else:
                        df.at[idx, 'الكمية'] -= amount
                        st.success("✅ تم سحب الكمية بنجاح!")
                
                df.at[idx, 'آخر تحديث بواسطة'] = st.session_state.user
                df.to_csv(INVENTORY_FILE, index=False, encoding='utf-8-sig')

    elif choice == "👥 إدارة المستخدمين":
        st.header("👤 إنشاء حساب مستخدم (يوزر) جديد")
        new_u = st.text_input("اسم المستخدم الجديد").strip()
        new_p = st.text_input("كلمة المرور للحساب الجديد", type="password").strip()
        
        if st.button("إنشاء وتفعيل الحساب"):
            u_df = pd.read_csv(USERS_FILE, dtype=str)
            if new_u in u_df['username'].values:
                st.warning("⚠️ اسم المستخدم هذا مسجل مسبقاً، اختر اسماً آخر.")
            elif new_u and new_p:
                new_user_df = pd.DataFrame([{"username": new_u, "password": new_p}])
                u_df = pd.concat([u_df, new_user_df], ignore_index=True)
                u_df.to_csv(USERS_FILE, index=False, encoding='utf-8-sig')
                st.success(f"✅ تم إنشاء حساب بنجاح للمستخدم: {new_u}")
            else:
                st.error("❌ لا يمكن ترك حقول اليوزر أو كلمة المرور فارغة.")