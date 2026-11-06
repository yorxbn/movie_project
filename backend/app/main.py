from fastapi import FastAPI, HTTPException
app = FastAPI(title = "movie project API", description = "kiselev kursovaya", version = "1.0.0")
movies = [
    {
        "id":1,
        "title": "Interstellar",
        "year":2014,
        "rating":8.7,
        "genres": ["фантастика", "драма"],
        "director": "Кристофер Нолан",
        "description": "группа исследователей отправилась в  космос, чтобы найти новый дом для человечества.",
    },
    {
        "id":2,
        "title": "Inception",
        "year":2010,
        "rating":8.8,
        "genres": ["фантастика", "боевик"],
        "director": "Кристофер Нолан",
        "description": "группа специалистов по сновидениям внедряется в подсознание человека, чтобы украсть его секреты.",
    },
    {
        "id":3,
        "title": "The Shawshank Redemption",
        "year":1994,
        "rating":9.3,
        "genres": ["драма"],
        "director": "Фрэнк Дарабонт",
        "description":" Банкир попадает в тюрьму за преступление, которого не совершал.",
    },
]
@app.get("/health")
def health_check():
    return {"status":"ok"}
    
@app.get("/movies")
def get_movies(genre:str | None = None):
    if genre is None:
        return movies
    return [
        movie 
        for movie in movies
        if genre.lower() in [item.lower() for item in movie["genres"]]
    ]


@app.get("/movies/{movie_id}")
def get_movie(movie_id: int):
    for movie in movies:
        if movie["id"] == movie_id:
            return movie

    raise HTTPException(status_code=404, detail="Фильм не найден")