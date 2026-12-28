"""Local JSON API for the Student and Course classes."""

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote, urlsplit

from student import Course, Student


HOST = "127.0.0.1"
PORT = 8000


class APIError(Exception):
    def __init__(self, status, message, allowed_methods=None):
        super().__init__(message)
        self.status = status
        self.allowed_methods = allowed_methods


def student_data(student):
    return {
        "student_id": student.student_id,
        "name": student.name,
        "courses": [asdict(course) for course in student.get_courses()],
    }


class StudentHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.handle_request("GET")

    def do_POST(self):
        self.handle_request("POST")

    def do_PUT(self):
        self.handle_request("PUT")

    def do_DELETE(self):
        self.handle_request("DELETE")

    def handle_request(self, method):
        allowed_methods = None
        try:
            path = urlsplit(self.path).path.strip("/")
            parts = [unquote(part) for part in path.split("/")]
            status, data = self.route(method, parts)
        except APIError as error:
            status, data = error.status, {"error": str(error)}
            allowed_methods = error.allowed_methods
        except ValueError:
            status, data = 400, {"error": "Invalid request URL."}

        body = b"" if status == 204 else json.dumps(data).encode("utf-8")
        self.send_response(status)
        if allowed_methods:
            self.send_header("Allow", allowed_methods)
        if status != 204:
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def route(self, method, parts):
        students = self.server.students

        if parts == ["students"]:
            if method == "GET":
                return 200, [student_data(student) for student in students.values()]
            if method == "POST":
                student_id, name = self.read_fields("student_id", "name")
                if "/" in student_id or student_id in {".", ".."}:
                    raise APIError(400, "Invalid student ID.")
                if student_id in students:
                    raise APIError(409, "That student ID is already in use.")
                student = students[student_id] = Student(student_id, name)
                return 201, student_data(student)
            raise APIError(405, "Use GET or POST on /students.", "GET, POST")

        if (
            parts[0] != "students"
            or len(parts) not in (2, 3)
            or (len(parts) == 3 and parts[2] != "courses")
        ):
            raise APIError(404, "Endpoint not found.")

        student_id = parts[1]
        student = students.get(student_id)
        if student is None:
            raise APIError(404, "Student not found.")

        if len(parts) == 3:
            if method == "GET":
                return 200, [asdict(course) for course in student.get_courses()]
            if method == "POST":
                code, title = self.read_fields("code", "title")
                count = len(student.get_courses())
                student.enroll(Course(code, title))
                if len(student.get_courses()) == count:
                    raise APIError(409, "The student is already enrolled in that course.")
                return 201, asdict(student.get_courses()[-1])
            raise APIError(405, "Use GET or POST on the courses endpoint.", "GET, POST")

        if method == "GET":
            return 200, student_data(student)
        if method == "PUT":
            student.name, = self.read_fields("name")
            return 200, student_data(student)
        if method == "DELETE":
            del students[student_id]
            return 204, None
        raise APIError(405, "Use GET, PUT, or DELETE on a student.", "GET, PUT, DELETE")

    def read_fields(self, *fields):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise APIError(400, "Invalid Content-Length.") from error
        if length > 16_384:
            raise APIError(413, "Request body is too large.")
        if length <= 0:
            raise APIError(400, "A JSON request body is required.")
        try:
            data = json.loads(self.rfile.read(length))
        except (ValueError, RecursionError) as error:
            raise APIError(400, "Send a valid JSON object.") from error
        if not isinstance(data, dict):
            raise APIError(400, "Send a valid JSON object.")

        values = []
        for field in fields:
            value = data.get(field)
            if not isinstance(value, str) or not value.strip():
                raise APIError(400, f"{field} must be a non-empty string.")
            values.append(value.strip())
        return values


class StudentServer(HTTPServer):
    def __init__(self, address=(HOST, PORT)):
        super().__init__(address, StudentHandler)
        self.students = {}


if __name__ == "__main__":
    with StudentServer() as server:
        print(f"Student API running at http://{HOST}:{PORT}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
