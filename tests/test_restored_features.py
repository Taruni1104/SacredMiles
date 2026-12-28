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
