from cs50 import SQL
from werkzeug.security import generate_password_hash

db = SQL("sqlite:///scheduling.db")

username = "admin"
password = "admin123"

db.execute(
    "INSERT INTO users (username, hash) VALUES (?, ?)",
    username,
    generate_password_hash(password)
)

print("Usuário criado com sucesso!")
