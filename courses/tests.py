from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Subject, Course, Enrollment, Resource
from datetime import date
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError

User = get_user_model()


class SubjectModelTests(TestCase):
    """Test cases for Subject model"""

    def setUp(self):
        self.subject = Subject.objects.create(
            name='Mathematics',
            desc='Math courses'
        )

    def test_subject_creation(self):
        """Test creating a subject is successful"""
        self.assertEqual(self.subject.name, 'Mathematics')
        self.assertEqual(self.subject.desc, 'Math courses')

    def test_subject_str_representation(self):
        """Test __str__ method"""
        self.assertEqual(str(self.subject), 'Mathematics')

    def test_subject_name_unique(self):
        """Test that subject name must be unique"""
        with self.assertRaises(IntegrityError):
            Subject.objects.create(
                name='Mathematics',  # Duplicate name
                desc='Different description'
            )


class CourseModelTests(TestCase):
    """Test cases for Course model"""

    def setUp(self):
        self.subject = Subject.objects.create(
            name='Mathematics',
            desc='Math courses'
        )
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            first_name='Jane',
            last_name='Smith',
            user_type=2
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            first_name='John',
            last_name='Doe',
            user_type=1
        )
        self.course = Course.objects.create(
            subject=self.subject,
            teacher=self.teacher
        )

    def test_course_creation(self):
        """Test creating a course is successful"""
        self.assertEqual(self.course.subject, self.subject)
        self.assertEqual(self.course.teacher, self.teacher)

    def test_course_str_representation(self):
        """Test __str__ method"""
        expected = f'{self.subject} - {self.teacher}'
        self.assertEqual(str(self.course), expected)

    def test_course_students_relationship(self):
        """Test many-to-many relationship with students"""
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            date=date.today()
        )
        self.assertIn(self.student, self.course.students.all())


class EnrollmentModelTests(TestCase):
    """Test cases for Enrollment model"""

    def setUp(self):
        self.subject = Subject.objects.create(name='Math')
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            user_type=2
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            user_type=1,
            first_name='John',
            last_name='Doe'
        )
        self.course = Course.objects.create(
            subject=self.subject,
            teacher=self.teacher
        )

    def test_enrollment_creation(self):
        """Test creating an enrollment is successful"""
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            date=date.today()
        )
        self.assertEqual(enrollment.student, self.student)
        self.assertEqual(enrollment.course, self.course)

    def test_enrollment_str_representation(self):
        """Test __str__ method"""
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            date=date.today()
        )
        expected = f'{self.student} - {self.course}'
        self.assertEqual(str(enrollment), expected)

    def test_enrollment_unique_together(self):
        """Test that student-course combination must be unique"""
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            date=date.today()
        )
        with self.assertRaises(IntegrityError):
            Enrollment.objects.create(
                student=self.student,
                course=self.course,  # Duplicate enrollment
                date=date.today()
            )

    def test_enrollment_with_grade(self):
        """Test enrollment with grade"""
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            date=date.today(),
            grade='A+'
        )
        self.assertEqual(enrollment.grade, 'A+')


class ResourceModelTests(TestCase):
    """Test cases for Resource model"""

    def setUp(self):
        self.subject = Subject.objects.create(name='Math')
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            user_type=2
        )
        self.course = Course.objects.create(
            subject=self.subject,
            teacher=self.teacher
        )

    def test_resource_creation(self):
        """Test creating a resource is successful"""
        resource = Resource.objects.create(
            name='Lecture Notes',
            course=self.course,
            active=True
        )
        self.assertEqual(resource.name, 'Lecture Notes')
        self.assertEqual(resource.course, self.course)
        self.assertTrue(resource.active)

    def test_resource_str_representation(self):
        """Test __str__ method"""
        resource = Resource.objects.create(
            name='Lecture Notes',
            course=self.course
        )
        self.assertEqual(str(resource), 'Lecture Notes')

    def test_resource_filename_method(self):
        """Test filename method extracts basename"""
        # Create a mock file
        file_content = b'Test file content'
        test_file = SimpleUploadedFile("test_document.pdf", file_content)

        resource = Resource.objects.create(
            name='Test Resource',
            course=self.course,
            file=test_file
        )
        # The filename method should return just the basename
        self.assertIn('test_document', resource.filename())

    def test_resource_default_active(self):
        """Test that resource is active by default"""
        resource = Resource.objects.create(
            name='Test Resource',
            course=self.course
        )
        self.assertTrue(resource.active)


class CourseViewTests(TestCase):
    """Test cases for Course views"""

    def setUp(self):
        self.client = Client()
        self.subject = Subject.objects.create(name='Math')

        # Create image for users
        image_content = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;'
        teacher_image = SimpleUploadedFile("teacher.gif", image_content, content_type="image/gif")
        student_image = SimpleUploadedFile("student.gif", image_content, content_type="image/gif")

        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            first_name='Jane',
            last_name='Teacher',
            user_type=2,
            image=teacher_image
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            first_name='John',
            last_name='Student',
            user_type=1,
            image=student_image
        )
        self.course = Course.objects.create(
            subject=self.subject,
            teacher=self.teacher
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            date=date.today()
        )

    def test_courses_page_requires_login(self):
        """Test that courses page requires login"""
        response = self.client.get(reverse('courses'))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_courses_page_authenticated(self):
        """Test courses page with authenticated user"""
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('courses'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'courses.html')

    def test_course_page_requires_login(self):
        """Test that course page requires login"""
        response = self.client.get(reverse('course', args=[self.course.id]))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_course_page_authenticated_enrolled_student(self):
        """Test course page for enrolled student"""
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('course', args=[self.course.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'course.html')
        self.assertEqual(response.context['course'], self.course)

    def test_course_page_not_enrolled_student(self):
        """Test that non-enrolled student gets 404"""
        # Create image for user
        image_content = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;'
        student_image = SimpleUploadedFile("student2.gif", image_content, content_type="image/gif")

        other_student = User.objects.create_user(
            username='student2',
            email='student2@test.com',
            password='testpass123',
            first_name='Other',
            last_name='Student',
            user_type=1,
            image=student_image
        )
        self.client.login(username='student2', password='testpass123')
        response = self.client.get(reverse('course', args=[self.course.id]))
        self.assertEqual(response.status_code, 404)

    def test_course_page_shows_active_resources(self):
        """Test that course page shows only active resources"""
        self.client.login(username='student1', password='testpass123')

        # Create active and inactive resources with files
        file_content = b'Test file content'
        active_file = SimpleUploadedFile("active.pdf", file_content)
        inactive_file = SimpleUploadedFile("inactive.pdf", file_content)

        active_resource = Resource.objects.create(
            name='Active Resource',
            course=self.course,
            active=True,
            file=active_file
        )
        inactive_resource = Resource.objects.create(
            name='Inactive Resource',
            course=self.course,
            active=False,
            file=inactive_file
        )

        response = self.client.get(reverse('course', args=[self.course.id]))
        resources = response.context['resources']

        self.assertIn(active_resource, resources)
        self.assertNotIn(inactive_resource, resources)

    def test_course_page_invalid_course_id(self):
        """Test course page with invalid course ID"""
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('course', args=[99999]))
        self.assertEqual(response.status_code, 404)
