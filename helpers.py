from functools import wraps
from flask import redirect, session

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if session.get("user_id") is None: # se  ninguem estiver logado
            return redirect("/login")

        return f(*args, **kwargs) #pode executar a função original (index, login...)

    return decorated_function

def weekday_name(day):
    weekdays = {
        1: "Segunda",
        2: "Terça",
        3: "Quarta",
        4: "Quinta",
        5: "Sexta",
        6: "Sábado"
    }

    # return weekdays[day] poderia ser assim, mas e se o usuario digitar 8?
    # get() retorna none se for um numero invalido, e tem como definir um valor padrão para isso
    return weekdays.get(day, "Desconhecido")


from datetime import datetime

def format_date(date):
    if not date:
        return "-"

    try:
        return datetime.strptime(date, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return date
    #strptime RECEBE
    #.strtime DEVOLVE
