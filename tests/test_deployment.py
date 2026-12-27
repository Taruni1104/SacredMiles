import os
import subprocess
import sys
import unittest
from unittest.mock import patch

import app as sacredmiles

class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.client = sacredmiles.app.test_client()

    def test_auth_namespace_does_not_collide_with_spa(self):
        self.assertEqual(self.client.get('/api/auth/session').status_code, 401)
        self.assertEqual(self.client.post('/api/auth/login', json={}).status_code, 400)
        self.assertEqual(self.client.post('/api/auth/logout').status_code, 200)
        self.assertEqual(self.client.get('/api/not-real').status_code, 404)
        self.assertTrue(self.client.get('/api/not-real').is_json)

    def test_public_demo_no_database_or_credentials_needed(self):
        with patch.object(sacredmiles, 'PUBLIC_DEMO', True):
            self.assertEqual(self.client.get('/api/health').get_json()['mode'], 'public-demo')
            self.assertEqual(len(self.client.get('/api/destinations').get_json()), 35)
            self.assertFalse(self.client.get('/api/config').get_json()['accountFeatures'])
            self.assertEqual(self.client.post('/api/auth/register', json={}).status_code, 503)
            self.assertEqual(self.client.post('/login', json={}).status_code, 503)
            self.assertEqual(self.client.get('/api/saved-trips').status_code, 503)
            self.assertEqual(self.client.get('/api/auth/session').status_code, 401)

    def test_production_mode_still_requires_real_dependencies(self):
        env={'PATH': os.environ.get('PATH',''), 'FLASK_ENV':'production','AUTH_SECRET':'test-secret-only-'+'x'*32,'CORS_ORIGINS':'https://example.com'}
        result=subprocess.run([sys.executable,'-c','import app'],env=env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Missing production settings',result.stderr)
        env['SACREDMILES_PUBLIC_DEMO']='true'
        result=subprocess.run([sys.executable,'-c','import app; print(app.app.test_client().get("/api/health").status_code)'],env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.strip(),'200')
