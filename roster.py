"""Manual enrolment of students into a class by their teacher."""
import secrets

MAX_NAMES_PER_BATCH = 60


def parse_student_names(text, normalize_name):
    """One name per line; blank lines and repeated names are dropped."""
    names, seen = [], set()
    for line in (text or "").splitlines():
        name = " ".join(line.split())
        key = normalize_name(name)
        if key and key not in seen:
            seen.add(key)
            names.append(name)
    return names


def generate_pin():
    return f"{secrets.randbelow(10**6):06d}"


def add_student_to_class(supabase, class_id, name, hash_pin, normalize_name, link_existing=False):
    """Return (status, pin). Status: created, linked, already or exists.

    An existing account is only linked when the teacher asks for it, because
    another person may have registered with the same name.
    """
    name_key = normalize_name(name)
    found = supabase.table("students").select("id").eq("name_key", name_key).execute()
    pin = None

    if found.data:
        student_id = found.data[0]["id"]
        member = (
            supabase.table("class_students")
            .select("student_id")
            .eq("class_id", class_id)
            .eq("student_id", student_id)
            .execute()
        )
        if member.data:
            return "already", None
        if not link_existing:
            return "exists", None
        status = "linked"
    else:
        pin = generate_pin()
        created = supabase.table("students").insert({
            "name": name,
            "name_key": name_key,
            "pin_hash": hash_pin(pin),
        }).execute()
        if not created.data:
            raise RuntimeError("تعذر إنشاء حساب التلميذ.")
        student_id = created.data[0]["id"]
        status = "created"

    supabase.table("class_students").insert({
        "class_id": class_id,
        "student_id": student_id,
    }).execute()
    return status, pin
