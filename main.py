from fastapi import FastAPI, Query, Response
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI()

# ------------------------
# DATA STORAGE
# ------------------------

doctors = [
    {"id": 1, "name": "Dr. Sharma", "specialization": "Cardiology", "available": True},
    {"id": 2, "name": "Dr. Mehta", "specialization": "Dermatology", "available": True},
    {"id": 3, "name": "Dr. Khan", "specialization": "Neurology", "available": False},
]

appointments = []
appointment_counter = 1

# ------------------------
# Q1 — HOME
# ------------------------

@app.get("/")
def home():
    return {"message": "Welcome to Medical Appointment System"}

# ------------------------
# Q2 — GET ALL
# ------------------------

@app.get("/doctors")
def get_doctors():
    return {"total": len(doctors), "data": doctors}

# ------------------------
# Q5 — SUMMARY (MUST BE ABOVE /{id})
# ------------------------

@app.get("/doctors/summary")
def summary():
    total = len(doctors)
    available = len([d for d in doctors if d["available"]])
    return {"total": total, "available": available}

# ------------------------
# Q10 — FILTER
# ------------------------

def filter_logic(specialization=None, available=None):
    result = doctors

    if specialization is not None:
        result = [d for d in result if d["specialization"].lower() == specialization.lower()]

    if available is not None:
        result = [d for d in result if d["available"] == available]

    return result


@app.get("/doctors/filter")
def filter_doctors(specialization: Optional[str] = None, available: Optional[bool] = None):
    result = filter_logic(specialization, available)
    return {"total": len(result), "data": result}

# ------------------------
# Q16 — SEARCH
# ------------------------

@app.get("/doctors/search")
def search(keyword: str):
    result = [
        d for d in doctors
        if keyword.lower() in d["name"].lower()
        or keyword.lower() in d["specialization"].lower()
    ]

    if not result:
        return {"message": "No doctors found"}

    return {"total": len(result), "data": result}

# ------------------------
# Q17 — SORT
# ------------------------

@app.get("/doctors/sort")
def sort(sort_by: str = "name", order: str = "asc"):
    if sort_by not in ["name", "specialization"]:
        return {"error": "Invalid sort_by"}

    if order not in ["asc", "desc"]:
        return {"error": "Invalid order"}

    data = sorted(doctors, key=lambda x: x[sort_by])

    if order == "desc":
        data.reverse()

    return {"data": data}

# ------------------------
# Q18 — PAGINATION
# ------------------------

@app.get("/doctors/page")
def paginate(page: int = 1, limit: int = 2):
    start = (page - 1) * limit
    data = doctors[start:start + limit]

    total = len(doctors)
    total_pages = (total + limit - 1) // limit

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "data": data
    }

# ------------------------
# Q20 — BROWSE (COMBINED)
# ------------------------

@app.get("/doctors/browse")
def browse(
    keyword: Optional[str] = None,
    sort_by: str = "name",
    order: str = "asc",
    page: int = 1,
    limit: int = 2
):
    data = doctors

    # filter
    if keyword:
        data = [
            d for d in data
            if keyword.lower() in d["name"].lower()
            or keyword.lower() in d["specialization"].lower()
        ]

    # sort
    data = sorted(data, key=lambda x: x[sort_by])
    if order == "desc":
        data.reverse()

    # pagination
    start = (page - 1) * limit
    paginated = data[start:start + limit]

    total = len(data)
    total_pages = (total + limit - 1) // limit

    return {
        "total": total,
        "total_pages": total_pages,
        "data": paginated
    }

# ------------------------
# Q3 — GET BY ID
# ------------------------

@app.get("/doctors/{doctor_id}")
def get_doctor(doctor_id: int):
    for d in doctors:
        if d["id"] == doctor_id:
            return d
    return {"error": "Doctor not found"}

# ------------------------
# Q6 + Q9 — PYDANTIC MODEL
# ------------------------

class AppointmentRequest(BaseModel):
    patient_name: str = Field(..., min_length=2)
    doctor_id: int = Field(..., gt=0)
    problem: str = Field(..., min_length=5)
    type: str = "offline"   # extended field

# ------------------------
# Q7 — HELPER FUNCTION
# ------------------------

def find_doctor(doctor_id):
    for d in doctors:
        if d["id"] == doctor_id:
            return d
    return None

def calculate_fee(type):
    return 500 if type == "online" else 300

# ------------------------
# Q8 — POST APPOINTMENT
# ------------------------

@app.post("/appointments")
def create_appointment(data: AppointmentRequest):
    global appointment_counter

    doctor = find_doctor(data.doctor_id)

    if not doctor:
        return {"error": "Doctor not found"}

    if not doctor["available"]:
        return {"error": "Doctor not available"}

    appointment = {
        "id": appointment_counter,
        "patient": data.patient_name,
        "doctor": doctor["name"],
        "problem": data.problem,
        "type": data.type,
        "fee": calculate_fee(data.type),
        "status": "booked"
    }

    appointments.append(appointment)
    appointment_counter += 1

    return appointment

# ------------------------
# Q4 — GET APPOINTMENTS
# ------------------------

@app.get("/appointments")
def get_appointments():
    return {"total": len(appointments), "data": appointments}

# ------------------------
# Q11 — ADD DOCTOR (201 + DUPLICATE)
# ------------------------

class NewDoctor(BaseModel):
    name: str
    specialization: str


@app.post("/doctors", status_code=201)
def add_doctor(data: NewDoctor):
    for d in doctors:
        if d["name"].lower() == data.name.lower():
            return {"error": "Doctor already exists"}

    new = {
        "id": len(doctors) + 1,
        "name": data.name,
        "specialization": data.specialization,
        "available": True
    }

    doctors.append(new)
    return new

# ------------------------
# Q12 — UPDATE
# ------------------------

@app.put("/doctors/{doctor_id}")
def update_doctor(doctor_id: int, specialization: Optional[str] = None, available: Optional[bool] = None):
    doctor = find_doctor(doctor_id)

    if not doctor:
        return {"error": "Doctor not found"}

    if specialization is not None:
        doctor["specialization"] = specialization

    if available is not None:
        doctor["available"] = available

    return doctor

# ------------------------
# Q13 — DELETE
# ------------------------

@app.delete("/doctors/{doctor_id}")
def delete_doctor(doctor_id: int):
    doctor = find_doctor(doctor_id)

    if not doctor:
        return {"error": "Doctor not found"}

    if not doctor["available"]:
        return {"error": "Cannot delete unavailable doctor"}

    doctors.remove(doctor)
    return {"message": "Deleted"}

# ------------------------
# Q14 — WORKFLOW STEP
# ------------------------

@app.post("/appointments/confirm/{appointment_id}")
def confirm(appointment_id: int):
    for a in appointments:
        if a["id"] == appointment_id:
            a["status"] = "confirmed"
            return a
    return {"error": "Not found"}

# ------------------------
# Q15 — FULL WORKFLOW
# ------------------------

@app.delete("/appointments/{appointment_id}")
def delete_appointment(appointment_id: int):
    for a in appointments:
        if a["id"] == appointment_id:
            appointments.remove(a)
            return {"message": "Deleted"}
    return {"error": "Not found"}

# ------------------------
# Q19 — SECONDARY SEARCH
# ------------------------

@app.get("/appointments/search")
def search_appointments(name: str):
    result = [a for a in appointments if name.lower() in a["patient"].lower()]
    return {"total": len(result), "data": result}

@app.get("/appointments/page")
def paginate_appointments(page: int = 1, limit: int = 2):
    start = (page - 1) * limit
    data = appointments[start:start + limit]
    return {"data": data}