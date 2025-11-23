from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from .models import Assignment, AssignmentSubmission
from .forms import AssignmentSubmissionForm
from courses.models import Subject, Course, Enrollment
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.core.exceptions import PermissionDenied
from datetime import date

User = get_user_model()


class AssignmentModelTests(TestCase):
    """Test cases for Assignment model"""

    def setUp(self):
        self.subject = Subject.objects.create(name='Math')
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            first_name='Teacher',
            last_name='One',
            user_type=2
        )
        self.course = Course.objects.create(
            subject=self.subject,
            teacher=self.teacher
        )
        self.now = timezone.now()

    def test_assignment_creation(self):
        """Test creating an assignment is successful"""
        assignment = Assignment.objects.create(
            name='Homework 1',
            course=self.course,
            description='Complete exercises 1-10',
            open_time=self.now,
            close_time=self.now + timedelta(days=7),
            active=True
        )
        self.assertEqual(assignment.name, 'Homework 1')
        self.assertEqual(assignment.course, self.course)
        self.assertTrue(assignment.active)

    def test_assignment_uuid_primary_key(self):
        """Test that assignment uses UUID as primary key"""
        assignment = Assignment.objects.create(
            name='Test Assignment',
            course=self.course,
            open_time=self.now,
            close_time=self.now + timedelta(days=1)
        )
        # UUID should be a string representation
        self.assertIsNotNone(assignment.id)
        # UUID should be 36 characters long (with hyphens)
        self.assertEqual(len(str(assignment.id)), 36)

    def test_assignment_str_representation(self):
        """Test __str__ method"""
        assignment = Assignment.objects.create(
            name='Quiz 1',
            course=self.course,
            open_time=self.now,
            close_time=self.now + timedelta(days=1)
        )
        expected = f'Quiz 1 - {self.course}'
        self.assertEqual(str(assignment), expected)

    def test_assignment_is_open_property_true(self):
        """Test is_open property when assignment is open"""
        assignment = Assignment.objects.create(
            name='Open Assignment',
            course=self.course,
            open_time=self.now - timedelta(hours=1),  # Opened 1 hour ago
            close_time=self.now + timedelta(hours=1)  # Closes in 1 hour
        )
        self.assertTrue(assignment.is_open)

    def test_assignment_is_open_property_false_not_started(self):
        """Test is_open property when assignment hasn't started"""
        assignment = Assignment.objects.create(
            name='Future Assignment',
            course=self.course,
            open_time=self.now + timedelta(hours=1),  # Opens in 1 hour
            close_time=self.now + timedelta(hours=2)
        )
        self.assertFalse(assignment.is_open)

    def test_assignment_is_open_property_false_closed(self):
        """Test is_open property when assignment is closed"""
        assignment = Assignment.objects.create(
            name='Past Assignment',
            course=self.course,
            open_time=self.now - timedelta(hours=2),
            close_time=self.now - timedelta(hours=1)  # Closed 1 hour ago
        )
        self.assertFalse(assignment.is_open)

    def test_assignment_remaining_time_property(self):
        """Test remaining_time property for open assignment"""
        assignment = Assignment.objects.create(
            name='Open Assignment',
            course=self.course,
            open_time=self.now - timedelta(hours=1),
            close_time=self.now + timedelta(hours=2)
        )
        # Should return a time string when open
        self.assertIsNotNone(assignment.remaining_time)
        self.assertIsInstance(assignment.remaining_time, str)

    def test_assignment_remaining_time_property_closed(self):
        """Test remaining_time property for closed assignment"""
        assignment = Assignment.objects.create(
            name='Closed Assignment',
            course=self.course,
            open_time=self.now - timedelta(hours=2),
            close_time=self.now - timedelta(hours=1)
        )
        # Should return None when closed
        self.assertIsNone(assignment.remaining_time)

    def test_assignment_default_active(self):
        """Test that assignment is active by default"""
        assignment = Assignment.objects.create(
            name='Test Assignment',
            course=self.course,
            open_time=self.now,
            close_time=self.now + timedelta(days=1)
        )
        self.assertTrue(assignment.active)


class AssignmentSubmissionModelTests(TestCase):
    """Test cases for AssignmentSubmission model"""

    def setUp(self):
        self.subject = Subject.objects.create(name='Math')
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            user_type=2,
            first_name='Teacher',
            last_name='One'
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            user_type=1,
            first_name='Student',
            last_name='One'
        )
        self.course = Course.objects.create(
            subject=self.subject,
            teacher=self.teacher
        )
        self.now = timezone.now()
        self.assignment = Assignment.objects.create(
            name='Homework 1',
            course=self.course,
            open_time=self.now,
            close_time=self.now + timedelta(days=7)
        )

    def test_submission_creation(self):
        """Test creating a submission is successful"""
        submission = AssignmentSubmission.objects.create(
            assignment=self.assignment,
            student=self.student
        )
        self.assertEqual(submission.assignment, self.assignment)
        self.assertEqual(submission.student, self.student)
        self.assertIsNotNone(submission.time)

    def test_submission_unique_constraint(self):
        """Test that student can only submit once per assignment"""
        AssignmentSubmission.objects.create(
            assignment=self.assignment,
            student=self.student
        )
        with self.assertRaises(IntegrityError):
            AssignmentSubmission.objects.create(
                assignment=self.assignment,
                student=self.student  # Duplicate submission
            )

    def test_submission_with_grade(self):
        """Test submission with grade"""
        submission = AssignmentSubmission.objects.create(
            assignment=self.assignment,
            student=self.student,
            grade=95
        )
        self.assertEqual(submission.grade, 95)

    def test_submission_auto_timestamp(self):
        """Test that submission time is auto-generated"""
        submission = AssignmentSubmission.objects.create(
            assignment=self.assignment,
            student=self.student
        )
        # Time should be set automatically
        self.assertIsNotNone(submission.time)
        # Time should be recent (within last minute)
        time_diff = timezone.now() - submission.time
        self.assertLess(time_diff.total_seconds(), 60)


class AssignmentSubmissionFormTests(TestCase):
    """Test cases for AssignmentSubmissionForm"""

    def test_form_has_file_field(self):
        """Test that form has file field"""
        form = AssignmentSubmissionForm()
        self.assertIn('file', form.fields)

    def test_form_file_field_no_label(self):
        """Test that file field has no label"""
        form = AssignmentSubmissionForm()
        self.assertFalse(form.fields['file'].label)

    def test_form_valid_with_file(self):
        """Test form validation with file"""
        file_content = b'Assignment content'
        test_file = SimpleUploadedFile("homework.pdf", file_content)

        form = AssignmentSubmissionForm(
            data={},
            files={'file': test_file}
        )
        self.assertTrue(form.is_valid())


class AssignmentViewTests(TestCase):
    """Test cases for Assignment views"""

    def setUp(self):
        self.client = Client()
        self.subject = Subject.objects.create(name='Math')

        # Create image for users
        image_content = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;'
        teacher_image = SimpleUploadedFile("teacher.gif", image_content, content_type="image/gif")
        student_image = SimpleUploadedFile("student.gif", image_content, content_type="image/gif")
        student2_image = SimpleUploadedFile("student2.gif", image_content, content_type="image/gif")

        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            first_name='Teacher',
            last_name='One',
            user_type=2,
            image=teacher_image
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            first_name='Student',
            last_name='One',
            user_type=1,
            image=student_image
        )
        self.other_student = User.objects.create_user(
            username='student2',
            email='student2@test.com',
            password='testpass123',
            first_name='Other',
            last_name='Student',
            user_type=1,
            image=student2_image
        )
        self.course = Course.objects.create(
            subject=self.subject,
            teacher=self.teacher
        )
        # Enroll student1
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            date=date.today()
        )
        self.now = timezone.now()
        self.assignment = Assignment.objects.create(
            name='Homework 1',
            course=self.course,
            description='Test assignment',
            open_time=self.now - timedelta(hours=1),
            close_time=self.now + timedelta(days=7),
            active=True
        )

    def test_assignment_page_requires_login(self):
        """Test that assignment page requires login"""
        response = self.client.get(reverse('assignment', args=[self.assignment.id]))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_assignment_page_authenticated_enrolled_student(self):
        """Test assignment page for enrolled student"""
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('assignment', args=[self.assignment.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'assignment.html')
        self.assertEqual(response.context['assignment'], self.assignment)

    def test_assignment_page_not_enrolled_student_denied(self):
        """Test that non-enrolled student is denied access"""
        self.client.login(username='student2', password='testpass123')
        response = self.client.get(reverse('assignment', args=[self.assignment.id]))
        self.assertEqual(response.status_code, 403)  # Permission denied

    def test_assignment_page_inactive_assignment_404(self):
        """Test that inactive assignments return 404"""
        self.assignment.active = False
        self.assignment.save()

        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('assignment', args=[self.assignment.id]))
        self.assertEqual(response.status_code, 404)

    def test_assignment_submission_valid(self):
        """Test submitting an assignment with valid data"""
        self.client.login(username='student1', password='testpass123')

        file_content = b'My homework submission'
        test_file = SimpleUploadedFile("homework.pdf", file_content)

        response = self.client.post(
            reverse('assignment', args=[self.assignment.id]),
            {'file': test_file}
        )

        # Should redirect back to assignment page
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('assignment', args=[self.assignment.id]))

        # Submission should be created
        self.assertTrue(
            AssignmentSubmission.objects.filter(
                assignment=self.assignment,
                student=self.student
            ).exists()
        )

    def test_assignment_submission_after_deadline(self):
        """Test that submission after deadline is rejected"""
        # Create closed assignment
        closed_assignment = Assignment.objects.create(
            name='Closed Assignment',
            course=self.course,
            open_time=self.now - timedelta(days=2),
            close_time=self.now - timedelta(hours=1),  # Closed
            active=True
        )

        self.client.login(username='student1', password='testpass123')

        file_content = b'Late submission'
        test_file = SimpleUploadedFile("late.pdf", file_content)

        response = self.client.post(
            reverse('assignment', args=[closed_assignment.id]),
            {'file': test_file}
        )

        # Should redirect
        self.assertEqual(response.status_code, 302)

        # Submission should NOT be created
        self.assertFalse(
            AssignmentSubmission.objects.filter(
                assignment=closed_assignment,
                student=self.student
            ).exists()
        )

    def test_assignment_page_shows_existing_submission(self):
        """Test that assignment page shows user's existing submission"""
        # Create a submission
        submission = AssignmentSubmission.objects.create(
            assignment=self.assignment,
            student=self.student
        )

        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('assignment', args=[self.assignment.id]))

        self.assertEqual(response.context['submission'], submission)

    def test_assignment_page_no_submission(self):
        """Test assignment page when student hasn't submitted"""
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('assignment', args=[self.assignment.id]))

        self.assertIsNone(response.context['submission'])

    def test_assignment_resubmission_updates_existing(self):
        """Test that resubmitting updates the existing submission"""
        # Create initial submission
        initial_file = SimpleUploadedFile("initial.pdf", b'Initial content')
        initial_submission = AssignmentSubmission.objects.create(
            assignment=self.assignment,
            student=self.student,
            file=initial_file
        )

        self.client.login(username='student1', password='testpass123')

        # Resubmit
        new_file = SimpleUploadedFile("updated.pdf", b'Updated content')
        response = self.client.post(
            reverse('assignment', args=[self.assignment.id]),
            {'file': new_file}
        )

        # Should still have only one submission
        submission_count = AssignmentSubmission.objects.filter(
            assignment=self.assignment,
            student=self.student
        ).count()
        self.assertEqual(submission_count, 1)

    def test_assignment_invalid_id_404(self):
        """Test assignment page with invalid UUID"""
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(
            reverse('assignment', args=['00000000-0000-0000-0000-000000000000'])
        )
        self.assertEqual(response.status_code, 404)
