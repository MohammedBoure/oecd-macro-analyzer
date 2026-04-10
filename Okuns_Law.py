import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
import seaborn as sns

# 1. قراءة بيانات الفجوات التي استخرجناها سابقاً
df = pd.read_csv("OECD_Trends_and_Cycles_Fixed.csv")

coefficients = {}

# 2. حساب انحدار أوكن لكل دولة
for country in df['Country Code'].unique():
    # تصفية البيانات لكل دولة وإزالة القيم المفقودة
    c_data = df[df['Country Code'] == country].dropna(subset=['Output_Gap', 'Unemployment_Gap'])
    
    if len(c_data) > 10:  # التأكد من وجود بيانات كافية
        X = c_data['Output_Gap']
        Y = c_data['Unemployment_Gap']
        
        # إضافة الثابت لنموذج الانحدار
        X = sm.add_constant(X)
        model = sm.OLS(Y, X).fit()
        
        # استخراج معامل فجوة الإنتاج (Okun Coefficient)
        coefficients[country] = model.params['Output_Gap']

# 3. تحويل النتائج إلى جدول وترتيبها
coef_df = pd.DataFrame(list(coefficients.items()), columns=['Country Code', 'Okun_Coefficient'])
coef_df = coef_df.sort_values(by='Okun_Coefficient')

# حفظ النتائج في ملف CSV (سيفيدنا في المطلب الأخير)
coef_df.to_csv("Okun_Coefficients.csv", index=False)

# 4. رسم المعاملات بيانياً
plt.figure(figsize=(12, 10))
sns.barplot(x='Okun_Coefficient', y='Country Code', data=coef_df, palette='RdYlBu')

plt.title("Okun's Law Coefficient by OECD Country", fontsize=16, pad=15)
plt.xlabel("Okun Coefficient (Responsiveness of Unemployment to Output Gap)", fontsize=12)
plt.ylabel("Country", fontsize=12)
plt.axvline(0, color='black', linewidth=1)
plt.grid(axis='x', linestyle='--', alpha=0.7)

# حفظ الصورة
plt.tight_layout()
plt.savefig("Okuns_Law_Plot.png", dpi=300)
print("Analysis complete. Saved 'Okun_Coefficients.csv' and 'Okuns_Law_Plot.png'.")