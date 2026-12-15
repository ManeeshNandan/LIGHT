from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.test import Client, override_settings
from django.test.utils import CaptureQueriesContext
from desk.models import Department, ITTeam, Profile, Ticket
from time import perf_counter
from uuid import uuid4
import json
class Command(BaseCommand):
    help='Run a bounded synthetic dashboard benchmark on a disposable DEBUG database; rollback generated rows.'
    def add_arguments(self, parser):
        parser.add_argument('--rows',type=int,default=10000)
        parser.add_argument('--runs',type=int,default=5)
        parser.add_argument('--confirm-disposable-db',action='store_true')
    def handle(self,*args,**opts):
        n=opts['rows']; runs=opts['runs']
        if not settings.DEBUG or not opts['confirm_disposable_db'] or not 100<=n<=100000 or not 1<=runs<=20:
            raise CommandError('Use DEBUG, a disposable database, explicit confirmation, 100–100000 rows and 1–20 runs.')
        with transaction.atomic():
            prefix='benchmark-'+uuid4().hex[:12]
            dept=Department.objects.create(name=prefix)
            team=ITTeam.objects.create(name=prefix)
            u=get_user_model().objects.create_user(username=prefix)
            Profile.objects.create(user=u,department=dept,team=team,role='manager')
            start=perf_counter()
            for offset in range(0,n,1000):
                Ticket.objects.bulk_create([Ticket(title='Synthetic issue '+str(i%50),description='Synthetic only',department=dept,team=team,creator=u,status=('open','progress','resolved')[i%3],sla_hours=24,specifications={'model_number':{'label':'Model number','value':'Model-'+str(i%20)},'asset_id':{'label':'Asset ID','value':'Asset-'+str(i%100)}}) for i in range(offset,min(n,offset+1000))],batch_size=500)
            insert=round(perf_counter()-start,3)
            results=[];analytics_results=[]
            with override_settings(ALLOWED_HOSTS=['testserver']):
                c=Client();c.force_login(u)
                for _ in range(runs):
                    start=perf_counter()
                    with CaptureQueriesContext(connection) as queries:
                        response=c.get('/')
                    if response.status_code!=200:raise CommandError('Dashboard request failed: '+str(response.status_code))
                    results.append({'seconds':round(perf_counter()-start,4),'queries':len(queries)})
                    start=perf_counter()
                    with CaptureQueriesContext(connection) as queries:
                        response=c.get('/analytics/')
                    if response.status_code!=200:raise CommandError('Analytics request failed: '+str(response.status_code))
                    analytics_results.append({'seconds':round(perf_counter()-start,4),'queries':len(queries)})
            self.stdout.write(json.dumps({'database':connection.vendor,'synthetic_rows':n,'insert_seconds':insert,'dashboard_runs':results,'analytics_runs':analytics_results,'min_seconds':min(x['seconds'] for x in results),'max_seconds':max(x['seconds'] for x in results)},indent=2))
            transaction.set_rollback(True)
