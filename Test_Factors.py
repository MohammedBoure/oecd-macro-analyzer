import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
import seaborn as sns

# 1. قراءة معاملات أوكن التي حسبناها في الخطوة السابقة
coef_df = pd.read_csv("Okun_Coefficients.csv")

# 2. قراءة بيانات مؤشر عدم اليقين العالمي (WUI)
# الورقة T2 تحتوي على المؤشر لكل دولة مقسماً بالربع سنة
wui_df = pd.read_excel("WUI_Data.xlsx", sheet_name="T2")

# تنظيف البيانات وحساب متوسط عدم اليقين لكل دولة
# إسقاط عمود السنوات (year) لنبقي على رموز الدول فقط
wui_numeric = wui_df.drop(columns=['year'], errors='ignore')
wui_numeric = wui_numeric.apply(pd.to_numeric, errors='coerce')
# حساب المتوسط لكل عمود (دولة)
wui_mean = wui_numeric.mean().reset_index()
wui_mean.columns = ['Country Code', 'Mean_WUI']

# 3. دمج البيانات (مؤشر عدم اليقين مع معامل أوكن لكل دولة)
merged_df = pd.merge(coef_df, wui_mean, on='Country Code', how='inner')

# 4. إجراء الانحدار الخطي (OLS Regression)
# Y = Okun Coefficient (المتغير التابع)
# X = Mean WUI (المتغير المستقل)
X = merged_df['Mean_WUI']
Y = merged_df['Okun_Coefficient']
X_sm = sm.add_constant(X) # إضافة الثابت للنموذج
model = sm.OLS(Y, X_sm).fit()

# حفظ نتائج الانحدار الإحصائية في ملف نصي
with open("Regression_Results.txt", "w") as f:
    f.write(model.summary().as_text())

# 5. رسم النتائج (Scatter Plot)
plt.figure(figsize=(10, 6))
sns.regplot(x='Mean_WUI', y='Okun_Coefficient', data=merged_df, 
            scatter_kws={'s': 100, 'alpha': 0.7, 'color': '#2c3e50'}, 
            line_kws={'color': '#e74c3c', 'linewidth': 2})

# إضافة رموز الدول كنصوص على النقاط لتوضيح الرسم
for i, row in merged_df.iterrows():
    plt.annotate(row['Country Code'], (row['Mean_WUI'], row['Okun_Coefficient']), 
                 xytext=(5,5), textcoords='offset points', fontsize=8, alpha=0.8)

plt.title("Impact of Economic Uncertainty (WUI) on Okun's Law Coefficient", fontsize=14, pad=15)
plt.xlabel("Mean World Uncertainty Index (WUI)", fontsize=12)
plt.ylabel("Okun's Coefficient (Negative values indicate stronger response)", fontsize=12)
plt.grid(True, linestyle='--', alpha=0.5)

# حفظ الصورة
plt.tight_layout()
plt.savefig("Okun_vs_WUI_Scatter.png", dpi=300)
print("Testing complete. Saved 'Regression_Results.txt' and 'Okun_vs_WUI_Scatter.png'.")