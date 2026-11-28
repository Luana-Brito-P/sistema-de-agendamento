from cs50 import SQL
from flask import Flask, flash, render_template, request, redirect, session
from flask_session import Session
from helpers import login_required, weekday_name, format_date
from werkzeug.security import check_password_hash

app = Flask(__name__)

app.jinja_env.globals["format_date"] = format_date
app.jinja_env.globals["weekday_name"] = weekday_name

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///scheduling.db")

# Criar a configuração do sistema, caso ainda não exista
db.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        setting_name TEXT PRIMARY KEY,
        setting_value TEXT NOT NULL
    )
""")

# Definir o semestre inicial sem sobrescrever alterações futuras
db.execute("""
    INSERT OR IGNORE INTO settings (setting_name, setting_value)
    VALUES ('current_semester', '2026.2')
""")

# Configurar semestre atual
@app.route("/settings/semester", methods=["GET", "POST"])
@login_required
def semester_settings():

    if request.method == "POST":
        semester = request.form.get("semester", "").strip()

        # Validar o formato do semestre, como 2027.1
        valid_semester = (
            len(semester) == 6
            and semester[:4].isdigit()
            and semester[4] == "."
            and semester[5] in ("1", "2")
        )

        if not valid_semester:
            flash("Informar um semestre válido, como 2027.1 ou 2027.2", "danger")
            return redirect("/settings/semester")

        db.execute("""
            UPDATE settings
            SET setting_value = ?
            WHERE setting_name = 'current_semester'
        """, semester)

        flash("Semestre atual atualizado com sucesso!", "success")
        return redirect("/settings/semester")

    current_semester = db.execute("""
        SELECT setting_value
        FROM settings
        WHERE setting_name = 'current_semester'
    """)

    return render_template("semester_settings.html", current_semester=current_semester[0]["setting_value"])


# Dashboard
@app.route("/")
@login_required
def index():

    semester_setting = db.execute("""
        SELECT setting_value
        FROM settings
        WHERE setting_name = 'current_semester'
    """)

    current_semester = semester_setting[0]["setting_value"]

    rows = db.execute("""
        SELECT
            t.id,
            t.name,
            t.phone,
            t.slots,
            (
                SELECT COUNT(*)
                FROM appointments AS a
                WHERE a.therapist_id = t.id
                    AND a.semester = ?
            ) AS appointments_count,
            ta.weekday,
            ta.start_time,
            ta.end_time
        FROM therapists AS t
        LEFT JOIN therapists_availability AS ta
            ON t.id = ta.therapist_id
        ORDER BY t.name, ta.weekday, ta.start_time
    """, current_semester)

    therapists = {}

    for row in rows:

        therapist_id = row["id"]

        # Se o terapeuta ainda não estiver na lista,
        # cria o cadastro dele
        if therapist_id not in therapists:
            therapists[therapist_id] = {
                "id": row["id"],
                "name": row["name"],
                "phone": row["phone"],
                "slots": row["slots"],
                "appointments_count": row["appointments_count"],
                "availability": []
            }

        # Se existir uma disponibilidade,
        # adiciona ela ao terapeuta
        if row["weekday"] is not None:
            #adicionar um novo item ao final da lista
            therapists[therapist_id]["availability"].append({
                "weekday": weekday_name(row["weekday"]),
                "start_time": row["start_time"],
                "end_time": row["end_time"]
            })

    # transforma o dicionário em uma lista
    therapists = list(therapists.values())

    therapists = [
        therapist
        for therapist in therapists
        if therapist["availability"]
        and therapist["appointments_count"] < therapist["slots"]
    ]

    available_slots = sum(
        max(therapist["slots"] - therapist["appointments_count"], 0)
        for therapist in therapists
    )

    patients_count = db.execute("""
        SELECT COUNT(*) AS total
        FROM patients
    """)

    waiting_count = db.execute("""
        SELECT COUNT(*) AS total
        FROM patients
        WHERE status = 'waiting'
    """)

    return render_template("dashboard.html", therapists=therapists, patients_count=patients_count[0]["total"], waiting_count=waiting_count[0]["total"], available_slots=available_slots)



# Authentication
@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        if not username:
            return "Digite um usuário"

        if not password:
            return "Digite uma senha"

        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            username
        )

        if len(user) != 1:
            return "Usuário ou senha inválidos"

        if not check_password_hash(user[0]["hash"], password):
             return "Usuário ou senha inválidos"

        session["user_id"] = user[0]["id"]

        return redirect("/")

    else:
        return render_template("login.html")


@app.route("/logout")
def logout():

     session.clear()

     return redirect("/login")


# Pacientes
@app.route("/patients")
@login_required
def patients():

    search = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()

    query = """
        SELECT
            p.id,
            p.name,
            p.phone,
            p.birthday,
            p.status,
            t.name AS therapist
        FROM patients AS p
        LEFT JOIN therapists AS t
            ON p.therapist_id = t.id
    """

    conditions = []
    parameters = []

    if search:
        conditions.append("(p.name LIKE ? OR p.phone LIKE ?)")
        parameters.append(f"%{search}%")
        parameters.append(f"%{search}%")

    if status:
        conditions.append("p.status = ?")
        parameters.append(status)

    if conditions:
        query += " WHERE " + "AND ".join(conditions)

    query += " ORDER BY p.created_at"

    patients = db.execute(query, *parameters)

    return render_template("patients.html", patients=patients, search=search, status=status)


# Cadastro de Paciente
@app.route("/patients/new", methods=["GET", "POST"])
@login_required
def new_patients():

    if request.method == "POST":
        name = request.form.get("name")
        phone = request.form.get("phone")
        birth = request.form.get("birth")
        obs = request.form.get("obs")

        if not name:
            flash("Digite o nome do paciente", "danger")
            return redirect("/patients/new")
        if not phone:
            flash("Digite o telefone do paciente", "danger")
            return redirect("/patients/new")
        if not birth:
            flash("Digite a data de nascimento do paciente", "danger")
            return redirect("/patients/new")

        db.execute(
            """
            INSERT INTO patients
                (name, phone, birthday, observations, status)
            VALUES
                (?, ?, ?, ?, ?)
            """,
            name,
            phone,
            birth,
            obs,
            "waiting"
        )

        flash("Paciente cadastrado com sucesso!", "success")

        return redirect("/patients")

    return render_template("new_patients.html")

# Editar Paciente

@app.route("/patients/<int:id>/edit", methods=["GET","POST"])
@login_required
def edit_patient(id):
    patient = db.execute("""
        SELECT
            p.*,
            t.name AS therapist
        FROM patients AS p
        LEFT JOIN therapists AS t
            ON p.therapist_id = t.id
        WHERE p.id = ?
        """, id)

    if len(patient) != 1:
        flash("Paciente não encontrado", "danger")
        return redirect("/patients")

    patient = patient[0]

    if request.method == "POST": # igual ao cadastro
        name = request.form.get("name")
        phone = request.form.get("phone")
        birth = request.form.get("birth")
        status = request.form.get("status")
        obs = request.form.get("obs")

        if not name:
            flash("Digite o nome do paciente", "danger")
            return redirect(f"/patients/{id}/edit")

        if not phone:
            flash("Digite o telefone do paciente", "danger")
            return redirect(f"/patients/{id}/edit")

        if not birth:
            flash("Digite a data de nascimento do paciente", "danger")
            return redirect(f"/patients/{id}/edit")

        db.execute("""
            UPDATE patients
            SET
                name = ?,
                phone = ?,
                birthday = ?,
                status = ?,
                observations = ?
            WHERE id = ?
        """, name, phone, birth, status, obs, id)

        flash("Paciente atualizado com sucesso!", "success")
        return redirect("/patients")

    return render_template("edit_patient.html", patient=patient)

# Remover Paciente
@app.route("/patients/<int:id>/delete", methods=["POST"])
@login_required
def delete_patient(id):

    patient = db.execute("SELECT id FROM patients WHERE id = ?", id)

    if len(patient) != 1:
        flash("Paciente não encontrado.", "danger")
        return redirect("/patients")


    db.execute("DELETE FROM patients WHERE id = ?", id)

    flash("Paciente excluído com sucesso!", "success")

    return redirect("/patients")


# Terapeutas
@app.route("/therapists")
@login_required
def therapists():

    search = request.args.get("q", "").strip()

    rows = db.execute("""
        SELECT
            t.*,
            ta.weekday,
            ta.start_time,
            ta.end_time
        FROM therapists AS t
        LEFT JOIN therapists_availability AS ta
            ON t.id = ta.therapist_id
        WHERE t.name LIKE ?
            OR t.phone LIKE ?
        ORDER BY t.name, ta.weekday,ta.start_time
    """, f"%{search}%", f"%{search}%")

    therapists = {}

    for row in rows:

        therapist_id = row["id"]

        if therapist_id not in therapists:
            therapists[therapist_id] = {
                "id": row["id"],
                "name": row["name"],
                "phone": row["phone"],
                "slots": row["slots"],
                "availability": []
            }

        if row["weekday"] is not None:
            therapists[therapist_id]["availability"].append({
                "weekday": weekday_name(row["weekday"]),
                "start_time": row["start_time"],
                "end_time": row["end_time"]
            })

    therapists = list(therapists.values()) # transforma o dicionário em uma lista para o Jinja

    return render_template("therapists.html", therapists=therapists, search=search)

# Cadastro de novo Terapeuta
@app.route("/therapists/new", methods=["GET", "POST"])
@login_required
def new_therapist():
    if request.method =="POST":
        name = request.form.get("name")
        phone = request.form.get("phone")
        slots = request.form.get("slots")

        weekdays = request.form.getlist("weekday[]")
        start_times = request.form.getlist("start_time[]")
        end_times = request.form.getlist("end_time[]")

        if not name:
            flash("Digite o nome do terapeuta", "danger")
            return redirect("/therapists/new")
        if not phone:
            flash("Digite o telefone do terapeuta", "danger")
            return redirect("/therapists/new")
        if not slots:
            flash("Digite a quantidade de vagas", "danger")
            return redirect("/therapists/new")
        if not weekdays:
            flash("Adicione pelo menos uma disponibilidade", "danger")
            return redirect("/therapists/new")

        # verificando se as três listas tem a msm quantidade de elementos
        if len(weekdays) != len(start_times) or len(weekdays) != len(end_times):
            flash("Preencha corretamente todas as disponibilidades", "danger")
            return redirect("/therapists/new")

        therapist_id = db.execute("INSERT INTO therapists (name, phone, slots) VALUES (?, ?, ?)", name, phone, slots)

        for i in range(len(weekdays)):
            db. execute("""
            INSERT INTO therapists_availability
                (therapist_id, weekday, start_time, end_time)
            VALUES
                (?, ?, ?, ?)
            """, therapist_id, weekdays[i], start_times[i], end_times[i])

        flash("Terapeuta cadastrado com sucesso!", "success")

        return redirect("/therapists")

    return render_template("new_therapists.html")


# Editar terapeuta
@app.route("/therapists/<int:id>/edit", methods=["GET","POST"])
@login_required
def edit_therapists(id):
    therapist = db.execute("""
    SELECT *
    FROM therapists
    WHERE id = ?
    """, id)

    if len(therapist) != 1:
        flash("Terapeuta não encontrado", "danger")
        return redirect("/therapists")

    therapist = therapist[0]

    availability = db.execute("""
        SELECT
            weekday,
            start_time,
            end_time
        FROM therapists_availability
        WHERE therapist_id = ?
        ORDER BY weekday, start_time
    """, id)

    if request.method == "POST":
        name = request.form.get("name")
        phone = request.form.get("phone")
        slots = request.form.get("slots")

        weekdays = request.form.getlist("weekday[]")
        start_times = request.form.getlist("start_time[]")
        end_times = request.form.getlist("end_time[]")

        if not name:
            flash("Digite o nome do terapeuta", "danger")
            return redirect(f"/therapists/{id}/edit")

        if not phone:
            flash("Digite o telefone do terapeuta", "danger")
            return redirect(f"/therapists/{id}/edit")

        if not slots:
            flash("Digite o número de vagas", "danger")
            return redirect(f"/therapists/{id}/edit")

        if not weekdays:
            flash("Adicione pelo menos uma disponibilidade", "danger")
            return redirect(f"/therapists{id}/edit")

        # verifica se as disponibilidades estão completas
        if ( len(weekdays) != len(start_times) or len(weekdays) != len(end_times)):
            flash("Preencha corretamente todas as disponibilidades", "danger")
            return redirect(f"/therapists/{id}/edit")

        db.execute("""
            UPDATE therapists
            SET
                name = ?,
                phone = ?,
                slots = ?
            WHERE id = ?
        """, name, phone, slots, id)

        db.execute("""
            DELETE FROM therapists_availability
            WHERE therapist_id = ?
        """, id)


        for i in range(len(weekdays)):
            db.execute("""
                INSERT INTO therapists_availability
                    (therapist_id, weekday, start_time, end_time)
                VALUES
                    (?, ?, ?, ?)
            """, id, weekdays[i], start_times[i], end_times[i])

        flash("Terapeuta atualizado com sucesso!", "sucess")
        return redirect("/therapists")

    return render_template("edit_therapists.html", therapist=therapist, availability=availability)


# Remover Terapeuta
@app.route("/therapists/<int:id>/delete", methods=["POST"])
@login_required
def delete_therapist(id):

    therapist = db.execute ("SELECT id FROM therapists WHERE id = ?", id)

    if len(therapist) != 1:
        flash("Terapeuta não encontrado.", "danger")
        return redirect("/therapists")

    appointments = db.execute("""
        SELECT COUNT(*) AS total
        FROM appointments
        WHERE therapist_id = ?
    """, id)

    if appointments[0]["total"] > 0:
        flash("Não é possivel excluir este terapeuta, pois existem agendamentos vinculados a ele.", "danger")
        return redirect("/therapists")
    db.execute("UPDATE patients SET therapist_id = NULL WHERE therapist_id = ?", id)
    db.execute("DELETE FROM therapists_availability WHERE therapist_id = ?", id)
    db.execute("DELETE FROM therapists WHERE id = ?", id)

    flash("Terapeuta excluído com sucesso!", "success")

    return redirect("/therapists")


@app.route("/appointments/new", methods=["GET", "POST"])
@login_required
def new_appointment():

    semester_setting = db.execute("""
        SELECT setting_value
        FROM settings
        WHERE setting_name = 'current_semester'
    """)

    current_semester = semester_setting[0]["setting_value"]

    if request.method == "POST":
        patient_id = request.form.get("patient_id")
        therapist_id = request.form.get("therapist_id")
        room_id = request.form.get("room_id")
        weekday = request.form.get("weekday")
        time = request.form.get("time")

        semester = current_semester

        notes = request.form.get("notes")

        current_semester_setting = db.execute("""
            SELECT setting_value
            FROM settings
            WHERE setting_name = 'current_semester'
        """)

        current_semester = current_semester_setting[0]["setting_value"]

        if not patient_id:
            flash("Selecione o paciente.", "danger")
            return redirect("/appointments/new")

        if not therapist_id:
            flash("Selecione o terapeuta.", "danger")
            return redirect("/appointments/new")

        if not room_id:
            flash("Selecione a sala.", "danger")
            return redirect("/appointments/new")

        if not weekday:
            flash("Selecione o dia da semana", "danger")
            return redirect("/appointments/new")

        if not time:
            flash("Selecione o horário.", "danger")
            return redirect("/appointments/new")


        if weekday == "6":
            if time < "08:00" or time > "11:00" or time[3:] != "00":  # time[3:] -> tudo dps do 3° caracter
                flash("Aos sábados, o horário deve estar entre 08:00 e 11:00.", "danger")
                return redirect("/appointments/new")
        else:
            # VERIFICANDO SE O HORÁRIO É VÁLIDO
            if time < "08:00" or time > "19:00" or time[3:] != "00":  # time[3:] -> tudo dps do 3° caracter
                flash("O horário deve estar entre 08:00 e 19:00.", "danger")
                return redirect("/appointments/new")


        # VERIFICANDO SE O TERAPEUTA TEM DISPONIBILIDADE
        # NO DIA
        availability = db.execute("""
            SELECT start_time, end_time
            FROM therapists_availability
            WHERE therapist_id = ? AND weekday = ?
        """, therapist_id, weekday)

        if not availability:
            flash("O terapeuta não possui disponibilidade nesse dia.", "danger")
            return redirect("/appointments/new")

        available = False

        # NO HORÁRIO
        for item in availability:
            if item["start_time"] <= time <= item["end_time"]:
                available = True
                break

        if not available:
            flash("O terapeuta não possui disponibilidade nesse horário.", "danger")
            return redirect("/appointments/new")


        # VERIFICANDO SE CONSULTÓRIO ESTÁ DISPONIVEL
        room_busy = db.execute("""
            SELECT id
            FROM appointments
            WHERE room_id = ?
                AND weekday = ?
                AND time = ?
                AND semester = ?
        """, room_id, weekday, time, semester)

        # Se existir um id, na sala, semana, horário e semestre que foram informados pelo o usuário
        if room_busy:
            flash("A sala selecionada já está ocupada nesse dia e horário.", "danger")
            return redirect("/appointments/new")


        # VERIFICANDO SE TERAPEUTA ESTÁ DISPONIVEL
        therapist_busy = db.execute("""
            SELECT id
            FROM appointments
            WHERE therapist_id = ?
                AND weekday = ?
                AND time = ?
                AND semester = ?
        """, therapist_id, weekday, time, semester)

        if therapist_busy:
            flash("O terapeuta já possui um atendimento nesse dia e horário.", "danger")
            return redirect("/appointments/new")


        # VERIFICANDO SE PACIENTE JA TEM ATENDIMENTO AGENDADO NO MESMO HORÁRIO
        patient_busy = db.execute("""
            SELECT id
            FROM appointments
            WHERE patient_id = ?
                AND weekday = ?
                AND time = ?
                AND semester = ?
        """, patient_id, weekday, time, semester)

        if patient_busy:
            flash("O paciente já possui um atendimento nesse dia e horário.", "danger")
            return redirect("/appointments/new")


        # VERIFICANDO SE O TERAPEUTA AINDA POSSUI VAGA
        therapist_slots = db.execute("""
            SELECT slots
            FROM therapists
            WHERE id = ?
        """, therapist_id)

        appointments_count = db.execute("""
            SELECT COUNT(*) AS total
            FROM appointments
            WHERE therapist_id = ?
                AND semester = ?
        """, therapist_id, semester)

        if appointments_count[0]["total"] >= therapist_slots[0]["slots"]:
            flash("O terapeuta já atingiu o número máximo de vagas para este semestre.", "danger")
            return redirect("/appointments/new")

        db.execute("""
            INSERT INTO appointments (
                patient_id,
                therapist_id,
                room_id,
                weekday,
                time,
                semester,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, patient_id, therapist_id, room_id, weekday, time, semester, notes)

        db.execute("""
            UPDATE patients
            SET
                status = 'assigned',
                therapist_id = ?
            WHERE id = ?
        """, therapist_id, patient_id)

        flash("Agendamento realizado com sucesso!", "success")
        return redirect("/appointments")

    weekday_selected = request.args.get("weekday")
    time_selected = request.args.get("time")
    room_selected = request.args.get("room_id")
    therapist_selected = request.args.get("therapist_id")


    # Busca todos os pacientes
    patients = db.execute("""
        SELECT id, name
        FROM patients
        ORDER BY name
    """)

    # Buscar todas as salas
    rooms = db.execute("""
        SELECT id, name
        FROM rooms
        ORDER BY name
    """)

    # Busca todos os terapeutas
    therapists = db.execute("""
        SELECT id, name, slots
        FROM therapists
        ORDER BY name
    """)

    # Busca todas as disponibilidades dos terapeutas
    availability = db.execute("""
        SELECT therapist_id, weekday, start_time, end_time
        FROM therapists_availability
        ORDER BY therapist_id, weekday, start_time
    """)

    return render_template("new_appointments.html", patients=patients, rooms=rooms, therapists=therapists, availability=availability, weekday_selected=weekday_selected, time_selected=time_selected, room_selected=room_selected, therapist_selected=therapist_selected, current_semester=current_semester)


@app.route("/appointments")
@login_required
def appointments():

    weekday_selected = request.args.get("weekday", "").strip()
    therapist_selected = request.args.get("therapist_id", "").strip()
    room_selected = request.args.get("room_id", "").strip()

    semester_setting = db.execute("""
        SELECT setting_value
        FROM settings
        WHERE setting_name = 'current_semester'
    """)

    current_semester = semester_setting[0]["setting_value"]

    weekday_times = [
    "08:00",
    "09:00",
    "10:00",
    "11:00",
    "12:00",
    "13:00",
    "14:00",
    "15:00",
    "16:00",
    "17:00",
    "18:00",
    "19:00"
    ]

    saturday_times = [
        "08:00",
        "09:00",
        "10:00",
        "11:00"
    ]

    weekdays = [1, 2, 3, 4, 5, 6]

    if weekday_selected:
        weekdays_to_show = [int(weekday_selected)]
    else:
        weekdays_to_show = weekdays

    rooms = db.execute("""
        SELECT id, name
        FROM rooms
        ORDER BY name
    """)
    if room_selected:
        rooms_to_show = [
            room for room in rooms
            if str(room["id"]) == room_selected
        ]
    else:
        rooms_to_show = rooms

    therapists = db.execute("""
        SELECT id, name
        FROM therapists
        ORDER BY name
    """)

    therapist_availability = db.execute("""
        SELECT
            t.id,
            t.name,
            t.slots,
            ta.weekday,
            ta.start_time,
            ta.end_time
        FROM therapists AS t
        JOIN therapists_availability AS ta
            ON t.id = ta.therapist_id
        ORDER BY t.name, ta.weekday, ta.start_time
    """)

    therapist_appointments = db.execute("""
        SELECT
            therapist_id,
            COUNT(*) AS total
        FROM appointments
        WHERE semester = ?
        GROUP BY therapist_id
    """, current_semester)

    if therapist_selected:

        appointments = db.execute("""
            SELECT
                a.id,
                a.weekday,
                a.time,
                a.semester,
                a.notes,
                r.name AS room_name,
                t.name AS therapist_name,
                p.name AS patient_name
            FROM appointments AS a
            JOIN rooms AS r
                ON a.room_id = r.id
            JOIN therapists AS t
                ON a.therapist_id = t.id
            JOIN patients AS p
                ON a.patient_id = p.id
            WHERE a.therapist_id = ?
                AND a.semester = ?
            ORDER BY a.weekday, a.time, r.name
        """, therapist_selected, current_semester)

    else:

        appointments = db.execute("""
            SELECT
                a.id,
                a.weekday,
                a.time,
                a.semester,
                a.notes,
                r.name AS room_name,
                t.name AS therapist_name,
                p.name AS patient_name
            FROM appointments AS a
            JOIN rooms AS r
                ON a.room_id = r.id
            JOIN therapists AS t
                ON a.therapist_id = t.id
            JOIN patients AS p
                ON a.patient_id = p.id
            WHERE a.semester = ?
            ORDER BY a.weekday, a.time, r.name
        """, current_semester)

    schedule = []

    for weekday in weekdays_to_show:

        if weekday == 6:
            times = saturday_times
        else:
            times = weekday_times

        for time in times:

            # Quando um terapeuta foi selecionado,
            # verifica se ele possui disponibilidade nesse dia e horário
            if therapist_selected:

                therapist_available = False

                for therapist in therapist_availability:

                    if str(therapist["id"]) == therapist_selected:
                        if (
                            therapist["weekday"] == weekday
                            and therapist["start_time"] <= time <= therapist["end_time"]
                        ):
                            therapist_available = True
                            break

                if not therapist_available:
                    continue

            for room in rooms_to_show:

                can_schedule = False

                for therapist in therapist_availability:

                    if therapist_selected and str(therapist["id"]) != therapist_selected:
                        continue

                    if therapist["weekday"] == weekday:
                        if therapist["start_time"] <= time <= therapist["end_time"]:

                            total = 0

                            for item in therapist_appointments:
                                if item["therapist_id"] == therapist["id"]:
                                    total = item["total"]
                                    break

                            if total < therapist["slots"]:
                                can_schedule = True
                                break

                schedule.append({
                    "weekday": weekday,
                    "time": time,
                    "room_id": room["id"],
                    "room_name": room["name"],
                    "can_schedule": can_schedule
                })

    for slot in schedule:

        for appointment in appointments:

            if(slot["weekday"] == appointment["weekday"] and slot["time"] == appointment["time"] and slot["room_name"] == appointment["room_name"]):
                slot["appointment"] = appointment
                break

        if "appointment" not in slot:
            slot["appointment"] = None


    return render_template("appointments.html", appointments=appointments, times=times, weekdays=weekdays, rooms=rooms, schedule=schedule, weekday_selected=weekday_selected,  therapist_selected=therapist_selected,room_selected=room_selected, therapists=therapists)

@app.route("/appointments/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_appointment(id):

    appointment = db.execute("""
        SELECT *
        FROM appointments
        WHERE id = ?
    """, id)

    if not appointment:
        flash("Agendamento não encontrado.", "danger")
        return redirect("/appointments")

    appointment = appointment[0]

    patients = db.execute("SELECT id, name FROM patients ORDER BY name")

    therapists = db.execute("SELECT id, name FROM therapists ORDER BY name")

    rooms = db.execute("SELECT id, name FROM rooms ORDER BY name")


    if request.method == "POST":

        patient_id = request.form.get("patient_id")
        therapist_id = request.form.get("therapist_id")
        room_id = request.form.get("room_id")
        weekday = request.form.get("weekday")
        time = request.form.get("time")
        semester = request.form.get("semester")
        notes = request.form.get("notes")

        if not patient_id or not therapist_id or not room_id or not weekday or not time or not semester:
            flash("Preencha todos os campos obrigatórios.", "danger")
            return redirect(f"/appointments/{id}/edit")

        if time < "08:00" or time > "19:00" or time[3:] != "00":
            flash("O horário deve estar entre 08:00 e 19:00.","danger")
            return redirect(f"/appointments/{id}/edit")

        availability = db.execute("""
            SELECT start_time, end_time
            FROM therapists_availability
            WHERE therapist_id = ?
                AND weekday = ?
        """, therapist_id, weekday)

        if not availability:
            flash("O terapeuta não possui disponibilidade nesse dia.", "danger")
            return redirect(f"/appointments/{id}/edit")

        available = False

        for item in availability:
            if item["start_time"] <= time <= item["end_time"]:
                available = True
                break
        if not available:
            flash("O horário escolhido não está dentro da disponibilidade do terapeuta.", "danger")
            return redirect(f"/appointments/{id}/edit")


        room_busy = db.execute("""
            SELECT id
            FROM appointments
            WHERE room_id = ?
                AND weekday = ?
                AND time = ?
                AND semester = ?
                AND id != ?
        """, room_id, weekday, time, semester, id)

        if room_busy:
            flash("A sala selecionada já está ocupada nesse dia e horário.", "danger")
            return redirect(f"/appointments/{id}/edit")


        therapist_busy = db.execute("""
            SELECT id
            FROM appointments
            WHERE therapist_id = ?
                AND weekday = ?
                AND time = ?
                AND semester = ?
                AND id != ?
        """, therapist_id, weekday, time, semester, id)

        if therapist_busy:
            flash("O terapeuta selecionado já possui atendimento nesse dia e horário.", "danger")
            return redirect(f"/appointments/{id}/edit")

        therapist_slots = db.execute("""
            SELECT slots
            FROM therapists
            WHERE id = ?
        """, therapist_id)

        appointments_count = db.execute("""
            SELECT COUNT(*) AS total
            FROM appointments
            WHERE therapist_id = ?
                AND semester = ?
                AND id != ?
        """, therapist_id, semester, id)

        if appointments_count[0]["total"] >= therapist_slots[0]["slots"]:
            flash("O terapeuta já atingiu o número máximo de vagas para este semestre.", "danger")
            return redirect(f"/appointments/{id}/edit")


        patient_busy = db.execute("""
            SELECT id
            FROM appointments
            WHERE patient_id = ?
                AND weekday = ?
                AND time = ?
                AND semester = ?
                AND id != ?
        """, patient_id, weekday, time, semester, id)

        if patient_busy:
            flash("O paciente já possui um atendimento nesse dia e horário.", "danger")
            return redirect(f"/appointments/{id}/edit")

        db.execute("""
            UPDATE appointments
            SET
                patient_id = ?,
                therapist_id = ?,
                room_id = ?,
                weekday = ?,
                time = ?,
                semester = ?,
                notes = ?
            WHERE id = ?
        """, patient_id, therapist_id, room_id, weekday, time, semester, notes, id)

        flash("Agendamento atualizado com sucesso!", "success")
        return redirect("/appointments")

    return render_template("edit_appointments.html", appointment=appointment, patients=patients, therapists=therapists, rooms=rooms)

@app.route("/appointments/<int:id>/delete")
@login_required
def delete_appointment(id):

    appointment = db.execute("""
        SELECT patient_id, semester
        FROM appointments
        WHERE id = ?
    """, id)

    if not appointment:
        flash("Agendamento não encontrado.", "danger")
        return redirect("/appointments")

    patient_id = appointment[0]["patient_id"]
    semester = appointment[0]["semester"]

    db.execute("""
        DELETE FROM appointments
        WHERE id = ?
    """, id)

    remaining = db.execute("""
        SELECT id
        FROM appointments
        WHERE patient_id = ?
          AND semester = ?
    """, patient_id, semester)

    if not remaining:
        db.execute("""
            UPDATE patients
            SET
                status = 'waiting',
                therapist_id = NULL
            WHERE id = ?
        """, patient_id)

    flash("Agendamento excluído com sucesso!", "success")
    return redirect("/appointments")
