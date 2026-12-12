from fastapi import FastAPI

app = FastAPI(title="Task API", version="1.0")


@app.get("/")
async def root():
    return {"message": "Hola, mi servidor funciona"}
