from flask import Flask, request, jsonify
from mysql.connector import connect, Error
import os

app = Flask(__name__)

# --- Configuración de Base de Datos (MySQL) ---
# Usamos variables de entorno, necesarias para Docker Compose
DB_HOST = os.getenv("DB_HOST", "db")
DB_USER = os.getenv("DB_USER", "tickets_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "tickets_pass")
DB_NAME = os.getenv("DB_NAME", "tickets_db")

def get_connection():
    """Establece y devuelve la conexión a MySQL."""
    try:
        return connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
    except Error as e:
        print(f"[DB] Error de conexión: {e}")
        # En un sistema real, se usaría un mecanismo de retry
        raise

def bad_request(msg: str, status: int = 400):
    """Genera una respuesta de error JSON."""
    return jsonify({"error": msg}), status

def get_instance_id():
    """Obtiene el ID del contenedor/instancia (HOSTNAME)."""
    return os.getenv("HOSTNAME", "instance_unknown")

# --- Endpoints Generales ---

@app.get("/health")
def health():
    """Endpoint para Balanceador de Carga: chequeo de salud."""
    return jsonify({"status": "ok", "instance_id": get_instance_id()}), 200

# --- Endpoints de Tickets ---

@app.post("/tickets")
def create_ticket():
    """
    Ruta: /tickets (POST)
    Funcionalidad: Ingreso de tickets.
    JSON Request: client_id (int), subject (str), description (str), priority (str)
    """
    if not request.is_json:
        return bad_request("Content-Type debe ser application/json")

    data = request.get_json(silent=True) or {}

    # 1. Validación y Extracción de datos
    try:
        client_id = int(data.get("client_id"))
        subject = str(data.get("asunto")).strip()
        description = str(data.get("descripcion")).strip()
        priority = str(data.get("prioridad")).strip()

        if not all([client_id, subject, description, priority]):
            return bad_request("Faltan campos requeridos: client_id, asunto, descripcion, prioridad.")
        if client_id <= 0:
            return bad_request("client_id debe ser un entero positivo.")

    except (ValueError, TypeError):
        return bad_request("client_id debe ser un número entero.")
    except Exception:
        return bad_request("Error al procesar el cuerpo del JSON.")

    # 2. Inserción en Base de Datos
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        sql = """
        INSERT INTO ticket (client_id, subject, description, priority)
        VALUES (%s, %s, %s, %s)
        """
        cursor.execute(sql, (client_id, subject, description, priority))
        conn.commit()
        
        ticket_id = cursor.lastrowid
        cursor.close()

        # 3. Respuesta Exitosa
        response_data = {
            "id": ticket_id,
            "client_id": client_id,
            "asunto": subject,
            "descripcion": description,
            "prioridad": priority,
            "id_balanceador": get_instance_id(), # Requerimiento: ID Balanceador
        }
        print(f"Nuevo ticket creado: {ticket_id}")
        return jsonify(response_data), 201

    except Error as e:
        print(f"[DB] Error al insertar ticket: {e}")
        return bad_request("Error en la base de datos al crear ticket.", 500)
    finally:
        if conn and conn.is_connected():
            conn.close()

@app.get("/tickets")
def get_all_tickets():
    """Ruta: /tickets (GET). Recupera todos los tickets."""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        sql = "SELECT id, client_id, subject, description, priority FROM ticket"
        cursor.execute(sql)
        rows = cursor.fetchall()
        cursor.close()

        tickets = []
        for r in rows:
            tickets.append({
                "id": r[0],
                "client_id": r[1],
                "asunto": r[2],
                "descripcion": r[3],
                "prioridad": r[4],
            })
        
        # Respuesta Exitosa
        return jsonify({
            "tickets": tickets,
            "id_balanceador": get_instance_id(),
        }), 200

    except Error as e:
        print(f"[DB] Error al recuperar tickets: {e}")
        return bad_request("Error en la base de datos al recuperar tickets.", 500)
    finally:
        if conn and conn.is_connected():
            conn.close()

@app.get("/tickets/<int:ticket_id>")
def get_ticket_by_id(ticket_id: int):
    """Ruta: /tickets/{id} (GET). Recupera un solo ticket."""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        sql = "SELECT id, client_id, subject, description, priority FROM ticket WHERE id = %s"
        cursor.execute(sql, (ticket_id,))
        row = cursor.fetchone()
        cursor.close()

        if not row:
            return bad_request(f"No se encontró ticket con ID {ticket_id}.", 404)
        
        # Respuesta Exitosa
        ticket = {
            "id": row[0],
            "client_id": row[1],
            "asunto": row[2],
            "descripcion": row[3],
            "prioridad": row[4],
            "id_balanceador": get_instance_id(),
        }
        return jsonify(ticket), 200

    except Error as e:
        print(f"[DB] Error al recuperar ticket por ID: {e}")
        return bad_request("Error en la base de datos al recuperar el ticket.", 500)
    finally:
        if conn and conn.is_connected():
            conn.close()

if __name__ == "__main__":
    # Usar puerto 5000 para el contenedor
    app.run(host="0.0.0.0", port=5000)