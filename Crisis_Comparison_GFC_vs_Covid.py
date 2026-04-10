import pandas as pd
import numpy as np
import statsmodels.api as sm

# 1. قائمة دول OECD
oecd_codes = [
    'AUS', 'AUT', 'BEL', 'CAN', 'CHL', 'COL', 'CRI', 'CZE', 'DNK', 'EST', 
    'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'ISL', 'IRL', 'ISR', 'ITA', 'JPN', 
    'KOR', 'LVA', 'LTU', 'LUX', 'MEX', 'NLD', 'NZL', 'NOR', 'POL', 'PRT', 
    'SVK', 'SVN', 'ESP', 'SWE', 'CHE', 'TUR', 'GBR', 'USA'
]

# 2. قراءة بيانات الناتج المحلي (مع تصفية مؤشر GDP فقط)
df_gdp = pd.read_excel("P_Data_Extract_From_World_Development_Indicators.xlsx")
# إصلاح الخلل: اختيار صفوف الناتج المحلي فقط!
df_gdp = df_gdp[(df_gdp['Country Code'].isin(oecd_codes)) & (df_gdp['Series Code'] == 'NY.GDP.MKTP.KD')]

id_vars_gdp = ['Country Name', 'Country Code', 'Series Name', 'Series Code']
df_gdp_long = df_gdp.melt(id_vars=id_vars_gdp, var_name='Year', value_name='GDP')
df_gdp_long['Year'] = df_gdp_long['Year'].str.extract(r'(\d{4})').astype(float)
df_gdp_long['GDP'] = pd.to_numeric(df_gdp_long['GDP'], errors='coerce')
df_gdp_long = df_gdp_long.dropna(subset=['GDP', 'Year'])
df_gdp_long['Log_GDP'] = np.log(df_gdp_long['GDP'])

# 3. قراءة بيانات البطالة
df_unemp = pd.read_csv(r"API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_2004\API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_2004.csv", skiprows=4)
df_unemp = df_unemp[df_unemp['Country Code'].isin(oecd_codes)]

id_vars_unemp = ['Country Name', 'Country Code', 'Indicator Name', 'Indicator Code']
df_unemp_long = df_unemp.melt(id_vars=id_vars_unemp, var_name='Year', value_name='Unemployment')
df_unemp_long['Year'] = pd.to_numeric(df_unemp_long['Year'], errors='coerce')
df_unemp_long['Unemployment'] = pd.to_numeric(df_unemp_long['Unemployment'], errors='coerce')
df_unemp_long = df_unemp_long.dropna(subset=['Unemployment', 'Year'])

# 4. دمج البيانات
df_merged = pd.merge(df_gdp_long[['Country Code', 'Year', 'Log_GDP']], 
                     df_unemp_long[['Country Code', 'Year', 'Unemployment']], 
                     on=['Country Code', 'Year'], how='inner')
df_merged = df_merged.sort_values(by=['Country Code', 'Year']).reset_index(drop=True)

# 5. تطبيق فلتر هودريك-بريسكوت
def apply_hp_filter(group, col_name, lambda_val=100):
    valid_data = group[col_name].dropna()
    if len(valid_data) > 2:
        cycle, trend = sm.tsa.filters.hpfilter(valid_data, lamb=lambda_val)
        group[f'{col_name}_Cycle'] = cycle
        group[f'{col_name}_Trend'] = trend
    return group

df_final = df_merged.groupby('Country Code', group_keys=False).apply(apply_hp_filter, col_name='Log_GDP')
df_final = df_final.groupby('Country Code', group_keys=False).apply(apply_hp_filter, col_name='Unemployment')
df_final.rename(columns={'Log_GDP_Cycle': 'Output_Gap', 'Unemployment_Cycle': 'Unemployment_Gap'}, inplace=True)
df_final['Year'] = df_final['Year'].astype(int)

# حفظ ملف الفجوات الصحيح
df_final.to_csv("OECD_Trends_and_Cycles_Fixed.csv", index=False)

# 6. تحليل الأزمات (الإصدار المصحح)
def analyze_crisis_fixed(country_df, start_year, end_window):
    # تحديد نافذة الأزمة للبحث عن أعمق نقطة (القاع)
    crisis_window = country_df[(country_df['Year'] >= start_year) & (country_df['Year'] <= end_window)]
    if crisis_window.empty:
        return np.nan, np.nan
        
    trough_idx = crisis_window['Output_Gap'].idxmin()
    trough_year = crisis_window.loc[trough_idx, 'Year']
    magnitude = crisis_window.loc[trough_idx, 'Output_Gap']
    
    # حساب مدة التعافي: البدء من عام القاع والبحث عن أول سنة تصبح فيها الفجوة موجبة
    post_trough = country_df[country_df['Year'] > trough_year]
    recovery = post_trough[post_trough['Output_Gap'] >= 0]
    
    if not recovery.empty:
        recovery_year = recovery.iloc[0]['Year']
        length = recovery_year - start_year
    else:
        length = np.nan 
        
    return magnitude, length

results = []
for country in df_final['Country Code'].unique():
    country_data = df_final[df_final['Country Code'] == country].copy()
    gfc_mag, gfc_len = analyze_crisis_fixed(country_data, 2008, 2010)
    cov_mag, cov_len = analyze_crisis_fixed(country_data, 2020, 2021)
    
    results.append({
        'Country_Code': country,
        'GFC_Magnitude': round(gfc_mag, 4),
        'GFC_Length_Years': gfc_len,
        'Covid_Magnitude': round(cov_mag, 4),
        'Covid_Length_Years': cov_len
    })

comparison_df = pd.DataFrame(results)
comparison_df.to_csv("Crisis_Comparison_Corrected.csv", index=False)
print(comparison_df.head(10))