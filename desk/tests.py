from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Department,Profile,Ticket
class ScopeTests(TestCase):
    def test_cross_department_denied(self):
        a=Department.objects.create(name='A');b=Department.objects.create(name='B')
        u=get_user_model().objects.create_user(username='1001',password='test-password-123')
        Profile.objects.create(user=u,department=a)
        t=Ticket.objects.create(title='Private',description='Test',department=b,creator=u)
        self.client.force_login(u)
        self.assertEqual(self.client.get('/api/tickets/'+str(t.pk)+'/').status_code,404)
    def test_anonymous_denied(self):
        self.assertEqual(self.client.get('/api/tickets/').status_code,403)
