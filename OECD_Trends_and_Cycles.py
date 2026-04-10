import pandas as pd
import statsmodels.api as sm
import numpy as np
import os

# 1. Define OECD Country Codes (ISO-3)
oecd_codes = [
    'AUS', 'AUT', 'BEL', 'CAN', 'CHL', 'COL', 'CRI', 'CZE', 'DNK', 'EST', 
    'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'ISL', 'IRL', 'ISR', 'ITA', 'JPN', 
    'KOR', 'LVA', 'LTU', 'LUX', 'MEX', 'NLD', 'NZL', 'NOR', 'POL', 'PRT', 
    'SVK', 'SVN', 'ESP', 'SWE', 'CHE', 'TUR', 'GBR', 'USA'
]

# 2. File Paths (Based on your directory structure)
gdp_file = "P_Data_Extract_From_World_Development_Indicators.xlsx"
unemp_file = r"API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_2004\API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_2004.csv"

# 3. Load Data
# Read GDP (Excel)
df_gdp = pd.read_excel(gdp_file)
# Read Unemployment (CSV) - skipping the first 4 metadata rows
df_unemp = pd.read_csv(unemp_file, skiprows=4)

# 4. Filter for OECD Countries
df_gdp = df_gdp[df_gdp['Country Code'].isin(oecd_codes)]
df_unemp = df_unemp[df_unemp['Country Code'].isin(oecd_codes)]

# 5. Clean and Reshape GDP Data (Wide to Long)
# World Bank GDP years often look like "1990 [YR1990]". We need to extract just the year.
id_vars_gdp = ['Country Name', 'Country Code', 'Series Name', 'Series Code']
df_gdp_long = df_gdp.melt(id_vars=id_vars_gdp, var_name='Year', value_name='GDP')
df_gdp_long['Year'] = df_gdp_long['Year'].str.extract('(\d{4})').astype(float)
df_gdp_long['GDP'] = pd.to_numeric(df_gdp_long['GDP'], errors='coerce')
df_gdp_long = df_gdp_long.dropna(subset=['GDP', 'Year'])

# Convert GDP to log(GDP) for better cycle extraction (Standard Macroeconomic Practice)
df_gdp_long['Log_GDP'] = np.log(df_gdp_long['GDP'])

# 6. Clean and Reshape Unemployment Data (Wide to Long)
id_vars_unemp = ['Country Name', 'Country Code', 'Indicator Name', 'Indicator Code']
df_unemp_long = df_unemp.melt(id_vars=id_vars_unemp, var_name='Year', value_name='Unemployment')
df_unemp_long['Year'] = pd.to_numeric(df_unemp_long['Year'], errors='coerce')
df_unemp_long['Unemployment'] = pd.to_numeric(df_unemp_long['Unemployment'], errors='coerce')
df_unemp_long = df_unemp_long.dropna(subset=['Unemployment', 'Year'])

# 7. Merge Datasets
df_merged = pd.merge(df_gdp_long[['Country Code', 'Year', 'Log_GDP']], 
                     df_unemp_long[['Country Code', 'Year', 'Unemployment']], 
                     on=['Country Code', 'Year'], how='inner')

# Sort by country and year to ensure sequential data for the HP filter
df_merged = df_merged.sort_values(by=['Country Code', 'Year']).reset_index(drop=True)

# 8. Apply HP Filter (Extract Trend and Cycle)
# Lambda = 100 is standard for annual data
def apply_hp_filter(group, col_name, lambda_val=100):
    # Ensure there are no missing values before filtering
    valid_data = group[col_name].dropna()
    if len(valid_data) > 2: # Need enough data points
        cycle, trend = sm.tsa.filters.hpfilter(valid_data, lamb=lambda_val)
        group[f'{col_name}_Cycle'] = cycle
        group[f'{col_name}_Trend'] = trend
    return group

# Apply to GDP (Log_GDP) and Unemployment
df_final = df_merged.groupby('Country Code', group_keys=False).apply(apply_hp_filter, col_name='Log_GDP')
df_final = df_final.groupby('Country Code', group_keys=False).apply(apply_hp_filter, col_name='Unemployment')

# Rename for clarity
df_final.rename(columns={'Log_GDP_Cycle': 'Output_Gap', 'Unemployment_Cycle': 'Unemployment_Gap'}, inplace=True)

# Save the processed data
df_final.to_csv("OECD_Trends_and_Cycles.csv", index=False)
print("Data processing complete. Saved to 'OECD_Trends_and_Cycles.csv'")