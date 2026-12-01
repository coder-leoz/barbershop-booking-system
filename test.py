import pandas as pd
df = pd.DataFrame({'score': [90, None, 85]})
df['score'] = df['score'].fillna(0)
print(df)