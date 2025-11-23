from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from .forms import RegisterForm, ProfileForm
from .models import User
from django.db import IntegrityError

User = get_user_model()


class UserModelTests(TestCase):
    """Test cases for User model"""

    def setUp(self):
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            first_name='John',
            last_name='Doe',
            user_type=1
        )
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            first_name='Jane',
            last_name='Smith',
            user_type=2
        )

    def test_user_creation(self):
        """Test creating a user is successful"""
        self.assertEqual(self.student.username, 'student1')
        self.assertEqual(self.student.email, 'student@test.com')
        self.assertTrue(self.student.check_password('testpass123'))

    def test_user_type_default_is_student(self):
        """Test that default user type is student (1)"""
        user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
        self.assertEqual(user.user_type, 1)

    def test_user_type_str_student(self):
        """Test user_type_str method for student"""
        self.assertEqual(self.student.user_type_str(), 'Student')

    def test_user_type_str_teacher(self):
        """Test user_type_str method for teacher"""
        self.assertEqual(self.teacher.user_type_str(), 'Teacher')

    def test_user_str_representation(self):
        """Test __str__ method"""
        self.assertEqual(str(self.student), 'John Doe')

    def test_email_unique(self):
        """Test that email must be unique"""
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username='student2',
                email='student@test.com',  # Duplicate email
                password='testpass123'
            )

    def test_unique_first_last_name_constraint(self):
        """Test that first_name + last_name combination must be unique (case-insensitive)"""
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username='duplicate',
                email='dup@test.com',
                password='testpass123',
                first_name='john',  # Same as 'John' (case-insensitive)
                last_name='doe'     # Same as 'Doe' (case-insensitive)
            )


class RegisterFormTests(TestCase):
    """Test cases for RegisterForm"""

    def test_register_form_valid_data(self):
        """Test form with valid data"""
        # Create a simple test image file
        image_content = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;'
        test_image = SimpleUploadedFile("test.gif", image_content, content_type="image/gif")

        form_data = {
            'username': 'newuser',
            'email': 'newuser@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'password1': 'complexpass123',
            'password2': 'complexpass123',
            'user_type': 1
        }
        form = RegisterForm(data=form_data, files={'image': test_image})
        self.assertTrue(form.is_valid())

    def test_register_form_missing_email(self):
        """Test form validation when email is missing"""
        form_data = {
            'username': 'newuser',
            'first_name': 'New',
            'last_name': 'User',
            'password1': 'complexpass123',
            'password2': 'complexpass123',
        }
        form = RegisterForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_register_form_missing_first_name(self):
        """Test form validation when first_name is missing"""
        form_data = {
            'username': 'newuser',
            'email': 'newuser@test.com',
            'last_name': 'User',
            'password1': 'complexpass123',
            'password2': 'complexpass123',
        }
        form = RegisterForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('first_name', form.errors)

    def test_register_form_password_mismatch(self):
        """Test form validation when passwords don't match"""
        form_data = {
            'username': 'newuser',
            'email': 'newuser@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'password1': 'complexpass123',
            'password2': 'differentpass123',
        }
        form = RegisterForm(data=form_data)
        self.assertFalse(form.is_valid())


class ProfileFormTests(TestCase):
    """Test cases for ProfileForm"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )

    def test_profile_form_valid_data(self):
        """Test profile form with valid data"""
        # Create a simple test image file
        image_content = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;'
        test_image = SimpleUploadedFile("test.gif", image_content, content_type="image/gif")

        form_data = {
            'first_name': 'Updated',
            'last_name': 'Name',
            'email': 'updated@test.com'
        }
        form = ProfileForm(data=form_data, files={'image': test_image}, instance=self.user)
        self.assertTrue(form.is_valid())


class UserViewTests(TestCase):
    """Test cases for User views"""

    def setUp(self):
        self.client = Client()
        # Create image for user
        image_content = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;'
        user_image = SimpleUploadedFile("user.gif", image_content, content_type="image/gif")

        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            image=user_image
        )

    def test_login_view_get(self):
        """Test GET request to login view"""
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')

    def test_login_view_post_valid_credentials(self):
        """Test POST to login with valid credentials"""
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, 302)  # Redirect after login
        self.assertRedirects(response, reverse('home'))

    def test_login_view_post_invalid_credentials(self):
        """Test POST to login with invalid credentials"""
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        self.assertEqual(response.status_code, 200)

    def test_register_view_get(self):
        """Test GET request to register view"""
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'register.html')

    def test_register_view_post_valid_data(self):
        """Test POST to register with valid data"""
        # Create a simple test image file
        image_content = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;'
        test_image = SimpleUploadedFile("test.gif", image_content, content_type="image/gif")

        response = self.client.post(reverse('register'), {
            'username': 'newuser',
            'email': 'newuser@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'password1': 'complexpass123',
            'password2': 'complexpass123',
            'user_type': 1,
            'image': test_image
        })
        self.assertEqual(response.status_code, 302)  # Redirect after registration
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_logout_view(self):
        """Test logout view"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('logout'))
        self.assertEqual(response.status_code, 302)  # Should redirect

    def test_home_view_requires_login(self):
        """Test that home view requires login"""
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_home_view_authenticated(self):
        """Test home view with authenticated user"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')

    def test_profile_view_requires_login(self):
        """Test that profile view requires login"""
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 302)

    def test_profile_view_authenticated(self):
        """Test profile view with authenticated user"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'profile.html')

    def test_profile_edit_view_requires_login(self):
        """Test that profile edit view requires login"""
        response = self.client.get(reverse('profile_edit'))
        self.assertEqual(response.status_code, 302)

    def test_profile_edit_view_post(self):
        """Test POST to profile edit view"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(reverse('profile_edit'), {
            'first_name': 'Updated',
            'last_name': 'Name',
            'email': 'updated@test.com'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('profile'))

        # Verify user was updated
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        self.assertEqual(self.user.last_name, 'Name')

    def test_password_change_view_requires_login(self):
        """Test that password change view requires login"""
        response = self.client.get(reverse('password_change'))
        self.assertEqual(response.status_code, 302)

    def test_password_change_view_authenticated(self):
        """Test password change view with authenticated user"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('password_change'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'password_change.html')

    def test_already_logged_in_redirect_from_login(self):
        """Test that logged-in users are redirected from login page"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('home'))

    def test_already_logged_in_redirect_from_register(self):
        """Test that logged-in users are redirected from register page"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('home'))
