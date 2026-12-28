"""Tkinter client for the local Student API."""

import json
import tkinter as tk
from tkinter import messagebox, ttk
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from api import HOST, PORT


class StudentGUI(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=16)
        self.pack(fill="both", expand=True)
        self.student_id = tk.StringVar()
        self.name = tk.StringVar()
        self.code = tk.StringVar()
        self.title = tk.StringVar()
        self.status = tk.StringVar()

        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True)
        records = ttk.Frame(tabs, padding=12)
        diagram = ttk.Frame(tabs, padding=16)
        tabs.add(records, text="Student records")
        tabs.add(diagram, text="Class diagram")

        forms = ttk.Frame(records)
        forms.pack(fill="x")
        student_form = ttk.LabelFrame(forms, text="Student", padding=8)
        student_form.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.add_field(student_form, "Student ID", self.student_id, 0)
        self.add_field(student_form, "Name", self.name, 1)
        ttk.Button(student_form, text="Add", command=self.add_student).grid(row=2, column=0)
        ttk.Button(student_form, text="Rename", command=self.rename_student).grid(row=2, column=1)

        course_form = ttk.LabelFrame(forms, text="Course enrollment", padding=8)
        course_form.pack(side="left", fill="both", expand=True)
        self.add_field(course_form, "Code", self.code, 0)
        self.add_field(course_form, "Title", self.title, 1)
        ttk.Button(course_form, text="Enroll selected student", command=self.enroll).grid(
            row=2, column=0, columnspan=2, sticky="w"
        )

        table = ttk.Frame(records)
        table.pack(fill="both", expand=True, pady=10)
        columns = ("id", "name", "courses")
        self.students = ttk.Treeview(table, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in zip(columns, ("Student ID", "Name", "Courses"), (95, 155, 340)):
            self.students.heading(column, text=heading)
            self.students.column(column, width=width)
        self.students.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.students.yview)
        scrollbar.pack(side="right", fill="y")
        self.students.configure(yscrollcommand=scrollbar.set)
        self.students.bind("<<TreeviewSelect>>", self.show_selection)

        actions = ttk.Frame(records)
        actions.pack(fill="x")
        ttk.Button(actions, text="Refresh", command=self.refresh).pack(side="left")
        ttk.Button(actions, text="Clear form", command=self.clear).pack(side="left", padx=8)
        ttk.Button(actions, text="Delete selected", command=self.delete_student).pack(side="right")
        ttk.Label(records, textvariable=self.status, wraplength=560).pack(fill="x", pady=(8, 0))

        self.draw_diagram(diagram)
        self.refresh()

    @staticmethod
    def add_field(parent, label, variable, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=3)
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky="ew", pady=3)
        parent.columnconfigure(1, weight=1)

    @staticmethod
    def draw_diagram(parent):
        canvas = tk.Canvas(parent, width=630, height=235, background="#f5f7fb", highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        canvas.create_line(297, 124, 392, 124, fill="#344b65", width=2)
        canvas.create_text(344, 105, text="enrolls in", fill="#344b65")
        canvas.create_text(380, 140, text="0..*", fill="#344b65")
        for x, width, name, fields, methods in (
            (12, 285, "Student", "+ student_id: str\n+ name: str\n- _courses: list[Course]",
             "+ enroll(course: Course) -> None\n+ get_courses() -> tuple[Course, ...]"),
            (392, 208, "Course", "+ code: str\n+ title: str", ""),
        ):
            bottom = 194 if methods else 144
            canvas.create_rectangle(x, 44, x + width, bottom, fill="white", outline="#344b65")
            canvas.create_rectangle(x, 44, x + width, 76, fill="#dbe8f9", outline="#344b65")
            canvas.create_text(x + width / 2, 60, text=name, font=("TkDefaultFont", 11, "bold"))
            canvas.create_text(x + 10, 87, text=fields, anchor="nw", font="TkFixedFont")
            if methods:
                canvas.create_line(x, 141, x + width, 141, fill="#344b65")
                canvas.create_text(x + 10, 152, text=methods, anchor="nw", font="TkFixedFont")

    def request(self, method, path, data=None):
        body = json.dumps(data).encode("utf-8") if data is not None else None
        request = Request(
            f"http://{HOST}:{PORT}{path}", data=body, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=2) as response:
                result = response.read()
                return json.loads(result) if result else True
        except HTTPError as error:
            with error:
                try:
                    message = json.load(error).get("error", str(error))
                except (ValueError, AttributeError):
                    message = str(error)
            self.status.set(message)
        except (URLError, OSError):
            self.status.set("Could not reach the API. Run python api.py, then click Refresh.")
        except ValueError:
            self.status.set("The API returned an invalid response.")
        return None

    def refresh(self, selected_id=None, message=None):
        records = self.request("GET", "/students")
        if records is None:
            return
        self.students.delete(*self.students.get_children())
        for record in records:
            courses = ", ".join(f"{course['code']} ({course['title']})" for course in record["courses"])
            self.students.insert(
                "", "end", iid=record["student_id"], values=(record["student_id"], record["name"], courses)
            )
        if selected_id is not None and self.students.exists(selected_id):
            self.students.selection_set(selected_id)
            self.students.see(selected_id)
        self.status.set(message or f"{len(records)} student(s)")

    def show_selection(self, _event):
        selection = self.students.selection()
        if selection:
            student_id = selection[0]
            self.student_id.set(student_id)
            self.name.set(self.students.set(student_id, "name"))

    def clear(self):
        self.students.selection_remove(*self.students.selection())
        for variable in (self.student_id, self.name, self.code, self.title):
            variable.set("")

    def selected_student(self):
        selection = self.students.selection()
        if selection:
            return selection[0]
        self.status.set("Select a student from the table first.")
        return None

    def add_student(self):
        record = self.request("POST", "/students", {"student_id": self.student_id.get(), "name": self.name.get()})
        if record is not None:
            self.refresh(record["student_id"], "Student added.")

    def rename_student(self):
        student_id = self.selected_student()
        if student_id is not None:
            record = self.request("PUT", f"/students/{quote(student_id, safe='')}", {"name": self.name.get()})
            if record is not None:
                self.refresh(student_id, "Student renamed.")

    def enroll(self):
        student_id = self.selected_student()
        if student_id is not None:
            course = self.request("POST", f"/students/{quote(student_id, safe='')}/courses", {
                "code": self.code.get(), "title": self.title.get(),
            })
            if course is not None:
                self.code.set("")
                self.title.set("")
                self.refresh(student_id, "Course enrollment added.")

    def delete_student(self):
        student_id = self.selected_student()
        if student_id is not None and messagebox.askyesno("Delete student", f"Delete student {student_id}?"):
            if self.request("DELETE", f"/students/{quote(student_id, safe='')}"):
                self.clear()
                self.refresh(message="Student deleted.")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Student and Course Manager")
    root.minsize(715, 430)
    StudentGUI(root)
    root.mainloop()
