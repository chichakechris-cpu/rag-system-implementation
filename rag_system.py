import ollama, pandas as pd

df = pd.read_csv(r"C:\Users\User\Downloads\metacritic_tv_shows.csv",low_memory= False)

print(df.columns.tolist())

selected_columns=['title', 'seasonCount', 'releaseDate', 'description', 'genres', 'rating',  'director', 'writer', 'top_cast']
df['document']= df[selected_columns].apply( lambda row: f"Title: {row['title']}, Description: {row['description']}, Cast: {row['top_cast']},Genre:{row['genres']},Writer:{row['writer']},Seasoncount:{row['seasonCount']},Rating:{row['rating']},ReleaseDate:{row['releaseDate']},Director:{row['director']}rector", axis=1)
print(df['document'].head(3))
documents= df['document'].head(5).tolist()
embeddings = ollama.embed(model = "nomic-embed-text", input= documents)['embeddings']