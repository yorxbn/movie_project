from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

movies = [
    {"id": 42, "description": "astronaut explores a distant planet"},
    {"id": 17, "description": "astronaut survives on a distant planet"},
    {"id": 8, "description": "detective investigates a murder"},
]

descriptions = [movie["description"] for movie in movies]

vectorizer = TfidfVectorizer(stop_words="english")
vectors = vectorizer.fit_transform(descriptions)

selected_index = 0

similarities = cosine_similarity(
    vectors[selected_index:selected_index + 1],
    vectors,
)[0]

for index, movie in enumerate(movies):
    if index == selected_index:
        continue

    print(movie["id"], round(similarities[index], 2))