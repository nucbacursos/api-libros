import logging
import os
import sqlite3

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

BASE_DATOS = os.getenv("BASE_DATOS", "libros.db")
CLAVE_ADMIN = os.getenv("CLAVE_ADMIN")
ORIGEN_WEB = os.getenv("ORIGEN_WEB", "")

logging.basicConfig(level=logging.INFO)
registro = logging.getLogger("api-libros")

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ORIGEN_WEB],
    allow_methods=["*"],
    allow_headers=["*"],
)


def conectar():
    conexion = sqlite3.connect(BASE_DATOS)
    conexion.row_factory = sqlite3.Row
    return conexion


def crear_tabla():
    conexion = conectar()
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS libros (
            id INTEGER PRIMARY KEY,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL
        )
    """)
    conexion.commit()
    conexion.close()


crear_tabla()


class LibroNuevo(BaseModel):
    titulo: str
    autor: str


class Libro(BaseModel):
    id: int
    titulo: str
    autor: str


@app.post("/libros", response_model=Libro, status_code=201)
def crear_libro(libro: LibroNuevo):
    conexion = conectar()
    cursor = conexion.execute(
        "INSERT INTO libros (titulo, autor) VALUES (?, ?)",
        (libro.titulo, libro.autor),
    )
    conexion.commit()
    nuevo_id = cursor.lastrowid
    conexion.close()
    registro.info("Libro creado: " + libro.titulo)
    return {"id": nuevo_id, "titulo": libro.titulo, "autor": libro.autor}


@app.get("/libros", response_model=list[Libro])
def listar_libros():
    conexion = conectar()
    filas = conexion.execute("SELECT * FROM libros ORDER BY titulo").fetchall()
    conexion.close()
    libros = []
    for fila in filas:
        libros.append(dict(fila))
    return libros


@app.get("/libros/buscar", response_model=list[Libro])
def buscar_libros(autor: str):
    conexion = conectar()
    filas = conexion.execute(
        "SELECT * FROM libros WHERE autor LIKE '%' || ? || '%'", (autor,)
    ).fetchall()
    conexion.close()
    return [dict(fila) for fila in filas]

@app.get("/libros/{libro_id}", response_model=Libro)
def ver_libro(libro_id: int):
    conexion = conectar()
    fila = conexion.execute(
        "SELECT * FROM libros WHERE id = ?", (libro_id,)
    ).fetchone()
    conexion.close()
    if fila is None:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return dict(fila)


@app.put("/libros/{libro_id}", response_model=Libro)
def actualizar_libro(libro_id: int, libro: LibroNuevo):
    conexion = conectar()
    cursor = conexion.execute(
        "UPDATE libros SET titulo = ?, autor = ? WHERE id = ?",
        (libro.titulo, libro.autor, libro_id),
    )
    conexion.commit()
    cambiados = cursor.rowcount
    conexion.close()
    if cambiados == 0:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return {"id": libro_id, "titulo": libro.titulo, "autor": libro.autor}


@app.delete("/libros/{libro_id}")
def borrar_libro(libro_id: int, x_clave_admin: str | None = Header(default=None)):
    if not CLAVE_ADMIN or x_clave_admin != CLAVE_ADMIN:
        raise HTTPException(status_code=401, detail="Clave incorrecta")
    conexion = conectar()
    cursor = conexion.execute("DELETE FROM libros WHERE id = ?", (libro_id,))
    conexion.commit()
    borrados = cursor.rowcount
    conexion.close()
    if borrados == 0:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return {"mensaje": "Libro borrado"}
