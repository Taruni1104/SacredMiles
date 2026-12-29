from unittest import TestCase
from unittest.mock import patch
import app
import init_database

class RestoredFeatureTests(TestCase):
    def test_price_report_validation(self):
        valid={"destinationId":"tirupati","category":"Accommodation","amount":"425.50","visitDate":"2026-01-02","notes":"Private draft"}
        self.assertEqual(app.price_report_values(valid)[:2],("tirupati","Accommodation"))
        for mutation in ({"amount":"NaN"},{"amount":"0"},{"amount":"0.001"},{"visitDate":"2099-12-31"},{"destinationId":"missing"},{"category":[]},{"notes":"x"*501}):
            with self.assertRaises(ValueError):
                app.price_report_values({**valid,**mutation})
    def test_schema_is_additive(self):
        statements=init_database.verified_schema_statements()
        self.assertEqual(len(statements),13)
        self.assertTrue(any("CREATE TABLE IF NOT EXISTS destination_price_reports" in x for x in statements))
    def test_price_reports_require_account(self):
        with patch.object(app,"PUBLIC_DEMO",False), app.app.test_client() as client:
            for method,path in [('GET','/api/price-reports?destinationId=tirupati'),('POST','/api/price-reports'),('GET','/api/admin/price-reports'),('PATCH','/api/admin/price-reports/123')]:
                response=client.open(path,method=method,json={})
                self.assertEqual(response.status_code,401)

    def test_price_report_lifecycle_in_isolated_fixture(self):
        import sqlite3
        from contextlib import contextmanager
        from decimal import Decimal
        from datetime import date
        import migrate_price_reports
        self.assertTrue(migrate_price_reports.migration_statement().startswith('CREATE TABLE IF NOT EXISTS destination_price_reports ('))
        connection=sqlite3.connect(':memory:')
        connection.row_factory=sqlite3.Row
        connection.executescript('''CREATE TABLE users(id TEXT PRIMARY KEY, role TEXT, account_status TEXT);
            INSERT INTO users VALUES ('owner','user','active'),('other','user','active'),('admin','admin','active');
            CREATE TABLE destination_price_reports(id TEXT PRIMARY KEY,user_id TEXT,destination_id TEXT,category TEXT,amount TEXT,currency TEXT DEFAULT 'INR',visit_date TEXT,notes TEXT,status TEXT DEFAULT 'pending',created_at TEXT DEFAULT CURRENT_TIMESTAMP);''')
        class FixtureCursor:
            def __init__(self): self.cursor=connection.cursor()
            def execute(self,sql,params=()):
                self.cursor.execute(sql.replace('%s','?'),tuple(str(x) if isinstance(x,(Decimal,date)) else x for x in params))
            def fetchall(self): return [dict(row) for row in self.cursor.fetchall()]
            def fetchone(self):
                row=self.cursor.fetchone()
                return dict(row) if row else None
        @contextmanager
        def fixture_cursor(dictionary=False):
            yield connection,FixtureCursor()
        valid={"destinationId":"tirupati","category":"Accommodation","amount":"425.50","visitDate":"2026-01-02","notes":"Fixture"}
        with patch.object(app,"PUBLIC_DEMO",False),patch.object(app,"db_cursor",fixture_cursor),app.app.test_client() as client:
            def authenticate(uid):
                with client.session_transaction() as session:session['userid']=uid
            authenticate('owner')
            r=client.post('/api/price-reports',json=valid)
            self.assertEqual(r.status_code,201)
            rid=r.json['id']
            self.assertEqual(client.get('/api/price-reports?destinationId=tirupati').json[0]['status'],'pending')
            self.assertEqual(client.get('/api/admin/price-reports').status_code,403)
            authenticate('other')
            self.assertEqual(client.get('/api/price-reports?destinationId=tirupati').json,[])
            self.assertEqual(client.patch('/api/admin/price-reports/'+rid,json={'status':'reviewed'}).status_code,403)
            authenticate('admin')
            self.assertEqual(client.get('/api/admin/price-reports').json[0]['id'],rid)
            self.assertEqual(client.patch('/api/admin/price-reports/'+rid,json={'status':'reviewed'}).status_code,200)
            authenticate('owner')
            self.assertEqual(client.get('/api/price-reports?destinationId=tirupati').json[0]['status'],'reviewed')
        connection.close()

    def test_origin_changes_order_distance_time_and_dates(self):
        with patch.object(app,"PUBLIC_DEMO",False),app.app.test_client() as client:
            def plan_for(name,coords):
                response=client.post('/api/itinerary-preview',json={'origin':{'name':name,'coordinates':coords,'source':'User-provided coordinates'},'days':4,'startDate':'2027-01-12','state':'All India','tripType':'balanced'})
                self.assertEqual(response.status_code,200)
                return response.json['plan']
            a=plan_for('Chennai Central',[13.0827,80.2707])
            b=plan_for('Varanasi Junction',[25.327,82.986])
            self.assertNotEqual(a['stops'][0]['destinationId'],b['stops'][0]['destinationId'])
            self.assertNotEqual(a['legs'][0]['straightLineDistanceKm'],b['legs'][0]['straightLineDistanceKm'])
            self.assertNotEqual(a['legs'][0]['planningTravelHours'],b['legs'][0]['planningTravelHours'])
            self.assertNotEqual(sum(x['straightLineDistanceKm'] for x in a['legs']),sum(x['straightLineDistanceKm'] for x in b['legs']))
            for plan in (a,b):
                self.assertEqual(plan['duration']['requestedDays'],4)
                self.assertEqual(plan['duration']['plannedDays'],4)
                self.assertEqual(plan['travelDates'],{'status':'selected','startDate':'2027-01-12','endDate':'2027-01-15'})
                self.assertEqual(plan['days'][-1]['date'],'2027-01-15')
                self.assertEqual(plan['legs'][0]['origin']['name'],plan['origin']['name'])
                self.assertEqual(plan['origin']['source'],'User-provided coordinates')
                self.assertIsNone(app.saved_plan_error(plan))
            self.assertEqual(client.post('/api/itinerary-preview',json={'origin':{'name':'Invalid','coordinates':[90,180]}}).status_code,400)
            self.assertEqual(client.post('/api/itinerary-preview',json={'origin':a['origin'],'startDate':'bad'}).status_code,400)
