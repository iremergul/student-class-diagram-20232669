import unittest

from student import Course, Student


class TestStudent(unittest.TestCase):
    def test_enroll_prevents_duplicate_course_code(self):
        student = Student("S001", "Alex")
        mth101 = Course("MTH101", "Mathematics I")
        mth102 = Course("MTH102", "Mathematics II")
        duplicate_mth101 = Course("MTH101", "Introduction to Mathematics")

        student.enroll(mth101)
        student.enroll(mth102)
        self.assertEqual(student.get_courses(), (mth101, mth102))

        student.enroll(duplicate_mth101)
        self.assertEqual(student.get_courses(), (mth101, mth102))


if __name__ == "__main__":
    unittest.main()
