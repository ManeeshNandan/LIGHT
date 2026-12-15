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

    def test_attachment_access_and_export(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import ITTeam
        a=Department.objects.create(name='A')
        b=Department.objects.create(name='B')
        team=ITTeam.objects.create(name='Digital')
        u=get_user_model().objects.create_user(username='employee')
        other=get_user_model().objects.create_user(username='other')
        manager=get_user_model().objects.create_user(username='manager')
        Profile.objects.create(user=u,department=a)
        Profile.objects.create(user=other,department=b)
        Profile.objects.create(user=manager,department=b,team=team,role='manager')
        t=Ticket.objects.create(title='=1+1',description='Test',department=a,team=team,creator=u)
        base='/api/tickets/'+str(t.pk)+'/attachments/'
        self.client.force_login(u)
        self.assertEqual(self.client.post(base,{'file':SimpleUploadedFile('bad.html',b'<html>')}).status_code,400)
        response=self.client.post(base,{'file':SimpleUploadedFile('test.pdf',b'%PDF-1.4 test')})
        self.assertEqual(response.status_code,201)
        url=base+response.json()['id']+'/'
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).status_code,404)
        self.client.force_login(manager)
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertIn(b"'=1+1",self.client.get('/api/reports/tickets.csv').content)

    def test_admin_directory_import_is_atomic(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        dept=Department.objects.create(name='IT')
        u=get_user_model().objects.create_user(username='admin')
        Profile.objects.create(user=u,department=dept,role='admin')
        self.client.force_login(u)
        url='/api/admin/employees/import/'
        data=b'employee_id,name,department,team,role\n100,Test,Nursing,,employee\n100,Duplicate,Nursing,,employee\n'
        self.assertEqual(self.client.post(url,{'file':SimpleUploadedFile('employees.csv',data)}).status_code,400)
        self.assertFalse(get_user_model().objects.filter(username='100').exists())
        good=b'employee_id,name,department,team,role\n100,Test,Nursing,,employee\n'
        self.assertEqual(self.client.post(url,{'file':SimpleUploadedFile('employees.csv',good)}).status_code,201)
        self.assertFalse(get_user_model().objects.get(username='100').is_active)

    def test_employee_login_and_activation(self):
        import json
        dept=Department.objects.create(name='IT')
        admin=get_user_model().objects.create_user(username='admin09')
        user=get_user_model().objects.create_user(username='employee09',password='local-test-password',is_active=False)
        Profile.objects.create(user=admin,department=dept,role='admin')
        Profile.objects.create(user=user,department=dept)
        self.assertEqual(self.client.get('/login/').status_code,200)
        self.client.force_login(admin)
        self.assertEqual(self.client.post('/api/admin/employees/employee09/edit/',json.dumps({'active':True}),content_type='application/json').status_code,200)
        self.client.logout()
        self.assertEqual(self.client.post('/login/',{'username':'employee09','password':'local-test-password'}).status_code,302)
        self.assertEqual(self.client.get('/').status_code,200)

    def test_workspace_pagination_and_ticket_page(self):
        dept=Department.objects.create(name='Ward10')
        other=Department.objects.create(name='Other10')
        u=get_user_model().objects.create_user(username='employee10')
        Profile.objects.create(user=u,department=dept)
        t=Ticket.objects.create(title='Visible ticket',description='Example',department=dept,creator=u)
        hidden=Ticket.objects.create(title='Hidden ticket',description='Example',department=other,creator=u)
        self.client.force_login(u)
        self.assertContains(self.client.get('/?q=Visible'),'Visible ticket')
        self.assertNotContains(self.client.get('/'),'Hidden ticket')
        self.assertEqual(self.client.get('/tickets/'+str(t.pk)+'/').status_code,200)
        self.assertEqual(self.client.get('/tickets/'+str(hidden.pk)+'/').status_code,404)

    def test_first_response_and_escalation(self):
        import json
        from datetime import timedelta
        from django.utils import timezone
        from django.core.management import call_command
        from .models import ITTeam,Notification
        dept=Department.objects.create(name='Ward11')
        team=ITTeam.objects.create(name='Infra11')
        u=get_user_model().objects.create_user(username='requester11')
        m=get_user_model().objects.create_user(username='manager11')
        Profile.objects.create(user=u,department=dept)
        Profile.objects.create(user=m,department=dept,team=team,role='manager')
        t=Ticket.objects.create(title='Issue',description='Example',department=dept,team=team,creator=u,sla_hours=1)
        Ticket.objects.filter(pk=t.pk).update(created=timezone.now()-timedelta(hours=2))
        self.client.force_login(m)
        url='/api/tickets/'+str(t.pk)+'/'
        self.client.post(url,json.dumps({'reply':'Private','internal':True}),content_type='application/json')
        t.refresh_from_db()
        self.assertIsNone(t.first_response_at)
        self.client.post(url,json.dumps({'reply':'Working on it'}),content_type='application/json')
        t.refresh_from_db()
        self.assertIsNotNone(t.first_response_at)
        call_command('process_ticket_jobs');call_command('process_ticket_jobs')
        self.assertEqual(Notification.objects.filter(recipient=m,message='Resolution SLA exceeded').count(),1)

    def test_inbox_scope_and_mark_read(self):
        from .models import Notification
        a=Department.objects.create(name='A12')
        b=Department.objects.create(name='B12')
        u=get_user_model().objects.create_user(username='u12')
        other=get_user_model().objects.create_user(username='other12')
        Profile.objects.create(user=u,department=a)
        Profile.objects.create(user=other,department=b)
        t=Ticket.objects.create(title='Visible',description='Test',department=a,creator=u)
        hidden=Ticket.objects.create(title='Hidden',description='Test',department=b,creator=other)
        n=Notification.objects.create(recipient=u,ticket=t,message='Visible update')
        blocked=Notification.objects.create(recipient=u,ticket=hidden,message='Hidden update')
        self.client.force_login(u)
        self.assertContains(self.client.get('/notifications/'),'Visible update')
        self.assertNotContains(self.client.get('/notifications/'),'Hidden update')
        self.assertEqual(self.client.post('/notifications/',{'id':blocked.pk}).status_code,404)
        self.assertEqual(self.client.post('/notifications/',{'id':n.pk}).status_code,302)
        n.refresh_from_db();self.assertTrue(n.read)

    def test_dashboard_charts_scope_and_sla(self):
        from datetime import timedelta
        from django.utils import timezone
        dept=Department.objects.create(name='Charts14')
        hidden=Department.objects.create(name='Hidden14')
        user=get_user_model().objects.create_user(username='chartuser14')
        Profile.objects.create(user=user,department=dept)
        t=Ticket.objects.create(title='Measured',description='Test',department=dept,creator=user,status='resolved',sla_hours=2)
        Ticket.objects.filter(pk=t.pk).update(created=timezone.now()-timedelta(hours=1),resolved_at=timezone.now())
        Ticket.objects.create(title='Hidden',description='Test',department=hidden,creator=user)
        self.client.force_login(user)
        response=self.client.get('/')
        self.assertEqual(response.status_code,200)
        data=response.context['chart_data']
        self.assertEqual(data['sla'],[1,1])
        self.assertEqual(sum(v for k,v in data['status']),1)
        self.assertEqual(len(data['heat']),28)

    def test_advanced_dashboard_scope(self):
        from datetime import timedelta
        from django.utils import timezone
        dept=Department.objects.create(name='Ward15')
        other=Department.objects.create(name='Private15')
        u=get_user_model().objects.create_user(username='employee15')
        Profile.objects.create(user=u,department=dept)
        t=Ticket.objects.create(title='Visible15',description='Test',department=dept,creator=u)
        Ticket.objects.filter(pk=t.pk).update(created=timezone.now()-timedelta(hours=30))
        Ticket.objects.create(title='Hidden15',description='Test',department=other,creator=u)
        self.client.force_login(u)
        response=self.client.get('/')
        data=response.context['chart_data']
        self.assertEqual(data['departments'],[['Ward15',1]])
        self.assertEqual(data['aging'][2][1],1)
        self.assertIsNone(data['radar'])
        self.assertNotContains(self.client.get('/?department=Private15'),'Hidden15')

    def test_monthly_and_feedback_charts(self):
        from django.utils import timezone
        dept=Department.objects.create(name='Ward16')
        other=Department.objects.create(name='Private16')
        u=get_user_model().objects.create_user(username='employee16')
        Profile.objects.create(user=u,department=dept)
        Ticket.objects.create(title='Rated',description='Test',department=dept,creator=u,status='resolved',resolved_at=timezone.now(),rating=5)
        Ticket.objects.create(title='Hidden',description='Test',department=other,creator=u,status='resolved',resolved_at=timezone.now(),rating=1)
        self.client.force_login(u)
        data=self.client.get('/').context['chart_data']
        self.assertEqual(len(data['monthly']),6)
        self.assertEqual(data['monthly'][-1][1:],[1,1])
        self.assertEqual(data['ratings'],[[1,0],[2,0],[3,0],[4,0],[5,1]])

    def test_reference_search_and_resolution_reason(self):
        import json
        from .models import ITTeam
        dept=Department.objects.create(name='Ward17')
        team=ITTeam.objects.create(name='Infra17')
        u=get_user_model().objects.create_user(username='manager17')
        Profile.objects.create(user=u,department=dept,team=team,role='manager')
        t=Ticket.objects.create(title='Example17',description='Test',department=dept,team=team,creator=u)
        self.client.force_login(u)
        self.assertContains(self.client.get('/',{'q':t.reference}),'Example17')
        url='/api/tickets/'+str(t.pk)+'/'
        self.assertEqual(self.client.post(url,json.dumps({'status':'resolved'}),content_type='application/json').status_code,400)
        self.assertEqual(self.client.post(url,json.dumps({'status':'resolved','resolution_reason':'Replaced faulty cable'}),content_type='application/json').status_code,200)
        t.refresh_from_db()
        self.assertEqual(t.resolution_reason,'Replaced faulty cable')

    def test_templates_and_duplicate_suggestions(self):
        from .models import ITTeam, TicketTemplate, ReplyTemplate
        dept=Department.objects.create(name='Ward18')
        hidden=Department.objects.create(name='Private18')
        team=ITTeam.objects.create(name='Infra18')
        u=get_user_model().objects.create_user(username='employee18')
        Profile.objects.create(user=u,department=dept)
        TicketTemplate.objects.create(name='Printer',subject='Printer failure',description='Describe issue',team=team)
        ReplyTemplate.objects.create(name='Investigating',body='Checking issue',team=team)
        t=Ticket.objects.create(title='Printer failure',description='Test',department=dept,team=team,creator=u)
        Ticket.objects.create(title='Printer failure',description='Hidden',department=hidden,team=team,creator=u)
        self.client.force_login(u)
        matches=self.client.get('/api/tickets/similar/',{'subject':'printer failure'}).json()['matches']
        self.assertEqual([m['id'] for m in matches],[str(t.pk)])
        self.assertContains(self.client.get('/'),'Printer failure')
        self.assertNotContains(self.client.get('/tickets/'+str(t.pk)+'/'),'Checking issue')

    def test_bulk_scope_and_atomicity(self):
        import json
        from .models import ITTeam,Audit,Notification
        dept=Department.objects.create(name='Ward19')
        team=ITTeam.objects.create(name='Infra19')
        other=ITTeam.objects.create(name='Other19')
        m=get_user_model().objects.create_user(username='manager19')
        cio=get_user_model().objects.create_user(username='cio19')
        Profile.objects.create(user=m,department=dept,team=team,role='manager')
        Profile.objects.create(user=cio,department=dept,role='cio')
        a=Ticket.objects.create(title='A',description='Test',department=dept,team=team,creator=m)
        b=Ticket.objects.create(title='B',description='Test',department=dept,team=other,creator=m)
        self.client.force_login(m)
        def post(ids,**d):return self.client.post('/api/tickets/bulk/',json.dumps({'ids':ids,**d}),content_type='application/json')
        self.assertEqual(post([str(a.pk),str(b.pk)],action='status',status='progress').status_code,404)
        a.refresh_from_db();self.assertEqual(a.status,'open')
        self.assertEqual(post([str(a.pk)],action='status',status='progress').status_code,200)
        self.assertEqual(Audit.objects.filter(ticket=a).count(),1)
        self.assertEqual(post([str(a.pk)],action='escalate',reason='Urgent operational issue').status_code,200)
        self.assertEqual(Notification.objects.filter(recipient=cio,ticket=a,message='Manager escalated ticket').count(),1)
        self.assertEqual(post([str(a.pk)],action='escalate',reason='Repeat').json()['changed'],0)
        self.client.force_login(cio)
        self.assertEqual(post([str(a.pk)],action='status',status='waiting').status_code,403)

    def test_production_preflight_rejects_dev_config(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from django.test import override_settings
        with override_settings(DEBUG=True):
            with self.assertRaises(CommandError):call_command('check_production')

    def test_lifecycle_notifications_and_feedback_reset(self):
        import json
        from .models import ITTeam,Notification
        dept=Department.objects.create(name='Ward21')
        team=ITTeam.objects.create(name='Helpdesk21')
        u=get_user_model().objects.create_user(username='employee21')
        agent=get_user_model().objects.create_user(username='agent21')
        Profile.objects.create(user=u,department=dept)
        Profile.objects.create(user=agent,department=dept,team=team,role='agent')
        t=Ticket.objects.create(title='Lifecycle',description='Test',department=dept,team=team,creator=u)
        url='/api/tickets/'+str(t.pk)+'/'
        self.client.force_login(agent)
        def post(**d):return self.client.post(url,json.dumps(d),content_type='application/json')
        self.assertEqual(post(status='open').status_code,200)
        self.assertEqual(Notification.objects.filter(ticket=t).count(),0)
        self.assertEqual(post(status='resolved',resolution_reason='Restored').status_code,200)
        t.refresh_from_db()
        self.assertIsNotNone(t.first_response_at)
        self.client.force_login(u)
        self.assertEqual(post(rating=5).status_code,200)
        self.client.force_login(agent)
        self.assertEqual(post(status='progress').status_code,400)
        self.assertEqual(post(status='progress',reply='Issue recurred').status_code,200)
        t.refresh_from_db()
        self.assertIsNone(t.rating)
        self.assertIsNone(t.resolved_at)
        self.assertEqual(t.resolution_reason,'')

    def test_stale_update_and_bulk_revision(self):
        import json
        from .models import ITTeam
        dept=Department.objects.create(name='Ward22')
        team=ITTeam.objects.create(name='Infra22')
        manager=get_user_model().objects.create_user(username='manager22')
        Profile.objects.create(user=manager,department=dept,team=team,role='manager')
        t=Ticket.objects.create(title='Revision',description='Test',department=dept,team=team,creator=manager)
        self.client.force_login(manager)
        url='/api/tickets/'+str(t.pk)+'/'
        def post(d):return self.client.post(url,json.dumps(d),content_type='application/json')
        self.assertEqual(post({'revision':0,'reply':'First update'}).status_code,200)
        self.assertEqual(post({'revision':0,'reply':'Stale update'}).status_code,409)
        self.assertEqual(t.replies.count(),1)
        self.assertEqual(self.client.post('/api/tickets/bulk/',json.dumps({'ids':[str(t.pk)],'action':'status','status':'progress'}),content_type='application/json').status_code,200)
        self.assertEqual(post({'revision':1,'reply':'Stale after bulk action'}).status_code,409)
        t.refresh_from_db();self.assertEqual(t.revision,2)

    def test_email_outbox_retry_and_scope(self):
        from unittest.mock import patch
        from datetime import timedelta
        from django.utils import timezone
        from django.test import override_settings
        from django.core.management import call_command
        from .models import EmailOutbox,Notification
        a=Department.objects.create(name='Email22')
        b=Department.objects.create(name='PrivateEmail22')
        u=get_user_model().objects.create_user(username='mail22',email='employee@example.invalid')
        Profile.objects.create(user=u,department=a)
        t=Ticket.objects.create(title='Private subject',description='Private content',department=a,creator=u)
        n=Notification.objects.create(recipient=u,ticket=t,message='New reply')
        job=EmailOutbox.objects.create(notification=n)
        with override_settings(LIGHT_EMAIL_ENABLED=True):
            with patch('desk.management.commands.process_ticket_jobs.send_mail',side_effect=OSError('private SMTP error')) as send:
                call_command('process_ticket_jobs')
                job.refresh_from_db()
                self.assertEqual((job.state,job.attempts,job.last_error),('queued',1,'OSError'))
                call_command('process_ticket_jobs')
                self.assertEqual(send.call_count,1)
                for i in range(4):
                    EmailOutbox.objects.filter(pk=job.pk).update(next_attempt=timezone.now()-timedelta(seconds=1))
                    call_command('process_ticket_jobs')
                job.refresh_from_db();self.assertEqual((job.state,job.attempts),('failed',5))
            n2=Notification.objects.create(recipient=u,ticket=t,message='New reply')
            j2=EmailOutbox.objects.create(notification=n2)
            with patch('desk.management.commands.process_ticket_jobs.send_mail',return_value=1) as send:
                call_command('process_ticket_jobs');j2.refresh_from_db()
                self.assertEqual(j2.state,'sent')
                self.assertNotIn('Private subject',send.call_args.args[1])
                n3=Notification.objects.create(recipient=u,ticket=t,message='New reply')
                j3=EmailOutbox.objects.create(notification=n3)
                Profile.objects.filter(user=u).update(department=b)
                call_command('process_ticket_jobs');j3.refresh_from_db()
                self.assertEqual(j3.state,'cancelled')
                self.assertEqual(send.call_count,1)

    def test_links_and_status_restrictions(self):
        import json
        from .models import ITTeam,TicketLink,StatusRestriction
        dept=Department.objects.create(name='Ward23')
        private=Department.objects.create(name='Private23')
        team=ITTeam.objects.create(name='Infra23')
        manager=get_user_model().objects.create_user(username='manager23')
        employee=get_user_model().objects.create_user(username='employee23')
        Profile.objects.create(user=manager,department=dept,team=team,role='manager')
        Profile.objects.create(user=employee,department=dept)
        a=Ticket.objects.create(title='Issue A',description='Test',department=dept,team=team,creator=employee)
        b=Ticket.objects.create(title='Private linked issue',description='Test',department=private,team=team,creator=manager)
        self.client.force_login(manager)
        def post(url,d):return self.client.post(url,json.dumps(d),content_type='application/json')
        self.assertEqual(post('/api/tickets/'+str(a.pk)+'/link/',{'reference':b.reference}).status_code,200)
        self.assertFalse(post('/api/tickets/'+str(b.pk)+'/link/',{'reference':a.reference}).json()['created'])
        self.assertEqual(TicketLink.objects.count(),1)
        StatusRestriction.objects.create(previous='open',current='progress')
        self.assertEqual(post('/api/tickets/'+str(a.pk)+'/',{'status':'progress'}).status_code,400)
        self.assertEqual(post('/api/tickets/bulk/',{'ids':[str(a.pk)],'action':'status','status':'progress'}).status_code,400)
        self.client.force_login(employee)
        self.assertEqual(self.client.get('/api/tickets/'+str(a.pk)+'/').json()['related_tickets'],[])
        self.assertNotContains(self.client.get('/tickets/'+str(a.pk)+'/'),'Private linked issue')
        self.assertEqual(post('/api/tickets/'+str(a.pk)+'/link/',{'reference':b.reference}).status_code,403)


from django.test import TransactionTestCase, skipUnlessDBFeature
class ConcurrentTicketTests(TransactionTestCase):
    @skipUnlessDBFeature('has_select_for_update')
    def test_two_writers_same_revision(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections,connections
        from django.test import Client
        from .models import ITTeam
        import json
        dept=Department.objects.create(name='Concurrency24')
        team=ITTeam.objects.create(name='Infra24')
        users=[get_user_model().objects.create_user(username='writer24-'+str(i)) for i in range(2)]
        for u in users:Profile.objects.create(user=u,department=dept,team=team,role='agent')
        t=Ticket.objects.create(title='Concurrent issue',description='Synthetic',department=dept,team=team,creator=users[0])
        gate=Barrier(2)
        def writer(uid):
            close_old_connections()
            try:
                c=Client()
                c.force_login(get_user_model().objects.get(pk=uid))
                gate.wait(timeout=15)
                return c.post('/api/tickets/'+str(t.pk)+'/',json.dumps({'revision':0,'reply':'Concurrent response'}),content_type='application/json').status_code
            finally:connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(writer,[u.pk for u in users]))
        self.assertEqual(sorted(results),[200,409])
        t.refresh_from_db()
        self.assertEqual(t.revision,1)
        self.assertEqual(t.replies.count(),1)

    def test_account_throttle_across_ips(self):
        from django.core.cache import cache
        from django.test import Client
        cache.clear()
        try:
            c=Client()
            for i in range(10):
                response=c.post('/login/',{'username':'throttle25','password':'incorrect'},REMOTE_ADDR='192.0.2.'+str(i+1))
                self.assertEqual(response.status_code,200)
            self.assertEqual(c.post('/login/',{'username':'THROTTLE25','password':'incorrect'},REMOTE_ADDR='192.0.2.99').status_code,429)
        finally:cache.clear()

    def test_overdue_snapshot_and_default_portability(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import ITTeam
        dept=Department.objects.create(name='Ward26')
        team=ITTeam.objects.create(name='Infra26')
        u=get_user_model().objects.create_user(username='manager26')
        Profile.objects.create(user=u,department=dept,team=team,role='manager')
        now=timezone.now()
        for i,hours in enumerate((1,0,None,72)):
            t=Ticket.objects.create(title='SLA '+str(i),description='Synthetic',department=dept,team=team,creator=u,priority='critical',sla_hours=hours)
            Ticket.objects.filter(pk=t.pk).update(created=now-timedelta(hours=3))
        self.client.force_login(u)
        response=self.client.get('/')
        self.assertEqual(response.status_code,200)
        radar=dict(response.context['chart_data']['radar'])
        self.assertEqual(radar['Not overdue'],25)
        self.assertEqual(response.context['chart_data']['aging'][0][1],4)

    def test_operational_health_admin_only(self):
        dept=Department.objects.create(name='Health27')
        url='/api/admin/health/'
        self.assertEqual(self.client.get(url).status_code,403)
        for role in ('employee','agent','manager','cio','admin'):
            u=get_user_model().objects.create_user(username='health27-'+role)
            Profile.objects.create(user=u,department=dept,role=role)
            self.client.force_login(u)
            response=self.client.get(url)
            self.assertEqual(response.status_code,200 if role=='admin' else 403)
            if role=='admin':
                self.assertEqual(response.json()['database'],'reachable')
                self.assertEqual(set(response.json()['outbox']),{'queued','sent','failed','cancelled'})

    def test_operational_dashboard_permissions_and_cache(self):
        dept=Department.objects.create(name='RC operations')
        self.assertEqual(self.client.get('/operations/').status_code,403)
        for role in ('employee','agent','manager','cio','admin'):
            u=get_user_model().objects.create_user(username='rc-health-'+role)
            Profile.objects.create(user=u,department=dept,role=role)
            self.client.force_login(u)
            response=self.client.get('/operations/')
            self.assertEqual(response.status_code,200 if role=='admin' else 403)
            if role=='admin':
                self.assertContains(response,'Operational health')
                self.assertIn('no-store',response.headers['Cache-Control'])


from django.test import SimpleTestCase
class DotenvConfigurationTests(SimpleTestCase):
    def test_environment_precedence_and_literal_values(self):
        import os
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from dotenv import load_dotenv
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {'LIGHT_ENV_TEST_OVERRIDE':'process'}, clear=True):
            path=Path(tmp)/'.env'
            path.write_text("LIGHT_ENV_TEST_OVERRIDE=file\nLIGHT_ENV_TEST_SECRET='literal${VALUE}#text'\n")
            load_dotenv(path,override=False,interpolate=False)
            self.assertEqual(os.environ['LIGHT_ENV_TEST_OVERRIDE'],'process')
            self.assertEqual(os.environ['LIGHT_ENV_TEST_SECRET'],'literal${VALUE}#text')


class ITLeadershipTests(TestCase):
    def test_hierarchy_scopes_and_permissions(self):
        import json
        from .models import ITTeam,Notification
        dept=Department.objects.create(name='IT leadership')
        infra=ITTeam.objects.create(name='Infrastructure11')
        sap=ITTeam.objects.create(name='SAP11')
        users={}
        for role,team in [('supervisor',infra),('head',None),('cio',None),('agent',infra)]:
            u=get_user_model().objects.create_user(username='lead11-'+role)
            Profile.objects.create(user=u,department=dept,team=team,role=role)
            users[role]=u
        a=Ticket.objects.create(title='Infra issue',description='Synthetic',department=dept,team=infra,creator=users['agent'])
        b=Ticket.objects.create(title='SAP issue',description='Synthetic',department=dept,team=sap,creator=users['agent'])
        def post(path,data):return self.client.post(path,json.dumps(data),content_type='application/json')
        self.client.force_login(users['supervisor'])
        self.assertEqual(self.client.get('/api/tickets/'+str(b.pk)+'/').status_code,404)
        self.assertEqual(post('/api/tickets/'+str(a.pk)+'/',{'assignee':users['agent'].pk}).status_code,200)
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(post('/api/tickets/bulk/',{'ids':[str(a.pk),str(b.pk)],'action':'status','status':'progress'}).status_code,404)
        self.client.force_login(users['head'])
        self.assertEqual(self.client.get('/api/tickets/'+str(b.pk)+'/').status_code,200)
        self.assertEqual(post('/api/tickets/'+str(b.pk)+'/',{'status':'progress'}).status_code,200)
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(self.client.get('/api/admin/employees/').status_code,403)
        self.assertEqual(self.client.get('/api/admin/health/').status_code,403)
        self.assertEqual(post('/api/tickets/bulk/',{'ids':[str(a.pk)],'action':'escalate','reason':'Leadership review'}).status_code,200)
        self.assertTrue(Notification.objects.filter(recipient=users['supervisor'],ticket=a,message='Manager escalated ticket').exists())
        self.client.force_login(users['cio'])
        self.assertEqual(post('/api/tickets/'+str(b.pk)+'/',{'status':'waiting'}).status_code,403)

    def test_teamless_supervisor_sees_no_tickets(self):
        dept=Department.objects.create(name='Missing team11')
        u=get_user_model().objects.create_user(username='unassigned-supervisor11')
        Profile.objects.create(user=u,department=dept,role='supervisor')
        Ticket.objects.create(title='Private',description='Synthetic',department=dept,creator=u)
        self.client.force_login(u)
        self.assertEqual(self.client.get('/api/tickets/').json()['tickets'],[])


class TeamSLATests(TestCase):
    def test_snapshot_milestones_and_idempotent_escalation(self):
        import json
        from datetime import timedelta
        from django.utils import timezone
        from django.core.management import call_command
        from django.test import override_settings
        from .models import ITTeam,TeamSLAPolicy,SLAEscalation,Notification
        dept=Department.objects.create(name='SLA12')
        team=ITTeam.objects.create(name='SAP12')
        other=ITTeam.objects.create(name='Digital12')
        TeamSLAPolicy.objects.create(team=team,priority='critical',acknowledgement_minutes=5,attendance_minutes=10,resolution_hours=2,manager_delay_minutes=15,head_delay_minutes=30,cio_delay_minutes=60)
        TeamSLAPolicy.objects.create(team=other,priority='critical',resolution_hours=4)
        users={}
        for role,assigned in [('employee',None),('agent',team),('supervisor',team),('manager',team),('head',None),('cio',None)]:
            u=get_user_model().objects.create_user(username='sla12-'+role)
            Profile.objects.create(user=u,department=dept,team=assigned,role=role);users[role]=u
        self.client.force_login(users['employee'])
        data={'title':'Synthetic','description':'Test','team':team.pk,'priority':'critical'}
        response=self.client.post('/api/tickets/',json.dumps(data),content_type='application/json')
        self.assertEqual(response.status_code,201)
        t=Ticket.objects.get(pk=response.json()['id'])
        self.assertEqual(t.sla_hours,2)
        self.assertEqual(t.attendance_policy['attend'],10)
        url='/api/tickets/'+str(t.pk)+'/'
        self.assertEqual(self.client.post(url,json.dumps({'milestone':'attend'}),content_type='application/json').status_code,400)
        Ticket.objects.filter(pk=t.pk).update(created=timezone.now()-timedelta(minutes=45))
        with override_settings(LIGHT_EMAIL_ENABLED=False):
            call_command('process_ticket_jobs');call_command('process_ticket_jobs')
        self.assertEqual(SLAEscalation.objects.filter(ticket=t,milestone='attendance').count(),3)
        self.assertEqual(Notification.objects.filter(ticket=t,recipient=users['supervisor'],message='Attendance SLA exceeded — supervisor').count(),1)
        self.client.force_login(users['agent'])
        self.assertEqual(self.client.post(url,json.dumps({'milestone':'attend'}),content_type='application/json').status_code,200)
        t.refresh_from_db();self.assertIsNotNone(t.attended_at);self.assertIsNotNone(t.acknowledged_at)
        self.assertEqual(self.client.get('/tickets/'+str(t.pk)+'/').status_code,200)


class HoldDependencyTests(TestCase):
    def test_hold_dependency_lifecycle_and_reminder(self):
        import json
        from datetime import timedelta
        from django.utils import timezone
        from django.core.management import call_command
        from django.test import override_settings
        from .models import ITTeam,TicketDependency,Notification
        dept=Department.objects.create(name='Dependency13')
        team=ITTeam.objects.create(name='Infra13')
        users={}
        for role,assigned in [('employee',None),('agent',team),('supervisor',team)]:
            u=get_user_model().objects.create_user(username='dep13-'+role)
            Profile.objects.create(user=u,department=dept,team=assigned,role=role);users[role]=u
        t=Ticket.objects.create(title='Vendor check',description='Synthetic',department=dept,team=team,creator=users['employee'],sla_hours=24)
        url='/api/tickets/'+str(t.pk)+'/'
        def post(path,data):return self.client.post(path,json.dumps(data),content_type='application/json')
        self.client.force_login(users['agent'])
        self.assertEqual(post(url,{'status':'hold'}).status_code,400)
        self.assertEqual(post(url,{'status':'hold','reply':'Awaiting vendor'}).status_code,200)
        due=(timezone.now()+timedelta(hours=1)).isoformat()
        result=post(url+'dependencies/',{'action':'add','kind':'vendor','responsible':'Synthetic vendor','notes':'Inspect hardware','due_at':due})
        self.assertEqual(result.status_code,200)
        dep=TicketDependency.objects.get(pk=result.json()['id'])
        self.assertEqual(post(url,{'status':'resolved','resolution_reason':'Fixed'}).status_code,400)
        self.assertEqual(post(url+'dependencies/',{'action':'followup','id':dep.pk,'notes':'Vendor contacted'}).status_code,200)
        TicketDependency.objects.filter(pk=dep.pk).update(due_at=timezone.now()-timedelta(minutes=1))
        with override_settings(LIGHT_EMAIL_ENABLED=False):
            call_command('process_ticket_jobs');call_command('process_ticket_jobs')
        self.assertEqual(Notification.objects.filter(ticket=t,recipient=users['supervisor'],message='Dependency follow-up overdue').count(),1)
        self.client.force_login(users['employee'])
        self.assertEqual(post(url+'dependencies/',{'action':'complete','id':dep.pk,'notes':'Denied'}).status_code,403)
        self.assertNotContains(self.client.get('/tickets/'+str(t.pk)+'/'),'Synthetic vendor')
        self.client.force_login(users['agent'])
        self.assertEqual(post(url+'dependencies/',{'action':'complete','id':dep.pk,'notes':'Vendor repaired device'}).status_code,200)
        self.assertEqual(post(url,{'status':'resolved','resolution_reason':'Fixed'}).status_code,200)
        t.refresh_from_db();self.assertEqual(t.sla_hours,24)


class InternalAndReopenTests(TestCase):
    def test_internal_visibility_and_reopening(self):
        import json
        from .models import ITTeam,Notification,ReopenEvent
        dept=Department.objects.create(name='Internal14')
        team=ITTeam.objects.create(name='Digital14')
        other=ITTeam.objects.create(name='SAP14')
        users={}
        for role,assigned in [('employee',None),('agent',team),('supervisor',team),('head',None)]:
            u=get_user_model().objects.create_user(username='internal14-'+role)
            Profile.objects.create(user=u,department=dept,team=assigned,role=role);users[role]=u
        def post(path,data):return self.client.post(path,json.dumps(data),content_type='application/json')
        data={'title':'Server check','description':'Synthetic','team':team.pk,'origin':'preventive','self_assign':True}
        self.client.force_login(users['employee'])
        self.assertEqual(post('/api/tickets/',data).status_code,403)
        self.client.force_login(users['agent'])
        self.assertEqual(post('/api/tickets/',dict(data,team=other.pk)).status_code,403)
        result=post('/api/tickets/',data)
        self.assertEqual(result.status_code,201)
        t=Ticket.objects.get(pk=result.json()['id'])
        self.assertEqual(t.assignee,users['agent'])
        self.assertEqual(t.status,'assigned')
        url='/api/tickets/'+str(t.pk)+'/'
        self.assertFalse(Notification.objects.filter(ticket=t,recipient=users['employee']).exists())
        self.client.force_login(users['employee'])
        self.assertEqual(self.client.get(url).status_code,404)
        self.client.force_login(users['agent'])
        self.assertEqual(post(url,{'status':'resolved','resolution_reason':'Checked'}).status_code,200)
        self.assertEqual(post(url,{'status':'open'}).status_code,400)
        self.assertEqual(post(url,{'status':'open','reply':'Fault recurred'}).status_code,200)
        t.refresh_from_db()
        self.assertEqual(t.reopen_count,1)
        self.assertEqual(ReopenEvent.objects.get(ticket=t).previous_resolution,'Checked')
        self.assertTrue(Notification.objects.filter(ticket=t,recipient=users['head'],message='Ticket reopened').exists())
        self.assertEqual(post(url,{'status':'open','reply':'More detail'}).status_code,200)
        self.assertEqual(ReopenEvent.objects.filter(ticket=t).count(),1)


class ComplaintSpecificationTests(TestCase):
    def test_required_specifications_and_snapshot(self):
        import json
        from .models import ITTeam,Category,CategoryField
        dept=Department.objects.create(name='Spec15')
        team=ITTeam.objects.create(name='Hardware15')
        category=Category.objects.create(name='Hardware custom15')
        field=CategoryField.objects.create(category=category,key='model_number',label='Model number',required=True)
        CategoryField.objects.create(category=category,key='units',label='Units',field_type='number')
        CategoryField.objects.create(category=category,key='device',label='Device',field_type='choice',options=['Desktop','Laptop'])
        u=get_user_model().objects.create_user(username='spec15')
        Profile.objects.create(user=u,department=dept)
        self.client.force_login(u)
        base={'title':'Faulty laptop','description':'Synthetic','team':team.pk,'category':category.pk}
        def post(spec):return self.client.post('/api/tickets/',json.dumps(dict(base,specifications=spec)),content_type='application/json')
        self.assertEqual(post({}).status_code,400)
        self.assertEqual(post({'model_number':'M1','unknown':'x'}).status_code,400)
        self.assertEqual(post({'model_number':'M1','units':True}).status_code,400)
        self.assertEqual(post({'model_number':'M1','device':'Invalid'}).status_code,400)
        result=post({'model_number':'M1','units':2,'device':'Laptop'})
        self.assertEqual(result.status_code,201)
        t=Ticket.objects.get(pk=result.json()['id'])
        field.label='Renamed model';field.save()
        self.assertEqual(t.specifications['model_number'],{'label':'Model number','value':'M1'})
        self.assertEqual(self.client.get('/api/tickets/'+str(t.pk)+'/').json()['specifications']['units']['value'],2)
        self.assertContains(self.client.get('/tickets/'+str(t.pk)+'/'),'Model number')
        self.assertContains(self.client.get('/'),'specification-schema')
    def test_default_hardware_fields_seeded(self):
        from .models import CategoryField
        self.assertTrue(CategoryField.objects.filter(category__name__iexact='Hardware',key='model_number',required=True).exists())


class NotificationPreferencesTests(TestCase):
    def test_preferences_scope_and_read_all(self):
        import json
        from .models import Notification
        d=Department.objects.create(name='Notice16')
        other=Department.objects.create(name='Private16')
        u=get_user_model().objects.create_user(username='notice16')
        Profile.objects.create(user=u,department=d)
        a=Ticket.objects.create(title='Visible',description='Synthetic',department=d,creator=u)
        b=Ticket.objects.create(title='Private',description='Synthetic',department=other,creator=u)
        n=Notification.objects.create(recipient=u,ticket=a,message='Visible')
        hidden=Notification.objects.create(recipient=u,ticket=b,message='Private')
        self.client.force_login(u)
        self.assertEqual(self.client.post('/notifications/',{'preferences':'1','browser':'on'}).status_code,302)
        u.profile.refresh_from_db()
        self.assertFalse(u.profile.email_notifications)
        self.assertTrue(u.profile.browser_notifications)
        response=self.client.get('/api/notifications/')
        self.assertEqual(response.json()['unread'],1)
        self.assertIn('no-store',response.headers['Cache-Control'])
        self.assertEqual(self.client.post('/api/notifications/',json.dumps({'all':True}),content_type='application/json').json()['unread'],0)
        n.refresh_from_db();hidden.refresh_from_db()
        self.assertTrue(n.read);self.assertFalse(hidden.read)
        self.assertEqual(self.client.get('/notifications/?filter=unread').status_code,200)

    def test_advance_sla_warning_deduplicated(self):
        from datetime import timedelta
        from django.utils import timezone
        from django.core.management import call_command
        from django.test import override_settings
        from .models import ITTeam,Notification,SLAEscalation
        d=Department.objects.create(name='Warn16')
        team=ITTeam.objects.create(name='Warn team16')
        u=get_user_model().objects.create_user(username='warn16')
        Profile.objects.create(user=u,department=d,team=team,role='agent')
        t=Ticket.objects.create(title='Warning',description='Synthetic',department=d,team=team,creator=u,assignee=u,sla_hours=2,attendance_policy={'ack':5,'attend':15,'manager':15,'head':30,'cio':60})
        Ticket.objects.filter(pk=t.pk).update(created=timezone.now()-timedelta(minutes=12),acknowledged_at=timezone.now()-timedelta(minutes=11))
        with override_settings(LIGHT_EMAIL_ENABLED=False):
            call_command('process_ticket_jobs');call_command('process_ticket_jobs')
        self.assertEqual(Notification.objects.filter(ticket=t,recipient=u,message='Attendance SLA approaching').count(),1)
        self.assertEqual(SLAEscalation.objects.filter(ticket=t,milestone='attendance',level='warning').count(),1)


class ManagementAnalyticsTests(TestCase):
    def test_scoped_backlog_and_recurring_specifications(self):
        from .models import ITTeam
        from django.utils import timezone
        from datetime import timedelta
        d=Department.objects.create(name='Ward17')
        other=Department.objects.create(name='Private17')
        team=ITTeam.objects.create(name='Infra17')
        sap=ITTeam.objects.create(name='SAP17')
        users={}
        for role,assigned in [('employee',None),('supervisor',team),('head',None),('cio',None)]:
            u=get_user_model().objects.create_user(username='analytics17-'+role)
            Profile.objects.create(user=u,department=d,team=assigned,role=role);users[role]=u
        for i in range(2):
            Ticket.objects.create(title='Printer issue',description='Synthetic',department=d,team=team,creator=users['employee'],assignee=users['supervisor'],status='hold' if i else 'open',specifications={'model_number':{'label':'Model','value':' Model-X ' if i else 'model-x'}})
        Ticket.objects.create(title='Private issue',description='Synthetic',department=other,team=sap,creator=users['employee'])
        Ticket.objects.create(title='Completed',description='Synthetic',department=d,team=team,creator=users['employee'],status='resolved')
        Ticket.objects.create(title='Internal preventive',description='Synthetic',department=d,team=team,creator=users['supervisor'],origin='preventive')
        self.client.force_login(users['employee'])
        self.assertEqual(self.client.get('/analytics/').status_code,403)
        self.client.force_login(users['supervisor'])
        response=self.client.get('/analytics/')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['summary']['total'],3)
        self.assertEqual(response.context['summary']['hold'],1)
        self.assertEqual(response.context['models'],[{'normalized':'model-x','count':2}])
        self.assertNotContains(response,'Private issue')
        response=self.client.get('/analytics/',{'dimension':'team','key':sap.pk})
        self.assertEqual(response.context['page'].paginator.count,0)
        self.client.force_login(users['head'])
        self.assertEqual(self.client.get('/analytics/').context['summary']['total'],4)
        response=self.client.get('/analytics/',{'dimension':'department','key':other.pk})
        self.assertEqual(response.context['page'].paginator.count,1)
        self.client.force_login(users['cio'])
        self.assertEqual(self.client.get('/analytics/').status_code,200)


class IntegratedTicketReleaseTests(TestCase):
    def test_full_request_to_reopened_workflow(self):
        import json
        from datetime import timedelta
        from django.utils import timezone
        from django.core.management import call_command
        from django.test import override_settings
        from .models import ITTeam,Category,TeamSLAPolicy,TicketDependency,Notification,EmailOutbox,ReopenEvent
        dept=Department.objects.create(name='Release18 ward')
        team=ITTeam.objects.create(name='Release18 infra')
        other=ITTeam.objects.create(name='Release18 SAP')
        cat=Category.objects.get(name='Hardware')
        TeamSLAPolicy.objects.create(team=team,priority='critical',acknowledgement_minutes=5,attendance_minutes=15,resolution_hours=2)
        users={}
        for role,assigned in [('employee',None),('agent',team),('supervisor',team),('head',None),('cio',None),('manager',other)]:
            u=get_user_model().objects.create_user(username='release18-'+role)
            Profile.objects.create(user=u,department=dept,team=assigned,role=role,email_notifications=False);users[role]=u
        def post(path,data):return self.client.post(path,json.dumps(data),content_type='application/json')
        self.client.force_login(users['employee'])
        with override_settings(LIGHT_EMAIL_ENABLED=True):
            result=post('/api/tickets/',{'title':'Desktop fault','description':'Synthetic','priority':'critical','team':team.pk,'category':cat.pk,'specifications':{'device_type':'Desktop','model_number':'Test18','location':'Ward'}})
        self.assertEqual(result.status_code,201)
        t=Ticket.objects.get(pk=result.json()['id'])
        url='/api/tickets/'+str(t.pk)+'/'
        self.assertFalse(EmailOutbox.objects.filter(notification__ticket=t).exists())
        self.client.force_login(users['manager'])
        self.assertEqual(self.client.get(url).status_code,404)
        self.assertEqual(post(url+'dependencies/',{'action':'add'}).status_code,404)
        self.client.force_login(users['supervisor'])
        self.assertEqual(post(url,{'assignee':users['agent'].pk,'status':'assigned'}).status_code,200)
        self.client.force_login(users['agent'])
        self.assertEqual(post(url,{'milestone':'attend'}).status_code,200)
        self.assertEqual(post(url,{'status':'hold','reply':'Waiting for vendor'}).status_code,200)
        due=(timezone.now()+timedelta(hours=1)).isoformat()
        dependency={'action':'add','kind':'vendor','responsible':'Vendor18','notes':'Inspect','due_at':due}
        self.assertEqual(post(url+'dependencies/',dict(dependency,kind=[])).status_code,400)
        result=post(url+'dependencies/',dependency)
        self.assertEqual(result.status_code,200)
        self.assertEqual(post(url,{'status':'resolved','resolution_reason':'Fixed'}).status_code,400)
        self.assertEqual(post(url+'dependencies/',{'action':'complete','id':result.json()['id'],'notes':'Repaired'}).status_code,200)
        self.assertEqual(post(url,{'status':'resolved','resolution_reason':'Fixed'}).status_code,200)
        self.client.force_login(users['employee'])
        self.assertEqual(post(url,{'status':'open','reply':'Fault recurred'}).status_code,200)
        self.assertEqual(ReopenEvent.objects.filter(ticket=t).count(),1)
        self.assertNotContains(self.client.get('/tickets/'+str(t.pk)+'/'),'Vendor18')
        self.client.force_login(users['head'])
        self.assertEqual(self.client.get('/analytics/').context['summary']['total'],1)
        self.assertTrue(Notification.objects.filter(ticket=t,recipient=users['head'],message='Ticket reopened').exists())
        self.client.force_login(users['cio'])
        self.assertEqual(post(url,{'status':'progress'}).status_code,403)

    def test_teamless_leadership_does_not_receive_manual_escalation(self):
        from .models import Notification
        import json
        dept=Department.objects.create(name='Teamless18')
        head=get_user_model().objects.create_user(username='head18')
        supervisor=get_user_model().objects.create_user(username='teamless18')
        Profile.objects.create(user=head,department=dept,role='head')
        Profile.objects.create(user=supervisor,department=dept,role='supervisor')
        t=Ticket.objects.create(title='Unassigned',description='Synthetic',department=dept,creator=head)
        self.client.force_login(head)
        result=self.client.post('/api/tickets/bulk/',json.dumps({'ids':[str(t.pk)],'action':'escalate','reason':'Review'}),content_type='application/json')
        self.assertEqual(result.status_code,200)
        self.assertFalse(Notification.objects.filter(ticket=t,recipient=supervisor).exists())
