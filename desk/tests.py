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

    def test_internal_notes_and_cio(self):
        from .models import ITTeam,Reply
        from django.urls import reverse
        import json
        dept=Department.objects.create(name='Nursing')
        team=ITTeam.objects.create(name='HIS')
        users={}
        for role in ('employee','manager','cio'):
            u=get_user_model().objects.create_user(username=role)
            Profile.objects.create(user=u,department=dept,team=team if role=='manager' else None,role=role)
            users[role]=u
        ticket=Ticket.objects.create(title='Issue',description='Example',department=dept,team=team,creator=users['employee'])
        url='/api/tickets/'+str(ticket.pk)+'/'
        self.client.force_login(users['manager'])
        self.assertEqual(self.client.post(url,json.dumps({'reply':'Internal','internal':True}),content_type='application/json').status_code,200)
        self.client.force_login(users['employee'])
        self.assertEqual(self.client.get(url).json()['replies'],[])
        self.assertEqual(self.client.post(url,json.dumps({'reply':'Denied','internal':True}),content_type='application/json').status_code,403)
        self.client.force_login(users['cio'])
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(self.client.post(url,json.dumps({'status':'closed'}),content_type='application/json').status_code,403)

    def test_employee_feedback_and_reopen(self):
        import json
        dept=Department.objects.create(name='Lab')
        u=get_user_model().objects.create_user(username='lab')
        Profile.objects.create(user=u,department=dept)
        t=Ticket.objects.create(title='Issue',description='Test',department=dept,creator=u,status='resolved')
        self.client.force_login(u)
        url='/api/tickets/'+str(t.pk)+'/'
        def post(d):return self.client.post(url,json.dumps(d),content_type='application/json')
        self.assertEqual(post({'rating':5}).status_code,200)
        self.assertEqual(post({'status':'open'}).status_code,403)
        self.assertEqual(post({'status':'open','reply':'Still broken'}).status_code,200)
        t.refresh_from_db()
        self.assertEqual(t.status,'open')
        self.assertIsNone(t.rating)

    def test_sla_snapshot_and_notifications(self):
        import json
        from .models import ITTeam,SLAPolicy
        dept=Department.objects.create(name='Ward')
        team=ITTeam.objects.create(name='Infra')
        u=get_user_model().objects.create_user(username='requester')
        agent=get_user_model().objects.create_user(username='agent')
        Profile.objects.create(user=u,department=dept)
        Profile.objects.create(user=agent,department=dept,team=team,role='agent')
        SLAPolicy.objects.create(priority='normal',hours=12)
        self.client.force_login(u)
        self.assertEqual(self.client.get('/api/sla/').status_code,403)
        resp=self.client.post('/api/tickets/',json.dumps({'title':'Test','description':'Example','team':team.pk}),content_type='application/json')
        self.assertEqual(resp.status_code,201)
        self.assertEqual(Ticket.objects.get().sla_hours,12)
        SLAPolicy.objects.filter(priority='normal').update(hours=6)
        self.assertEqual(Ticket.objects.get().sla_hours,12)
        self.client.force_login(agent)
        data=self.client.get('/api/notifications/').json()
        self.assertEqual(data['unread'],1)
        self.client.post('/api/notifications/',json.dumps({'id':data['notifications'][0]['id']}),content_type='application/json')
        self.assertEqual(self.client.get('/api/notifications/').json()['unread'],0)
